import { redirect, type Handle } from '@sveltejs/kit';
import { authConfig, clearSessionCookie, SESSION_COOKIE, verifySessionToken } from '$lib/server/session';

const PUBLIC_PATHS = ['/login'];

export const handle: Handle = async ({ event, resolve }) => {
	const token = event.cookies.get(SESSION_COOKIE);
	event.locals.authenticated = token
		? await verifySessionToken(token, authConfig(event.platform).secret)
		: false;

	const isPublic = PUBLIC_PATHS.some((path) => event.url.pathname.startsWith(path));

	if (!isPublic && !event.locals.authenticated) {
		if (token) clearSessionCookie(event.cookies); // expired or forged
		throw redirect(303, `/login?redirectTo=${encodeURIComponent(event.url.pathname + event.url.search)}`);
	}

	return resolve(event);
};
