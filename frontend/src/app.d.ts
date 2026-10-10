import type { KVNamespace } from '@cloudflare/workers-types';
import type { Snapshot } from '$lib/server/events';

// See https://svelte.dev/docs/kit/types#app.d.ts
// for information about these interfaces
declare global {
	namespace App {
		// interface Error {}
		interface Locals {
			/** Set by hooks.server.ts: the request carries a valid session cookie. */
			authenticated: boolean;
			/** Per-request memo so the layout and page loads share one KV read. */
			snapshot?: Promise<Snapshot>;
		}
		// interface PageData {}
		// interface PageState {}
		interface Platform {
			env: {
				/** KV namespace holding the `events` snapshot (wrangler.jsonc). */
				EVENTS: KVNamespace;
				/** Shared login password - a Worker secret (.dev.vars locally). */
				APP_PASSWORD?: string;
				/** Signs session cookies - a Worker secret (.dev.vars locally). */
				SESSION_SECRET?: string;
			};
		}
	}
}

export {};
