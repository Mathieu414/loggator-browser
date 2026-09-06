<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { LayoutData } from './$types';

	let { data, children }: { data: LayoutData; children: Snippet } = $props();

	function formatLastUpdated(iso: string | null): string {
		if (!iso) return 'inconnue';
		return new Date(iso).toLocaleString('fr-FR');
	}
</script>

<div class="app-shell">
	<header class="app-header">
		<nav>
			<a href="/">Recherche</a>
			<a href="/map">Carte</a>
		</nav>
		<div class="header-right">
			<span class="status">
				{data.status.total_events} événements · maj {formatLastUpdated(data.status.db_last_modified)}
			</span>
			<form method="POST" action="/logout">
				<button type="submit">Déconnexion</button>
			</form>
		</div>
	</header>

	<main>
		{@render children()}
	</main>
</div>

<style>
	.app-shell {
		max-width: 960px;
		margin: 0 auto;
		padding: 1rem;
	}

	.app-header {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		padding-bottom: 1rem;
		margin-bottom: 1rem;
		border-bottom: 1px solid var(--border);
	}

	nav {
		display: flex;
		gap: 1rem;
		font-weight: 600;
	}

	nav a {
		text-decoration: none;
		color: var(--text);
	}

	nav a:hover {
		color: var(--accent);
	}

	.header-right {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		font-size: 0.85rem;
		color: var(--muted);
	}

	.header-right form button {
		background: none;
		border: 1px solid var(--border);
		border-radius: 6px;
		padding: 0.3rem 0.6rem;
		color: var(--text);
	}
</style>
