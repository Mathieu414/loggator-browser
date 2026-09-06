import { apiGet } from '$lib/server/api';
import type { StatusOut } from '$lib/types';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = async ({ fetch, cookies }) => {
	const status = await apiGet<StatusOut>(fetch, cookies, '/status');
	return { status };
};
