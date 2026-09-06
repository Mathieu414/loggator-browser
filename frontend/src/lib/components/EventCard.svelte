<script lang="ts">
	import type { EventOut } from '$lib/types';

	let { event }: { event: EventOut } = $props();

	function formatDate(raw: string): string {
		const match = raw.match(/^(\d{4})-(\d{2})-(\d{2})/);
		if (!match) return raw || 'Date inconnue';
		const [, y, m, d] = match;
		return `${d}/${m}/${y}`;
	}
</script>

<div class="event-card">
	<div class="event-info">
		<strong>{event.name}</strong>
		<span class="date">{formatDate(event.date)}</span>
		<div class="links">
			{#if event.event_url}
				<a href={event.event_url} target="_blank" rel="noreferrer">Voir l'événement</a>
			{/if}
			{#if event.export_url}
				<a href={event.export_url} target="_blank" rel="noreferrer">Export</a>
			{/if}
		</div>
	</div>
	<div class="event-location">
		{#if event.location}
			<span>📍 {event.location.lat.toFixed(4)}, {event.location.lon.toFixed(4)}</span>
			<a
				href={`https://www.google.com/maps?q=${event.location.lat},${event.location.lon}`}
				target="_blank"
				rel="noreferrer"
			>
				Ouvrir la carte
			</a>
		{:else}
			<span class="muted">Pas de localisation</span>
		{/if}
	</div>
</div>

<style>
	.event-card {
		display: flex;
		justify-content: space-between;
		gap: 1rem;
		background: var(--surface);
		border: 1px solid var(--border);
		border-radius: 10px;
		padding: 0.9rem 1rem;
		margin-bottom: 0.6rem;
	}

	.event-info {
		display: flex;
		flex-direction: column;
		gap: 0.3rem;
	}

	.date {
		color: var(--muted);
		font-size: 0.85rem;
	}

	.links {
		display: flex;
		gap: 0.75rem;
		font-size: 0.85rem;
		margin-top: 0.2rem;
	}

	.event-location {
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		gap: 0.3rem;
		font-size: 0.85rem;
		text-align: right;
		white-space: nowrap;
	}

	.muted {
		color: var(--muted);
	}
</style>
