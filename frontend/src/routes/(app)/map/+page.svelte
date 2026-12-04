<script lang="ts">
	import { onMount } from 'svelte';
	import 'leaflet/dist/leaflet.css';
	import 'leaflet.markercluster/dist/MarkerCluster.css';
	import 'leaflet.markercluster/dist/MarkerCluster.Default.css';
	import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png';
	import markerIcon from 'leaflet/dist/images/marker-icon.png';
	import markerShadow from 'leaflet/dist/images/marker-shadow.png';
	import EventCard from '$lib/components/EventCard.svelte';
	import EventFilters from '$lib/components/EventFilters.svelte';
	import type { PageData } from './$types';

	let { data }: { data: PageData } = $props();

	let mapContainer: HTMLDivElement | undefined = $state();

	type Zone = { south: number; west: number; north: number; east: number };

	let drawing = $state(false);
	let zone: Zone | null = $state(null);

	let rectangle: import('leaflet').Rectangle | undefined;

	const selectedEvents = $derived(
		zone
			? data.events.events.filter(
					(e) =>
						e.location &&
						e.location.lat >= zone!.south &&
						e.location.lat <= zone!.north &&
						e.location.lon >= zone!.west &&
						e.location.lon <= zone!.east
				)
			: []
	);

	function setDrawing(value: boolean) {
		drawing = value;
		if (mapContainer) mapContainer.classList.toggle('drawing', value);
	}

	function clearZone() {
		rectangle?.remove();
		rectangle = undefined;
		zone = null;
		setDrawing(false);
	}

	function toggleDrawing() {
		setDrawing(!drawing);
	}

	/** Click-and-drag on the map while in drawing mode to define the rectangle. */
	function attachDrawing(L: typeof import('leaflet'), map: import('leaflet').Map) {
		const container = map.getContainer();
		let start: import('leaflet').LatLng | null = null;

		const onMouseDown = (ev: MouseEvent) => {
			if (!drawing || ev.button !== 0) return;
			// Capture phase: stop markers/clusters and map panning from also reacting.
			ev.stopPropagation();
			ev.preventDefault();
			start = map.mouseEventToLatLng(ev);
			rectangle?.remove();
			rectangle = L.rectangle(L.latLngBounds(start, start), { color: '#2563eb', weight: 2 }).addTo(map);
			zone = null;
			document.addEventListener('mousemove', onMouseMove);
			document.addEventListener('mouseup', onMouseUp);
		};

		const onMouseMove = (ev: MouseEvent) => {
			if (!start) return;
			rectangle?.setBounds(L.latLngBounds(start, map.mouseEventToLatLng(ev)));
		};

		const onMouseUp = (ev: MouseEvent) => {
			document.removeEventListener('mousemove', onMouseMove);
			document.removeEventListener('mouseup', onMouseUp);
			if (!start) return;
			const bounds = L.latLngBounds(start, map.mouseEventToLatLng(ev));
			start = null;
			// A bare click (no drag) is not a zone.
			const size = map.latLngToContainerPoint(bounds.getNorthEast()).distanceTo(
				map.latLngToContainerPoint(bounds.getSouthWest())
			);
			if (size < 5) {
				clearZone();
				return;
			}
			zone = {
				south: bounds.getSouth(),
				west: bounds.getWest(),
				north: bounds.getNorth(),
				east: bounds.getEast()
			};
			setDrawing(false);
		};

		const onKeyDown = (ev: KeyboardEvent) => {
			if (ev.key === 'Escape') {
				if (drawing) setDrawing(false);
				else clearZone();
			}
		};

		container.addEventListener('mousedown', onMouseDown, true);
		document.addEventListener('keydown', onKeyDown);

		return () => {
			container.removeEventListener('mousedown', onMouseDown, true);
			document.removeEventListener('keydown', onKeyDown);
			document.removeEventListener('mousemove', onMouseMove);
			document.removeEventListener('mouseup', onMouseUp);
		};
	}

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
		let detachDrawing: (() => void) | undefined;
		let disposed = false;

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

			if (disposed) return;
			detachDrawing = attachDrawing(L, map);
		})();

		return () => {
			disposed = true;
			detachDrawing?.();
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
	<div class="toolbar">
		<button type="button" class:active={drawing} onclick={toggleDrawing}>
			{drawing ? 'Annuler la sélection' : 'Sélectionner une zone'}
		</button>
		{#if zone}
			<button type="button" onclick={clearZone}>Effacer la zone</button>
		{/if}
		{#if drawing}
			<span class="hint">Cliquez et faites glisser sur la carte (Échap pour annuler).</span>
		{/if}
	</div>

	<div bind:this={mapContainer} class="map"></div>

	{#if zone}
		<section class="selection">
			<h2>{selectedEvents.length} événement(s) dans la zone sélectionnée</h2>
			{#if selectedEvents.length === 0}
				<p class="empty">Aucun événement dans cette zone.</p>
			{:else}
				{#each selectedEvents as event (event.event_url)}
					<EventCard {event} />
				{/each}
			{/if}
		</section>
	{/if}
{/if}

<style>
	.toolbar {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		margin-bottom: 0.6rem;
	}

	.toolbar .active {
		outline: 2px solid #2563eb;
	}

	.hint {
		color: var(--muted);
		font-size: 0.85rem;
	}

	.map:global(.drawing),
	.map:global(.drawing) :global(.leaflet-interactive),
	.map:global(.drawing) :global(.leaflet-grab) {
		cursor: crosshair;
	}

	.selection {
		margin-top: 1.25rem;
	}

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
