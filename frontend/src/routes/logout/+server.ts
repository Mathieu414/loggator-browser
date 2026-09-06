import { redirect } from '@sveltejs/kit';
import { clearSessionCookie } from '$lib/server/api';
import type { RequestHandler } from './$types';

export const POST: RequestHandler = ({ cookies }) => {
	clearSessionCookie(cookies);
	throw redirect(303, '/login');
};
