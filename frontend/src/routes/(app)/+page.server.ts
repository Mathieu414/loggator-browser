import { apiGet } from '$lib/server/api';
import type { EventsPage } from '$lib/types';
import type { PageServerLoad } from './$types';

const PAGE_SIZE = 20;

export const load: PageServerLoad = async ({ fetch, cookies, url }) => {
	const q = url.searchParams.get('q') ?? '';
	const startDate = url.searchParams.get('start_date') ?? '';
	const endDate = url.searchParams.get('end_date') ?? '';
	const page = Math.max(1, Number(url.searchParams.get('page') ?? '1') || 1);

	const params = new URLSearchParams({ page: String(page), page_size: String(PAGE_SIZE) });
	if (q) params.set('q', q);
	if (startDate) params.set('start_date', startDate);
	if (endDate) params.set('end_date', endDate);

	const events = await apiGet<EventsPage>(fetch, cookies, `/events?${params}`);

	return { events, filters: { q, startDate, endDate } };
};
