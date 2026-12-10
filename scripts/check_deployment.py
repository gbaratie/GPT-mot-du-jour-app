#!/usr/bin/env python3
"""Read-only checks for the deployed API, CORS and static Pages routes."""

import argparse
import json
import re
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent


def fetch(url: str, origin: str, *, method: str = "GET"):
    headers = {"Origin": origin}
    if method == "OPTIONS":
        headers["Access-Control-Request-Method"] = "GET"
    with urlopen(Request(url, headers=headers, method=method), timeout=30) as response:
        return response.read(), response.headers


def check_method_catalog(api_url: str, origin: str, slug: str):
    expected = {}
    for path in sorted((ROOT / "content" / slug).glob("*.json")):
        for row in json.loads(path.read_text(encoding="utf-8")):
            title, day = row["payload"]["title"], row["publication_date"]
            expected[title] = min(expected.get(title, day), day)
    for attempt in range(12):
        try:
            entries = []
            endpoint = f"{api_url}/api/v1/collections/{slug}/discover"
            while len(entries) < len(expected):
                params = [("limit", 20)] + [
                    ("exclude", entry["publication_date"]) for entry in entries
                ]
                body, _ = fetch(f"{endpoint}?{urlencode(params)}", origin)
                batch = json.loads(body)
                assert len(batch) == min(20, len(expected) - len(entries)), (
                    "Catalogue des méthodes incomplet ou rappels dupliqués"
                )
                entries.extend(batch)
            titles = {entry["payload"]["title"] for entry in entries}
            assert len(entries) == len(titles) and titles == expected.keys(), (
                "Titres de méthodes manquants ou dupliqués"
            )
            assert all(
                entry["collection_slug"] == slug
                and expected[entry["payload"]["title"]] == entry["publication_date"]
                for entry in entries
            ), "Référence de méthode inattendue"
            print(f"Méthodes : {len(entries)} cartes distinctes accessibles dans le catalogue.")
            return
        except (URLError, TimeoutError, AssertionError):
            if attempt == 11:
                raise
            # The API and Pages deploy independently. Wait for the new API behavior.
            time.sleep(5)


def check_schedule(api_url: str, origin: str, active: list[dict]):
    paris = ZoneInfo("Europe/Paris")
    expected = {}
    for collection in active:
        for path in (ROOT / "content" / collection["slug"]).glob("*.json"):
            for row in json.loads(path.read_text(encoding="utf-8")):
                expected[collection["slug"], row["publication_date"]] = row["payload"]

    for attempt in range(24):
        try:
            before = datetime.now(paris).date()
            body, headers = fetch(f"{api_url}/api/v1/schedule", origin)
            after = datetime.now(paris).date()
            days = json.loads(body)["days"]
            assert headers.get("Access-Control-Allow-Origin") == origin, "CORS calendrier"
            assert len(days) == 8, "Calendrier incomplet"
            start = date.fromisoformat(days[0]["date"])
            assert start in {before, after}, "Calendrier décalé par rapport à Paris"
            for index, day in enumerate(days):
                key = (start + timedelta(days=index)).isoformat()
                assert day["date"] == key, "Dates du calendrier non consécutives"
                items = day["items"]
                actual = {item["collection"]["slug"]: item["entry"] for item in items}
                assert len(items) == len(actual) == len(active), "Collections invalides"
                assert actual.keys() == {c["slug"] for c in active}, "Collection inconnue"
                for slug, entry in actual.items():
                    payload = expected.get((slug, key))
                    if payload is None:
                        assert entry is None, f"Carte imprévue pour {slug} le {key}"
                    else:
                        assert entry is not None, f"Carte absente pour {slug} le {key}"
                        assert entry["publication_date"] == key and entry["collection_slug"] == slug
                        assert all(entry["payload"][k] == v for k, v in payload.items())
            print("Calendrier : aujourd’hui et sept jours complets vérifiés par collection.")
            return
        except (URLError, TimeoutError, AssertionError, ValueError, KeyError):
            if attempt == 23:
                raise
            # The API and Pages deploy independently. Wait for the new API route.
            time.sleep(5)


