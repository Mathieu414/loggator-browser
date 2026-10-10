import { fail, redirect } from '@sveltejs/kit';
import { authConfig, createSessionToken, passwordMatches, setSessionCookie } from '$lib/server/session';
import type { Actions, PageServerLoad } from './$types';

function safeRedirectTarget(raw: string | null): string {
	if (raw && raw.startsWith('/') && !raw.startsWith('//')) {
		return raw;
	}
	return '/';
}

export const load: PageServerLoad = ({ locals }) => {
	if (locals.authenticated) {
		throw redirect(303, '/');
	}
	return {};
};

export const actions: Actions = {
	default: async ({ request, cookies, url, platform }) => {
		const form = await request.formData();
		const password = form.get('password');

		if (typeof password !== 'string' || !password) {
			return fail(400, { error: 'Mot de passe requis' });
		}

		const config = authConfig(platform);
		if (!(await passwordMatches(password, config.password))) {
			return fail(401, { error: 'Mot de passe incorrect' });
		}

		setSessionCookie(cookies, await createSessionToken(config.secret));
		throw redirect(303, safeRedirectTarget(url.searchParams.get('redirectTo')));
	}
};
