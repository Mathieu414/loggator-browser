import { error } from '@sveltejs/kit';
import type { EventOut, EventsPage, MapEventsOut, StatusOut } from '$lib/types';

/**
 * The events snapshot published to KV by the scrape workflow
 * (backend/app/scraper/export.py). Filtering, sorting and pagination happen
 * here in memory - a port of the old backend's routers/events.py.
 */
export interface Snapshot {
	generated_at: string | null;
	events: EventOut[];
}

export interface EventFilters {
	q: string;
	startDate: string;
	endDate: string;
}

const SNAPSHOT_KEY = 'events';
const KV_CACHE_SECONDS = 60; // KV's minimum edge cache TTL

async function readSnapshot(platform: App.Platform | undefined): Promise<Snapshot> {
	const kv = platform?.env?.EVENTS;
	if (!kv) {
		throw error(500, 'KV binding EVENTS is not configured');
	}
	const snapshot = await kv.get<Snapshot>(SNAPSHOT_KEY, {
		type: 'json',
		cacheTtl: KV_CACHE_SECONDS
	});
	// Nothing published yet: behave like an empty DB.
	return snapshot ?? { generated_at: null, events: [] };
}

/** Loads the snapshot once per request, shared by the layout and page loads. */
export function getSnapshot(locals: App.Locals, platform: App.Platform | undefined): Promise<Snapshot> {
	return (locals.snapshot ??= readSnapshot(platform));
}

const EVENT_DATE = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2}):(\d{2})$/;

/** 'YYYY-MM-DD' for an event's 'YYYY-MM-DD HH:MM:SS' date, or null if unparseable. */
function eventDay(event: EventOut): string | null {
	const match = EVENT_DATE.exec(event.date ?? '');
	if (!match) return null;

	const [year, month, day, hour, minute, second] = match.slice(1).map(Number);
	// setUTCFullYear, not Date.UTC: the latter maps years 0-99 to 1900-1999,
	// and the data has typo'd dates like 0019-01-19 that must stay in year 19.
	const calendar = new Date(0);
	calendar.setUTCFullYear(year, month - 1, day);
	const validDay =
		year >= 1 &&
		calendar.getUTCFullYear() === year &&
		calendar.getUTCMonth() === month - 1 &&
		calendar.getUTCDate() === day;

	return validDay && hour <= 23 && minute <= 59 && second <= 61 ? match[0].slice(0, 10) : null;
}

function matchesDate(event: EventOut, startDate: string, endDate: string): boolean {
	const day = eventDay(event);
	// Events with no/invalid date are kept, as before.
	if (day === null) return true;
	if (startDate && day < startDate) return false;
	if (endDate && day > endDate) return false;
	return true;
}

function matchesQuery(event: EventOut, query: string): boolean {
	return event.name.toLowerCase().includes(query) || event.date.includes(query);
}

const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;

/** Filtered events, newest first (undated last; ties keep snapshot order). */
function filteredEvents(snapshot: Snapshot, filters: EventFilters): EventOut[] {
	const query = filters.q.toLowerCase();
	// Malformed date params are ignored rather than rejected.
	const startDate = ISO_DAY.test(filters.startDate) ? filters.startDate : '';
	const endDate = ISO_DAY.test(filters.endDate) ? filters.endDate : '';

	let events = snapshot.events;
	if (query) events = events.filter((e) => matchesQuery(e, query));
	if (startDate || endDate) events = events.filter((e) => matchesDate(e, startDate, endDate));

	return events
		.map((event) => ({ event, day: eventDay(event) ?? '' }))
		.sort((a, b) => (a.day < b.day ? 1 : a.day > b.day ? -1 : 0))
		.map(({ event }) => event);
}

export function listEvents(
	snapshot: Snapshot,
	filters: EventFilters,
	page: number,
	pageSize: number
): EventsPage {
	const events = filteredEvents(snapshot, filters);
	const start = (page - 1) * pageSize;

	return {
		total: events.length,
		page,
		page_size: pageSize,
		events: events.slice(start, start + pageSize)
	};
}

/** All events matching the filters that have GPS data - unpaginated, for the map. */
export function mapEvents(snapshot: Snapshot, filters: EventFilters): MapEventsOut {
	const events = filteredEvents(snapshot, filters);

	return {
		total_filtered: events.length,
		events: events.filter((e) => e.location !== null)
	};
}

export function snapshotStatus(snapshot: Snapshot): StatusOut {
	return {
		total_events: snapshot.events.length,
		db_last_modified: snapshot.generated_at
	};
}
