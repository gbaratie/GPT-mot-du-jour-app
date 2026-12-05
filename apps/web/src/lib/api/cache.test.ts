import { expect, it } from "vitest";
import { isDailyEntry, isTodayResponse, remember, savedEntries } from "./cache";
import type { DailyEntry } from "./types";

const method = {
  kind: "method",
  collection_slug: "test-methods",
  publication_date: "2026-12-05",
  payload: {
    title: "Méthode de test",
    summary: "Une idée courte.",
    steps: ["Choisir une action."],
    example: "Un exemple de test.",
    pitfall: null,
    source: null,
  },
} satisfies DailyEntry;

it("restaure les méthodes dans le cache d’aujourd’hui et les publications enregistrées", () => {
  expect(isDailyEntry(method)).toBe(true);
  expect(
    isTodayResponse({
      date: method.publication_date,
      items: [
        {
          collection: {
            slug: method.collection_slug,
            name: "Méthodes de test",
            description: "Tests",
            kind: "method",
            locale: "fr-FR",
            active: true,
            sort_order: 3,
          },
          entry: method,
        },
      ],
    }),
  ).toBe(true);
  remember(method, "test-api");
  expect(savedEntries(method.collection_slug, "test-api")).toEqual([method]);
});

it.each([
  { title: " " },
  { summary: "x".repeat(241) },
  { steps: [] },
  { steps: [null] },
  { steps: "Une étape" },
  { steps: Array(6).fill("Une étape") },
  { steps: [" "] },
  { example: {} },
  { pitfall: " " },
  { source: 42 },
])("ignore une méthode mal formée en cache (%j)", (change) => {
  const invalid = { ...method, payload: { ...method.payload, ...change } };
  expect(isDailyEntry(invalid)).toBe(false);
});
