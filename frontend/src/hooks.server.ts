import { redirect, type Handle } from '@sveltejs/kit';
import { SESSION_COOKIE } from '$lib/server/api';

// Only a presence check - the backend is the actual source of truth and
// verifies the token's signature/expiry on every request. This just avoids
// rendering protected pages at all when there's clearly no session yet.
const PUBLIC_PATHS = ['/login'];

export const handle: Handle = async ({ event, resolve }) => {
	const isPublic = PUBLIC_PATHS.some((path) => event.url.pathname.startsWith(path));

	if (!isPublic && !event.cookies.get(SESSION_COOKIE)) {
		throw redirect(303, `/login?redirectTo=${encodeURIComponent(event.url.pathname + event.url.search)}`);
	}

	return resolve(event);
};
