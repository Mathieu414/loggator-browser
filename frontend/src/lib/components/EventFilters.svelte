<script lang="ts">
	let { q = '', startDate = '', endDate = '' }: { q?: string; startDate?: string; endDate?: string } =
		$props();
</script>

<form method="GET" class="filters">
	<input type="text" name="q" value={q} placeholder="Nom ou date de l'événement" />
	<label>
		Du
		<input type="date" name="start_date" value={startDate} />
	</label>
	<label>
		Au
		<input type="date" name="end_date" value={endDate} />
	</label>
	<button type="submit">Filtrer</button>
</form>

<style>
	.filters {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.75rem;
		background: var(--surface);
		border: 1px solid var(--border);
		border-radius: 10px;
		padding: 0.75rem;
		margin-bottom: 1rem;
	}

	.filters input[type='text'] {
		flex: 1 1 220px;
	}

	label {
		display: flex;
		align-items: center;
		gap: 0.4rem;
		font-size: 0.85rem;
		color: var(--muted);
	}

	input {
		padding: 0.45rem 0.6rem;
		border: 1px solid var(--border);
		border-radius: 6px;
	}

	button {
		padding: 0.45rem 0.9rem;
		border: none;
		border-radius: 6px;
		background: var(--accent);
		color: var(--accent-contrast);
		font-weight: 600;
	}
</style>
