import { getSnapshot, mapEvents } from '$lib/server/events';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ locals, platform, url }) => {
	const q = url.searchParams.get('q') ?? '';
	const startDate = url.searchParams.get('start_date') ?? '';
	const endDate = url.searchParams.get('end_date') ?? '';

	const snapshot = await getSnapshot(locals, platform);
	const events = mapEvents(snapshot, { q, startDate, endDate });

	return { events, filters: { q, startDate, endDate } };
};
