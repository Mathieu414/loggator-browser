<script lang="ts">
	let {
		page,
		totalPages,
		currentUrl
	}: { page: number; totalPages: number; currentUrl: URL } = $props();

	function hrefForPage(targetPage: number): string {
		const params = new URLSearchParams(currentUrl.search);
		params.set('page', String(targetPage));
		return `${currentUrl.pathname}?${params}`;
	}
</script>

<nav class="pagination">
	{#if page > 1}
		<a href={hrefForPage(page - 1)}>← Précédent</a>
	{:else}
		<span class="disabled">← Précédent</span>
	{/if}

	<span class="page-indicator">Page {page} / {totalPages}</span>

	{#if page < totalPages}
		<a href={hrefForPage(page + 1)}>Suivant →</a>
	{:else}
		<span class="disabled">Suivant →</span>
	{/if}
</nav>

<style>
	.pagination {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 1.5rem;
		margin-top: 1rem;
	}

	.disabled {
		color: var(--muted);
	}

	.page-indicator {
		font-size: 0.9rem;
		color: var(--muted);
	}
</style>
