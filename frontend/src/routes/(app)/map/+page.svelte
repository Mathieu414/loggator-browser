<script lang="ts">
	import { onMount } from 'svelte';
	import 'leaflet/dist/leaflet.css';
	import 'leaflet.markercluster/dist/MarkerCluster.css';
	import 'leaflet.markercluster/dist/MarkerCluster.Default.css';
	import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png';
	import markerIcon from 'leaflet/dist/images/marker-icon.png';
	import markerShadow from 'leaflet/dist/images/marker-shadow.png';
	import EventFilters from '$lib/components/EventFilters.svelte';
	import type { PageData } from './$types';

	let { data }: { data: PageData } = $props();

	let mapContainer: HTMLDivElement | undefined = $state();

	function escapeHtml(value: string): string {
		const entities: Record<string, string> = {
			'&': '&amp;',
			'<': '&lt;',
			'>': '&gt;',
			'"': '&quot;',
			"'": '&#39;'
		};
		return value.replace(/[&<>"']/g, (c) => entities[c]);
	}

	onMount(() => {
		let map: import('leaflet').Map | undefined;

		(async () => {
			const L = (await import('leaflet')).default;
			await import('leaflet.markercluster');

			// Vite bundles Leaflet's default marker images at hashed URLs, which
			// breaks Leaflet's own CSS-relative lookup unless we point it here.
			delete (L.Icon.Default.prototype as unknown as { _getIconUrl?: unknown })._getIconUrl;
			L.Icon.Default.mergeOptions({
				iconRetinaUrl: markerIcon2x,
				iconUrl: markerIcon,
				shadowUrl: markerShadow
			});

			map = L.map(mapContainer!).setView([46.2, 2.2], 6);
			L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
				attribution: '&copy; OpenStreetMap contributors'
			}).addTo(map);

			const cluster = (L as unknown as { markerClusterGroup: () => L.LayerGroup }).markerClusterGroup();

			for (const event of data.events.events) {
				if (!event.location) continue;
				const marker = L.marker([event.location.lat, event.location.lon]);
				const links = [
					event.event_url ? `<a href="${event.event_url}" target="_blank" rel="noreferrer">Événement</a>` : '',
					event.export_url ? `<a href="${event.export_url}" target="_blank" rel="noreferrer">Export</a>` : ''
				]
					.filter(Boolean)
					.join(' · ');

				marker.bindPopup(
					`<b>${escapeHtml(event.name)}</b><br><i>${escapeHtml(event.date)}</i>${links ? `<br>${links}` : ''}`
				);
				marker.bindTooltip(event.name);
				cluster.addLayer(marker);
			}

			map.addLayer(cluster);
		})();

		return () => {
			map?.remove();
		};
	});
</script>

<svelte:head>
	<title>Carte - Loggator Events</title>
</svelte:head>

<h1>Carte des événements</h1>

<EventFilters q={data.filters.q} startDate={data.filters.startDate} endDate={data.filters.endDate} />

<p class="count">
	{data.events.events.length} / {data.events.total_filtered} événement(s) filtrés ont des données de localisation
</p>

{#if data.events.events.length === 0}
	<p class="empty">Aucun événement avec données de localisation à afficher.</p>
{:else}
	<div bind:this={mapContainer} class="map"></div>
{/if}

<style>
	.map {
		height: 600px;
		width: 100%;
		border-radius: 10px;
		border: 1px solid var(--border);
	}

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
