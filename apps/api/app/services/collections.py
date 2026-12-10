from datetime import date, timedelta

from fastapi import HTTPException

from app.models import DailyCollection, DailyEntry
from app.repositories.collections import CollectionRepository


def serialize_entry(collection: DailyCollection, entry: DailyEntry) -> dict:
    return {
        "collection_slug": collection.slug,
        "kind": collection.kind,
        "publication_date": entry.publication_date,
        "payload": entry.payload,
    }


class CollectionService:
    def __init__(self, repository: CollectionRepository):
        self.repository = repository

    def collection(self, slug: str):
        collection = self.repository.collection(slug)
        if collection is None:
            raise HTTPException(404, "Collection introuvable")
        return collection

    def entry(self, slug: str, day: date):
        collection = self.collection(slug)
        entry = self.repository.entry(collection.id, day)
        if entry is None:
            raise HTTPException(404, "Aucun contenu pour cette date")
        return serialize_entry(collection, entry)

    def entries(self, slug: str, before: date, limit: int):
        collection = self.collection(slug)
        return [
            serialize_entry(collection, entry)
            for entry in self.repository.entries(collection.id, before, limit)
        ]

    def discover(self, slug: str, day: date, exclude: list[date], limit: int):
        collection = self.collection(slug)
        entries = (
            self.repository.discover_methods(collection.id, exclude, limit)
            if collection.kind == "method"
            else self.repository.discover(collection.id, day, exclude, limit)
        )
        return [serialize_entry(collection, entry) for entry in entries]

    def today(self, day: date):
        return self._day(day, self.repository.collections(), self.repository.today_entries(day))

    def schedule(self, day: date):
        days = [day + timedelta(days=offset) for offset in range(8)]
        collections = self.repository.collections()
        by_date: dict[date, dict[int, DailyEntry]] = {current: {} for current in days}
        for entry in self.repository.scheduled_entries(days[0], days[-1]):
            by_date[entry.publication_date][entry.collection_id] = entry
        return {"days": [self._day(current, collections, by_date[current]) for current in days]}

    @staticmethod
    def _day(day: date, collections, entries):
        return {
            "date": day,
            "items": [
                {
                    "collection": collection,
                    "entry": serialize_entry(collection, entries[collection.id])
                    if collection.id in entries
                    else None,
                }
                for collection in collections
            ],
        }
