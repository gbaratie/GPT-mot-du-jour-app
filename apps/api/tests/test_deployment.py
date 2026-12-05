import importlib.util
import json

import pytest

from app.config import ROOT

spec = importlib.util.spec_from_file_location(
    "check_deployment", ROOT / "scripts/check_deployment.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    path = tmp_path / "content" / "methods"
    path.mkdir(parents=True)
    entries = [
        {
            "collection_slug": "methods",
            "publication_date": f"2026-12-{day:02d}",
            "payload": {"title": title},
        }
        for day, title in [(5, "A"), (6, "B"), (14, "A"), (15, "B")]
    ]
    (path / "2026.json").write_text(json.dumps(entries))
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    return entries


def test_deployment_waits_for_full_catalog_before_accepting_api(catalog, monkeypatch):
    responses = iter([catalog[:1], catalog[:2]])
    monkeypatch.setattr(module, "fetch", lambda *args: (json.dumps(next(responses)).encode(), {}))
    module.check_method_catalog("https://api.example.com", "https://example.com", "methods")


@pytest.mark.parametrize("indices", [[0], [0, 2], [0, 3]])
def test_deployment_rejects_missing_methods_duplicate_reminders_and_unstable_references(
    catalog, monkeypatch, indices
):
    monkeypatch.setattr(
        module, "fetch", lambda *args: (json.dumps([catalog[i] for i in indices]).encode(), {})
    )
    with pytest.raises(AssertionError):
        module.check_method_catalog("https://api.example.com", "https://example.com", "methods")
