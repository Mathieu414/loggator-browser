import { getSnapshot, snapshotStatus } from '$lib/server/events';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = async ({ locals, platform }) => {
	const snapshot = await getSnapshot(locals, platform);
	return { status: snapshotStatus(snapshot) };
};
