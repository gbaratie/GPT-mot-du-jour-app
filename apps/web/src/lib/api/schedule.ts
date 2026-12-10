import { addCalendarDays, parisDate } from "../dates";
import { isTodayResponse } from "./cache";
import type { TodayResponse } from "./types";

const KEY = "daily-schedule-v1";
const RETRY_AFTER = 15 * 60 * 1000;
const TIMEOUT = 90000;
const WINDOW = 8;
type Schedule = { days: TodayResponse[]; saved: number };
const pending = new Map<string, Promise<void>>();

function isSchedule(value: unknown): value is Pick<Schedule, "days"> {
  if (!value || typeof value !== "object" || !("days" in value)) return false;
  const { days } = value;
  return (
    Array.isArray(days) &&
    days.length === WINDOW &&
    days.every(isTodayResponse) &&
    days.every((day, offset) => day.date === addCalendarDays(days[0].date, offset))
  );
}

function read(scope: string): Schedule | undefined {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(`${KEY}:${scope}`) ?? "null");
    if (!isSchedule(value) || !("saved" in value) || typeof value.saved !== "number") return;
    if (!Number.isFinite(value.saved) || value.saved > Date.now()) return;
    // Keep the entire batch through its final Paris calendar date, including during DST changes.
    if (value.days.at(-1)!.date < parisDate()) return;
    return { days: value.days, saved: value.saved };
  } catch {
    // Invalid JSON or unavailable storage.
  }
}

export function scheduledDay(scope: string, date = parisDate()): TodayResponse | undefined {
  return read(scope)?.days.find((day) => day.date === date);
}

export async function refreshSchedule(scope: string): Promise<void> {
  const inFlight = pending.get(scope);
  if (inFlight) return inFlight;
  const stored = read(scope);
  if (stored?.days[0].date === parisDate() && Date.now() - stored.saved < RETRY_AFTER) return;

  const request = (async () => {
    try {
      const response = await fetch(`${scope}/api/v1/schedule`, {
        headers: { Accept: "application/json" },
        cache: "no-store",
        signal: AbortSignal.timeout(TIMEOUT),
      });
      if (!response.ok) return;
      const value: unknown = await response.json();
      if (!isSchedule(value)) return;
      localStorage.setItem(`${KEY}:${scope}`, JSON.stringify({ ...value, saved: Date.now() }));
    } catch {
      // A failure must not discard the prior window or interfere with the normal UI.
    }
  })();
  pending.set(scope, request);
  try {
    await request;
  } finally {
    pending.delete(scope);
  }
}
