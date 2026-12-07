// Date helpers. Business dates use UK time (Europe/London), as on the server.
const LONDON = "Europe/London";

/** Today's date in London as YYYY-MM-DD (the format of `<input type="date">`). */
export function todayInLondon(now: Date = new Date()): string {
  // en-CA formats dates as YYYY-MM-DD.
  return new Intl.DateTimeFormat("en-CA", { timeZone: LONDON }).format(now);
}

/** "2026-12-08" → "8 Dec 2026". */
export function formatDate(isoDate: string): string {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(year!, month! - 1, day!)));
}

/** A UTC timestamp shown in UK time, e.g. "7 Dec 2026, 14:05". */
export function formatDateTime(isoDateTime: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: LONDON,
  }).format(new Date(isoDateTime));
}
