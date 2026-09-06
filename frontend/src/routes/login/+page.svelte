<script lang="ts">
	import type { ActionData } from './$types';

	let { form }: { form: ActionData } = $props();
</script>

<svelte:head>
	<title>Connexion - Loggator Events</title>
</svelte:head>

<div class="login-page">
	<form method="POST" class="login-card">
		<h1>Loggator Events</h1>
		<p>Entrez le mot de passe pour accéder à l'application.</p>
		<input type="password" name="password" placeholder="Mot de passe" required />
		{#if form?.error}
			<p class="error">{form.error}</p>
		{/if}
		<button type="submit">Se connecter</button>
	</form>
</div>

<style>
	.login-page {
		min-height: 100vh;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 1rem;
	}

	.login-card {
		background: var(--surface);
		border: 1px solid var(--border);
		border-radius: 12px;
		padding: 2rem;
		width: 100%;
		max-width: 320px;
		display: flex;
		flex-direction: column;
		gap: 0.75rem;
	}

	.login-card h1 {
		margin: 0;
	}

	.login-card p {
		margin: 0;
		color: var(--muted);
		font-size: 0.9rem;
	}

	input {
		padding: 0.6rem 0.75rem;
		border: 1px solid var(--border);
		border-radius: 8px;
	}

	button {
		padding: 0.6rem 0.75rem;
		border: none;
		border-radius: 8px;
		background: var(--accent);
		color: var(--accent-contrast);
		font-weight: 600;
	}

	.error {
		color: var(--danger) !important;
	}
</style>
