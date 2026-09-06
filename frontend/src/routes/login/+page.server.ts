import { fail, redirect } from '@sveltejs/kit';
import { loginToBackend, setSessionCookie, SESSION_COOKIE } from '$lib/server/api';
import type { Actions, PageServerLoad } from './$types';

function safeRedirectTarget(raw: string | null): string {
	if (raw && raw.startsWith('/') && !raw.startsWith('//')) {
		return raw;
	}
	return '/';
}

export const load: PageServerLoad = ({ cookies }) => {
	if (cookies.get(SESSION_COOKIE)) {
		throw redirect(303, '/');
	}
	return {};
};

export const actions: Actions = {
	default: async ({ request, fetch, cookies, url }) => {
		const form = await request.formData();
		const password = form.get('password');

		if (typeof password !== 'string' || !password) {
			return fail(400, { error: 'Mot de passe requis' });
		}

		const token = await loginToBackend(fetch, password);
		if (!token) {
			return fail(401, { error: 'Mot de passe incorrect' });
		}

		setSessionCookie(cookies, token);
		throw redirect(303, safeRedirectTarget(url.searchParams.get('redirectTo')));
	}
};
