<script lang="ts">
	import { page as pageStore } from '$app/stores';
	import EventFilters from '$lib/components/EventFilters.svelte';
	import EventCard from '$lib/components/EventCard.svelte';
	import Pagination from '$lib/components/Pagination.svelte';
	import type { PageData } from './$types';

	let { data }: { data: PageData } = $props();

	let totalPages = $derived(Math.max(1, Math.ceil(data.events.total / data.events.page_size)));
</script>

<svelte:head>
	<title>Recherche - Loggator Events</title>
</svelte:head>

<h1>Recherche d'événements</h1>

<EventFilters q={data.filters.q} startDate={data.filters.startDate} endDate={data.filters.endDate} />

<p class="count">{data.events.total} événement(s)</p>

{#if data.events.events.length === 0}
	<p class="empty">Aucun événement ne correspond à ces critères.</p>
{:else}
	{#each data.events.events as event (event.event_url)}
		<EventCard {event} />
	{/each}

	<Pagination page={data.events.page} {totalPages} currentUrl={$pageStore.url} />
{/if}

<style>
	.count {
		color: var(--muted);
		font-size: 0.9rem;
	}

	.empty {
		color: var(--muted);
		text-align: center;
		padding: 2rem 0;
	}
</style>