def check_api(api_url: str, origin: str):
    for attempt in range(5):
        try:
            body, _ = fetch(f"{api_url}/health", origin)
            assert json.loads(body) == {"status": "ok"}, "Health check invalide"
            break
        except (URLError, TimeoutError):
            if attempt == 4:
                raise
            time.sleep(5)

    body, headers = fetch(f"{api_url}/api/v1/collections", origin)
    assert headers.get("Access-Control-Allow-Origin") == origin, "Origine CORS non autorisée"
    collections = json.loads(body)
    manifest = json.loads((ROOT / "content/collections.json").read_text(encoding="utf-8"))
    active = [collection for collection in manifest if collection["active"]]
    assert {c["slug"] for c in collections} == {c["slug"] for c in active}, (
        "Collections non synchronisées"
    )
    for collection in active:
        slug = collection["slug"]
        source = sorted((ROOT / "content" / slug).glob("*.json"))[0]
        sample = json.loads(source.read_text(encoding="utf-8"))[0]
        body, _ = fetch(
            f"{api_url}/api/v1/collections/{slug}/entries/{sample['publication_date']}", origin
        )
        entry = json.loads(body)
        assert entry["collection_slug"] == slug and entry["kind"] == collection["kind"]
        assert entry["publication_date"] == sample["publication_date"]
        assert all(entry["payload"][key] == value for key, value in sample["payload"].items())
        if collection["kind"] == "method":
            check_method_catalog(api_url, origin, slug)

    paris = ZoneInfo("Europe/Paris")
    before = datetime.now(paris).date().isoformat()
    body, _ = fetch(f"{api_url}/api/v1/today", origin)
    today = json.loads(body)
    after = datetime.now(paris).date().isoformat()
    assert today["date"] in {before, after}, "Le jour courant ne correspond pas à Paris"
    assert len(today["items"]) == len(active)
    _, headers = fetch(f"{api_url}/api/v1/today", origin, method="OPTIONS")
    assert headers.get("Access-Control-Allow-Origin") == origin, "Prévol CORS refusé"
    print("API : santé, collections, archives, contenu, date de Paris et CORS vérifiés.")
    check_schedule(api_url, origin, active)


def check_web(web_url: str, origin: str):
    web_url = web_url.rstrip("/") + "/"
    body, _ = fetch(web_url, origin)
    html = body.decode("utf-8")
    assert "<title>Smart Feed</title>" in html, "Titre Smart Feed absent sur l’accueil"
    worker, headers = fetch(urljoin(web_url, "sw.js"), origin)
    assert "javascript" in headers.get("Content-Type", ""), "Service worker non servi en JavaScript"
    assert b"addEventListener" in worker, "Service worker absent de l’export"
    manifest = json.loads((ROOT / "content/collections.json").read_text(encoding="utf-8"))
    for collection in manifest:
        if collection["active"]:
            body, _ = fetch(urljoin(web_url, collection["slug"] + "/"), origin)
            assert b"<!DOCTYPE html>" in body or b"<!doctype html>" in body
    assets = re.findall(r'src="([^"]+\.js(?:\?[^"]*)?)"', html)
    assert assets, "Aucun script JavaScript dans l'export"
    for asset in assets:
        url = urljoin(web_url, asset)
        assert urlsplit(url).netloc == urlsplit(web_url).netloc, "Asset hors du domaine du site"
        fetch(url, origin)
    print("Front : accueil, routes de collections et assets sous le basePath vérifiés.")


def check_legacy(legacy_url: str, api_url: str, origin: str):
    def legacy_word(entry):
        return {
            "date": entry["publication_date"],
            "word": entry["payload"]["term"],
            "definition": entry["payload"]["definition"],
            "example": entry["payload"]["example"],
        }

    # Both free Render services can still be rolling out when Pages finishes.
    for attempt in range(12):
        try:
            body, _ = fetch(f"{legacy_url}/health", origin)
            assert json.loads(body) == {"status": "ok"}, "Passerelle indisponible"
            try:
                body, _ = fetch(f"{api_url}/api/v1/collections/mot-du-jour/today", origin)
                expected = legacy_word(json.loads(body))
            except HTTPError as exc:
                if exc.code != 404:
                    raise
                expected = {"error": "Aucun mot disponible aujourd'hui"}
            body, _ = fetch(f"{legacy_url}/motdujour", origin)
            assert json.loads(body) == expected, "Le mot historique diffère de l'API principale"
            body, _ = fetch(f"{api_url}/api/v1/collections/mot-du-jour/entries?limit=5", origin)
            expected_history = [legacy_word(entry) for entry in reversed(json.loads(body))]
            body, _ = fetch(f"{legacy_url}/historique", origin)
            assert json.loads(body) == expected_history, "L'historique de la passerelle diffère"
            print("Passerelle : santé, mot du jour et historique comparés à l'API principale.")
            return
        except (URLError, TimeoutError, AssertionError):
            if attempt == 11:
                raise
            time.sleep(5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", required=True)
    parser.add_argument("--origin")
    parser.add_argument("--web-url")
    parser.add_argument("--legacy-api-url")
    args = parser.parse_args()
    for url in [args.api_url, args.web_url, args.legacy_api_url]:
        if url:
            parsed = urlsplit(url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username:
                parser.error("URL HTTP publique attendue, sans identifiants")
    parsed = urlsplit(args.web_url or "https://gbaratie.github.io")
    origin = args.origin or f"{parsed.scheme}://{parsed.netloc}"
    try:
        check_api(args.api_url.rstrip("/"), origin)
        if args.web_url:
            check_web(args.web_url, origin)
        if args.legacy_api_url:
            check_legacy(args.legacy_api_url.rstrip("/"), args.api_url.rstrip("/"), origin)
    except (AssertionError, HTTPError, URLError, TimeoutError, ValueError, KeyError) as exc:
        raise SystemExit(f"Vérification du déploiement échouée : {exc}") from exc


if __name__ == "__main__":
    main()
