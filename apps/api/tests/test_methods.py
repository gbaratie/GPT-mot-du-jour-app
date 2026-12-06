import json
import os
import subprocess
import sys
from datetime import date

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.api.dependencies import get_today
from app.collections import validate_payload
from app.config import ROOT
from app.content import load_content, sync_content
from app.db import create_database
from app.duplicates import find_duplicates
from app.models import DailyCollection, DailyEntry, EntryFeedback

PAYLOAD = {
    "title": "Méthode de test",
    "summary": "Une idée courte.",
    "steps": ["Choisir une action.", "Lui réserver un créneau."],
    "example": "Un exemple de test.",
    "pitfall": None,
    "source": None,
}


@pytest.mark.parametrize(
    "change",
    [
        {"title": " "},
        {"title": "x" * 101},
        {"summary": "x" * 241},
        {"steps": []},
        {"steps": ["Une étape"] * 6},
        {"steps": [" "]},
        {"steps": ["x" * 241]},
        {"example": " "},
        {"example": "x" * 501},
        {"pitfall": ""},
        {"source": "x" * 301},
        {"surprise": "Interdit"},
    ],
)
def test_method_payload_rejects_empty_or_long_content(change):
    with pytest.raises(ValidationError):
        validate_payload("method", {**PAYLOAD, **change})


def test_method_payload_trims_steps_and_defaults_optional_fields():
    payload = {key: value for key, value in PAYLOAD.items() if key not in ("pitfall", "source")}
    assert validate_payload("method", {**payload, "steps": ["  Une étape.  "]}) == {
        **PAYLOAD,
        "steps": ["Une étape."],
    }


@pytest.fixture
def methods(client, database):
    _, factory = database
    with factory.begin() as session:
        collection = DailyCollection(
            slug="test-methods",
            name="Méthodes de test",
            description="Tests uniquement",
            kind="method",
            locale="fr-FR",
            active=True,
            sort_order=3,
        )
        session.add(collection)
        session.flush()
        for day in (date(2025, 12, 31), date(2026, 1, 1)):
            session.add(
                DailyEntry(collection_id=collection.id, publication_date=day, payload=PAYLOAD)
            )
    return client


def test_methods_today_history_discovery_and_explicit_repetition(methods):
    today = methods.get("/api/v1/collections/test-methods/today")
    assert today.status_code == 200
    assert today.json()["kind"] == "method"
    assert today.json()["payload"] == PAYLOAD
    assert methods.get("/api/v1/today").json()["items"][-1]["entry"] == today.json()
    history = methods.get("/api/v1/collections/test-methods/entries").json()
    assert [entry["publication_date"] for entry in history] == ["2025-12-31"]
    assert history[0]["payload"] == PAYLOAD
    discovery = methods.get("/api/v1/collections/test-methods/discover").json()
    assert discovery == history
    # Seeing a dated reminder excludes its method, including the first reference.
    assert methods.get("/api/v1/collections/test-methods/discover?exclude=2026-01-01").json() == []
    # Reuse is editorially dated, never an implicit annual repeat.
    assert methods.get("/api/v1/collections/test-methods/entries/2027-01-01").status_code == 404


@pytest.mark.parametrize(
    ("day", "title"),
    [
        (date(2026, 12, 5), "Les blocs de temps"),
        (date(2026, 12, 14), "Les blocs de temps"),
        (date(2027, 1, 1), "Inbox Zero"),
        (date(2027, 1, 21), "Clôturer sa journée sans garder les tâches en tête"),
        (date(2027, 1, 22), None),
    ],
)
def test_full_method_catalog_is_browsable_from_day_one_without_duplicate_reminders(
    client, database, day, title
):
    definition, rows = next(
        (definition, rows)
        for definition, rows in load_content()
        if definition.slug == "methodes-organisation"
    )
    _, factory = database
    with factory.begin() as session:
        collection = DailyCollection(**definition.model_dump(exclude={"coverage"}))
        session.add(collection)
        session.flush()
        session.add_all(DailyEntry(collection_id=collection.id, **row) for row in rows)
    client.app.dependency_overrides[get_today] = lambda: day
    path = "/api/v1/collections/methodes-organisation"
    response = client.get(f"{path}/discover?limit=20")
    assert response.status_code == 200
    catalog = response.json()
    assert len(catalog) == 20
    rest = client.get(
        f"{path}/discover",
        params={"limit": 20, "exclude": [entry["publication_date"] for entry in catalog]},
    ).json()
    assert len(rest) == 10
    catalog += rest
    assert len({entry["payload"]["title"] for entry in catalog}) == 30
    assert {entry["publication_date"] for entry in catalog} == {
        f"2026-12-{n:02d}" for n in range(5, 14)
    } | {f"2027-01-{n:02d}" for n in range(1, 22)}
    excluded = client.get(
        f"{path}/discover",
        params={
            "limit": 20,
            "exclude": ["2026-12-14"]
            + [
                entry["publication_date"]
                for entry in catalog
                if entry["publication_date"] >= "2027-01-12"
            ],
        },
    ).json()
    assert len(excluded) == 19
    assert "Les blocs de temps" not in {entry["payload"]["title"] for entry in excluded}
    assert len(client.get(f"{path}/discover?limit=2").json()) == 2
    exhausted = client.get(
        f"{path}/discover", params={"exclude": [entry["publication_date"] for entry in catalog]}
    )
    assert exhausted.json() == []
    today = client.get(f"{path}/today")
    if title is None:
        assert today.status_code == 404
    else:
        assert today.status_code == 200
        assert today.json()["publication_date"] == str(day)
        assert today.json()["payload"]["title"] == title
    # Other collections retain the publication-date cutoff.
    client.app.dependency_overrides[get_today] = lambda: date(2026, 1, 1)
    words = client.get("/api/v1/collections/mot-du-jour/discover").json()
    assert all(entry["publication_date"] <= "2026-01-01" for entry in words)


