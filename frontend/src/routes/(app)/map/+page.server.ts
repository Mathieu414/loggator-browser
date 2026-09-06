import { apiGet } from '$lib/server/api';
import type { MapEventsOut } from '$lib/types';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ fetch, cookies, url }) => {
	const q = url.searchParams.get('q') ?? '';
	const startDate = url.searchParams.get('start_date') ?? '';
	const endDate = url.searchParams.get('end_date') ?? '';

	const params = new URLSearchParams();
	if (q) params.set('q', q);
	if (startDate) params.set('start_date', startDate);
	if (endDate) params.set('end_date', endDate);

	const events = await apiGet<MapEventsOut>(fetch, cookies, `/events/map?${params}`);

	return { events, filters: { q, startDate, endDate } };
};
