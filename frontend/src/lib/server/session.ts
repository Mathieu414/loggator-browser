import { error, type Cookies } from '@sveltejs/kit';

/**
 * Single-shared-password session auth with no server-side store: a correct
 * password gets a cookie holding `<expiry>.<HMAC-SHA256(expiry)>`, verified
 * on every request in hooks.server.ts. Uses Web Crypto so it runs in Workers.
 */
export const SESSION_COOKIE = 'loggator_session';
const SESSION_MAX_AGE = 60 * 60 * 24 * 7; // 7 days

const encoder = new TextEncoder();

export interface AuthConfig {
	password: string;
	secret: string;
}

/** Reads the Worker secrets, failing closed when they aren't configured. */
export function authConfig(platform: App.Platform | undefined): AuthConfig {
	const password = platform?.env?.APP_PASSWORD;
	const secret = platform?.env?.SESSION_SECRET;
	if (!password || !secret) {
		throw error(500, 'APP_PASSWORD and SESSION_SECRET must be configured');
	}
	return { password, secret };
}

function hmacKey(secret: string | Uint8Array<ArrayBuffer>, usages: KeyUsage[]): Promise<CryptoKey> {
	const raw = typeof secret === 'string' ? encoder.encode(secret) : secret;
	return crypto.subtle.importKey('raw', raw, { name: 'HMAC', hash: 'SHA-256' }, false, usages);
}

function toBase64Url(buffer: ArrayBuffer): string {
	let binary = '';
	for (const byte of new Uint8Array(buffer)) binary += String.fromCharCode(byte);
	return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function fromBase64Url(value: string): Uint8Array<ArrayBuffer> | null {
	try {
		const padded = value.replace(/-/g, '+').replace(/_/g, '/');
		const binary = atob(padded + '='.repeat((4 - (padded.length % 4)) % 4));
		return Uint8Array.from(binary, (char) => char.charCodeAt(0));
	} catch {
		return null;
	}
}

export async function createSessionToken(secret: string): Promise<string> {
	const expires = String(Math.floor(Date.now() / 1000) + SESSION_MAX_AGE);
	const key = await hmacKey(secret, ['sign']);
	const signature = await crypto.subtle.sign('HMAC', key, encoder.encode(expires));
	return `${expires}.${toBase64Url(signature)}`;
}

export async function verifySessionToken(token: string, secret: string): Promise<boolean> {
	const [expires, signature, ...rest] = token.split('.');
	if (rest.length > 0 || !expires || !signature || !/^\d+$/.test(expires)) return false;
	if (Number(expires) < Date.now() / 1000) return false;

	const signatureBytes = fromBase64Url(signature);
	if (!signatureBytes) return false;

	const key = await hmacKey(secret, ['verify']);
	return crypto.subtle.verify('HMAC', key, signatureBytes, encoder.encode(expires));
}

/**
 * Constant-time password check: HMAC the input under a throwaway key, then
 * let `verify` compare it against the expected password's tag.
 */
export async function passwordMatches(input: string, expected: string): Promise<boolean> {
	const throwaway = crypto.getRandomValues(new Uint8Array(32));
	const key = await hmacKey(throwaway, ['sign', 'verify']);
	const tag = await crypto.subtle.sign('HMAC', key, encoder.encode(input));
	return crypto.subtle.verify('HMAC', key, tag, encoder.encode(expected));
}

export function setSessionCookie(cookies: Cookies, token: string) {
	// `secure` is left to SvelteKit's default: on for https, off for http://localhost.
	cookies.set(SESSION_COOKIE, token, {
		path: '/',
		httpOnly: true,
		sameSite: 'lax',
		maxAge: SESSION_MAX_AGE
	});
}

export function clearSessionCookie(cookies: Cookies) {
	cookies.delete(SESSION_COOKIE, { path: '/' });
}
