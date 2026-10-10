import { getSnapshot, listEvents } from '$lib/server/events';
import type { PageServerLoad } from './$types';

const PAGE_SIZE = 20;

export const load: PageServerLoad = async ({ locals, platform, url }) => {
	const q = url.searchParams.get('q') ?? '';
	const startDate = url.searchParams.get('start_date') ?? '';
	const endDate = url.searchParams.get('end_date') ?? '';
	const page = Math.max(1, Number(url.searchParams.get('page') ?? '1') || 1);

	const snapshot = await getSnapshot(locals, platform);
	const events = listEvents(snapshot, { q, startDate, endDate }, page, PAGE_SIZE);

	return { events, filters: { q, startDate, endDate } };
};