def test_methods_support_feedback_and_favorites(methods):
    headers = {"X-Reader-Id": "11111111-1111-4111-8111-111111111111"}
    result = methods.put(
        "/api/v1/collections/test-methods/entries/2026-01-01/feedback",
        headers=headers,
        json={"vote": "like"},
    )
    assert result.status_code == 200
    favorite = methods.get("/api/v1/feedback/favorites", headers=headers).json()[0]
    assert favorite["kind"] == "method"
    assert favorite["payload"] == PAYLOAD


def test_method_content_sync_and_duplicate_identity(tmp_path):
    root = tmp_path / "content"
    (root / "test-methods").mkdir(parents=True)
    (root / "collections.json").write_text(
        json.dumps(
            [
                {
                    "slug": "test-methods",
                    "name": "Méthodes de test",
                    "description": "Tests uniquement",
                    "kind": "method",
                    "locale": "fr-FR",
                    "coverage": [{"start": "2026-01-01", "end": "2026-01-02"}],
                }
            ]
        )
    )
    (root / "test-methods/2026.json").write_text(
        json.dumps(
            [{"publication_date": f"2026-01-{day:02d}", "payload": PAYLOAD} for day in (1, 2)]
        )
    )
    content = load_content(root)
    definition, entries = content[0]
    changed = {
        "publication_date": date(2027, 1, 1),
        "payload": {**PAYLOAD, "title": "MÉTHODE DE TEST !", "summary": "Autre texte."},
    }
    assert find_duplicates(definition, [changed], content)[0]["match"] == "exact"
    url = f"sqlite:///{tmp_path / 'methods.db'}"
    command = [sys.executable, "-m", "alembic", "-c", str(ROOT / "apps/api/alembic.ini")]
    subprocess.run(
        [*command, "upgrade", "head"],
        env={**os.environ, "DATABASE_URL": url},
        check=True,
        capture_output=True,
    )
    assert sync_content(root, url) == len(entries)
    assert sync_content(root, url) == len(entries)


def test_method_migration_preserves_existing_entries_and_votes(tmp_path):
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    command = [sys.executable, "-m", "alembic", "-c", str(ROOT / "apps/api/alembic.ini")]
    env = {**os.environ, "DATABASE_URL": url}
    subprocess.run(
        [*command, "upgrade", "0002_entry_feedback"], env=env, check=True, capture_output=True
    )
    engine, factory = create_database(url)
    with factory.begin() as session:
        collection = DailyCollection(
            slug="archive",
            name="Archive",
            description="Archive",
            kind="word",
            locale="fr-FR",
            active=True,
        )
        session.add(collection)
        session.flush()
        entry = DailyEntry(
            collection_id=collection.id,
            publication_date=date(2025, 12, 31),
            payload={"term": "Archive", "definition": "Sens", "example": "Phrase"},
        )
        session.add(entry)
        session.flush()
        session.add(EntryFeedback(entry_id=entry.id, reader_hash="1" * 64, vote="like"))
        entry_id = entry.id
    subprocess.run([*command, "upgrade", "head"], env=env, check=True, capture_output=True)
    with factory() as session:
        assert session.get(DailyEntry, entry_id).payload["term"] == "Archive"
        assert session.scalar(select(EntryFeedback)).entry_id == entry_id
    subprocess.run(
        [*command, "downgrade", "0002_entry_feedback"], env=env, check=True, capture_output=True
    )
    with factory() as session:
        assert session.get(DailyEntry, entry_id).payload["term"] == "Archive"
        assert session.scalar(select(EntryFeedback)).vote == "like"
    engine.dispose()
