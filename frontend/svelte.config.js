import adapter from '@sveltejs/adapter-cloudflare';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

/** @type {import('@sveltejs/kit').Config} */
const config = {
	// Consult https://svelte.dev/docs/kit/integrations
	// for more information about preprocessors
	preprocess: vitePreprocess(),

	kit: {
		// Deploys as a Cloudflare Worker with static assets (see wrangler.jsonc).
		// In `vite dev` the adapter emulates bindings (KV, .dev.vars) locally.
		adapter: adapter()
	}
};

export default config;
