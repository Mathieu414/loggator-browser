import { env } from '$env/dynamic/private';
import { error, redirect, type Cookies } from '@sveltejs/kit';

// Same cookie name the backend issues (backend/app/auth.py: COOKIE_NAME).
// SvelteKit re-hosts that exact token as its own cookie so the browser
// only ever talks to this app - the backend is never called from the client.
export const SESSION_COOKIE = 'loggator_session';
const SESSION_MAX_AGE = 60 * 60 * 24 * 7; // 7 days, mirrors backend/app/auth.py

type FetchFn = typeof fetch;

function apiUrl(path: string): string {
	return `${env.API_BASE_URL}${path}`;
}

export async function loginToBackend(fetchFn: FetchFn, password: string): Promise<string | null> {
	const response = await fetchFn(apiUrl('/auth/login'), {
		method: 'POST',
		headers: { 'content-type': 'application/json' },
		body: JSON.stringify({ password })
	});

	if (!response.ok) {
		return null;
	}

	const data = (await response.json()) as { token: string };
	return data.token;
}

export function setSessionCookie(cookies: Cookies, token: string) {
	cookies.set(SESSION_COOKIE, token, {
		path: '/',
		httpOnly: true,
		sameSite: 'lax',
		secure: process.env.NODE_ENV === 'production',
		maxAge: SESSION_MAX_AGE
	});
}

export function clearSessionCookie(cookies: Cookies) {
	cookies.delete(SESSION_COOKIE, { path: '/' });
}

/**
 * GET helper for load functions/actions: forwards the session cookie to the
 * backend, redirects to /login if there's no session or the backend says
 * it's no longer valid, and throws a SvelteKit error for anything else.
 */
export async function apiGet<T>(
	fetchFn: FetchFn,
	cookies: Cookies,
	path: string
): Promise<T> {
	const token = cookies.get(SESSION_COOKIE);
	if (!token) {
		throw redirect(303, '/login');
	}

	const response = await fetchFn(apiUrl(path), {
		headers: { cookie: `${SESSION_COOKIE}=${token}` }
	});

	if (response.status === 401) {
		clearSessionCookie(cookies);
		throw redirect(303, '/login');
	}
	if (!response.ok) {
		throw error(response.status, await response.text());
	}

	return response.json() as Promise<T>;
}
