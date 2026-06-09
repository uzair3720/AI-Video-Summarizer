<script lang="ts">
	import { onDestroy, onMount } from 'svelte';

	const API = 'http://localhost:8000';
	const SUMMARY_LABELS: Record<string, { label: string; icon: string; desc: string }> = {
		general_transcription: { label: 'Overview', icon: '✦', desc: 'Concise summary of the main points' },
		meeting_minutes: { label: 'Meeting Minutes', icon: '◆', desc: 'Structured minutes with decisions and action items' },
		podcast_summary: { label: 'Podcast Summary', icon: '◉', desc: 'Episode highlights and key discussion points' },
		lecture_notes: { label: 'Lecture Notes', icon: '▣', desc: 'Organized notes with concepts and examples' },
		interview_highlights: { label: 'Interview Highlights', icon: '✧', desc: 'Notable quotes and main insights' }
	};

	let file: File | null = null;
	let dragActive = false;
	let uploading = false;
	let status: 'idle' | 'processing' | 'completed' | 'error' = 'idle';
	let progress = 0;
	let message = '';
	let summaries: Record<string, string> = {};
	let transcript = '';
	let activeTab = 'general_transcription';
	let theme: 'dark' | 'light' = 'dark';
	let pollTimer: ReturnType<typeof setInterval> | null = null;
	let copied = '';
	let elapsed = 0;
	let elapsedTimer: ReturnType<typeof setInterval> | null = null;

	onMount(() => {
		const saved = localStorage.getItem('theme') as 'dark' | 'light' | null;
		if (saved) {
			theme = saved;
			document.documentElement.dataset.theme = theme;
		}
	});

	function toggleTheme() {
		theme = theme === 'dark' ? 'light' : 'dark';
		document.documentElement.dataset.theme = theme;
		localStorage.setItem('theme', theme);
	}

	function handleDrop(e: DragEvent) {
		e.preventDefault();
		dragActive = false;
		if (e.dataTransfer?.files?.[0]) selectFile(e.dataTransfer.files[0]);
	}

	function selectFile(f: File) {
		file = f;
		summaries = {};
		transcript = '';
		status = 'idle';
		progress = 0;
		message = '';
	}

	function fmtSize(n: number) {
		if (n < 1024) return n + ' B';
		if (n < 1048576) return (n / 1024).toFixed(1) + ' KB';
		if (n < 1073741824) return (n / 1048576).toFixed(1) + ' MB';
		return (n / 1073741824).toFixed(2) + ' GB';
	}

	function fmtTime(s: number) {
		const m = Math.floor(s / 60);
		const r = s % 60;
		return `${m}:${r.toString().padStart(2, '0')}`;
	}

	async function startUpload() {
		if (!file) return;
		uploading = true;
		status = 'processing';
		progress = 0;
		message = 'Uploading file...';
		elapsed = 0;
		elapsedTimer = setInterval(() => elapsed++, 1000);

		const fd = new FormData();
		fd.append('file', file);
		try {
			await fetch(`${API}/upload`, { method: 'POST', body: fd });
			startPolling();
		} catch (e) {
			status = 'error';
			message = 'Upload failed. Is the backend running?';
			stopTimers();
		}
		uploading = false;
	}

	function startPolling() {
		pollTimer = setInterval(async () => {
			try {
				const r = await fetch(`${API}/status`).then((x) => x.json());
				status = r.status;
				progress = r.progress;
				message = r.message;
				if (r.status === 'completed') {
					stopTimers();
					const res = await fetch(`${API}/results`).then((x) => x.json());
					if (res.ready) {
						summaries = res.summaries;
						transcript = res.transcript;
					}
				} else if (r.status === 'error') {
					stopTimers();
				}
			} catch (e) {}
		}, 1500);
	}

	function stopTimers() {
		if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
		if (elapsedTimer) { clearInterval(elapsedTimer); elapsedTimer = null; }
	}

	onDestroy(stopTimers);

	async function copyText(key: string, text: string) {
		await navigator.clipboard.writeText(text);
		copied = key;
		setTimeout(() => (copied = ''), 1500);
	}

	function downloadText(filename: string, text: string) {
		const blob = new Blob([text], { type: 'text/markdown' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = filename;
		a.click();
		URL.revokeObjectURL(url);
	}

	function downloadZip() {
		window.location.href = `${API}/download`;
	}

	function reset() {
		file = null;
		summaries = {};
		transcript = '';
		status = 'idle';
		progress = 0;
		message = '';
		elapsed = 0;
	}

	$: tabs = [...Object.keys(SUMMARY_LABELS).filter((k) => summaries[k]), ...(transcript ? ['transcript'] : [])];
	$: hasResults = Object.keys(summaries).length > 0;
</script>

<main>
	<header>
		<div class="brand">
			<div class="logo">L</div>
			<div>
				<h1>Lumen</h1>
				<span class="tag">AI Video Summarizer</span>
			</div>
		</div>
		<button class="theme-btn" on:click={toggleTheme} aria-label="Toggle theme">
			{theme === 'dark' ? '☀' : '☾'}
		</button>
	</header>

	{#if !hasResults}
		<section class="hero">
			<div class="hero-eyebrow">Local · Private · Free</div>
			<h2>Turn any video into <span class="grad">five smart summaries</span></h2>
			<p class="sub">
				Upload a video or audio file. Lumen transcribes it locally with Whisper and generates
				meeting minutes, podcast summaries, lecture notes, interview highlights, and an overview —
				all on your machine, no cloud, no API keys.
			</p>
		</section>

		<section
			class="dropzone"
			class:dragover={dragActive}
			class:has-file={file}
			on:dragover|preventDefault={() => (dragActive = true)}
			on:dragleave={() => (dragActive = false)}
			on:drop={handleDrop}
			role="button"
			tabindex="0"
		>
			{#if !file}
				<div class="drop-icon">⬆</div>
				<h3>Drop a video here</h3>
				<p>or</p>
				<label class="browse-btn">
					Browse files
					<input
						type="file"
						accept="video/*,audio/*"
						on:change={(e) => e.currentTarget.files?.[0] && selectFile(e.currentTarget.files[0])}
						hidden
					/>
				</label>
				<p class="hint">MP4, MOV, MKV, WAV, MP3 — up to your disk's limit</p>
			{:else}
				<div class="file-card">
					<div class="file-icon">🎬</div>
					<div class="file-meta">
						<div class="file-name">{file.name}</div>
						<div class="file-size">{fmtSize(file.size)}</div>
					</div>
					<button class="ghost" on:click|stopPropagation={reset}>Change</button>
				</div>
				<button class="primary big" on:click|stopPropagation={startUpload} disabled={uploading || status === 'processing'}>
					{status === 'processing' ? 'Processing...' : 'Generate Summaries'}
				</button>
			{/if}
		</section>

		<section class="features">
			<div class="feat">
				<div class="feat-icon">⚡</div>
				<div>
					<h4>Local & Private</h4>
					<p>Whisper + Llama run on your machine. Your media never leaves the device.</p>
				</div>
			</div>
			<div class="feat">
				<div class="feat-icon">⌘</div>
				<div>
					<h4>Five Perspectives</h4>
					<p>One upload yields meeting minutes, podcast notes, lecture notes, and more.</p>
				</div>
			</div>
			<div class="feat">
				<div class="feat-icon">⬇</div>
				<div>
					<h4>Export Anywhere</h4>
					<p>Copy any summary or download the full bundle as a .zip archive.</p>
				</div>
			</div>
		</section>
	{/if}

	{#if status === 'processing' || status === 'error'}
		<section class="progress-card">
			<div class="progress-head">
				<div>
					<div class="progress-status" class:err={status === 'error'}>
						{status === 'error' ? '⚠ Error' : '● Processing'}
					</div>
					<div class="progress-msg">{message}</div>
				</div>
				<div class="elapsed">{fmtTime(elapsed)}</div>
			</div>
			<div class="progress-bar"><div class="progress-fill" style="width: {progress}%"></div></div>
			<div class="progress-pct">{progress}%</div>
		</section>
	{/if}

	{#if hasResults}
		<section class="results">
			<div class="results-head">
				<div>
					<h2>Summaries Ready</h2>
					<p class="sub">Generated in {fmtTime(elapsed)}</p>
				</div>
				<div class="actions">
					<button class="ghost" on:click={reset}>New File</button>
					<button class="primary" on:click={downloadZip}>⬇ Download .zip</button>
				</div>
			</div>

			<div class="tabs">
				{#each tabs as t}
					<button class="tab" class:active={activeTab === t} on:click={() => (activeTab = t)}>
						{#if t === 'transcript'}
							<span class="tab-icon">📝</span> Full Transcript
						{:else}
							<span class="tab-icon">{SUMMARY_LABELS[t].icon}</span> {SUMMARY_LABELS[t].label}
						{/if}
					</button>
				{/each}
			</div>

			<div class="content-card">
				{#if activeTab === 'transcript'}
					<div class="content-head">
						<div>
							<h3>Full Transcript</h3>
							<p class="sub">Raw output from Whisper</p>
						</div>
						<div class="content-actions">
							<button class="ghost small" on:click={() => copyText('transcript', transcript)}>
								{copied === 'transcript' ? '✓ Copied' : '⧉ Copy'}
							</button>
							<button class="ghost small" on:click={() => downloadText('transcript.txt', transcript)}>⬇ .txt</button>
						</div>
					</div>
					<pre class="transcript">{transcript}</pre>
				{:else}
					<div class="content-head">
						<div>
							<h3>{SUMMARY_LABELS[activeTab].label}</h3>
							<p class="sub">{SUMMARY_LABELS[activeTab].desc}</p>
						</div>
						<div class="content-actions">
							<button class="ghost small" on:click={() => copyText(activeTab, summaries[activeTab])}>
								{copied === activeTab ? '✓ Copied' : '⧉ Copy'}
							</button>
							<button class="ghost small" on:click={() => downloadText(`${activeTab}.md`, summaries[activeTab])}>
								⬇ .md
							</button>
						</div>
					</div>
					<div class="summary-text">{summaries[activeTab]}</div>
				{/if}
			</div>
		</section>
	{/if}

	<footer>
		<span>Built with Whisper + Llama, running locally.</span>
	</footer>
</main>

<style>
	main { position: relative; z-index: 1; max-width: 1100px; margin: 0 auto; padding: 32px 24px 80px; }
	header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 48px; }
	.brand { display: flex; align-items: center; gap: 14px; }
	.logo {
		width: 42px; height: 42px;
		display: grid; place-items: center;
		font-weight: 800; font-size: 20px; color: white;
		background: linear-gradient(135deg, var(--accent), var(--accent-2));
		border-radius: 12px;
		box-shadow: 0 8px 24px rgba(124, 92, 255, 0.35);
	}
	h1 { margin: 0; font-size: 20px; font-weight: 700; letter-spacing: -0.01em; }
	.tag { font-size: 12px; color: var(--text-dim); }
	.theme-btn {
		width: 40px; height: 40px;
		display: grid; place-items: center;
		border-radius: 10px;
		background: var(--surface);
		border: 1px solid var(--border);
		font-size: 18px;
		transition: background 0.2s;
	}
	.theme-btn:hover { background: var(--surface-2); }

	.hero { text-align: center; margin: 40px 0 56px; }
	.hero-eyebrow {
		display: inline-block;
		padding: 6px 14px;
		font-size: 12px;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--text-dim);
		background: var(--surface);
		border: 1px solid var(--border);
		border-radius: 100px;
		margin-bottom: 20px;
	}
	.hero h2 {
		font-size: clamp(32px, 5vw, 52px);
		font-weight: 800;
		letter-spacing: -0.025em;
		line-height: 1.1;
		margin: 0 0 18px;
	}
	.grad {
		background: linear-gradient(135deg, var(--accent), var(--accent-2));
		-webkit-background-clip: text;
		background-clip: text;
		color: transparent;
	}
	.sub { color: var(--text-dim); max-width: 620px; margin: 0 auto; line-height: 1.6; font-size: 16px; }

	.dropzone {
		background: var(--surface);
		border: 1.5px dashed var(--border);
		border-radius: 20px;
		padding: 56px 32px;
		text-align: center;
		transition: all 0.25s ease;
		margin-bottom: 32px;
	}
	.dropzone.dragover { border-color: var(--accent); background: var(--surface-2); transform: scale(1.01); }
	.dropzone.has-file { padding: 32px; }
	.drop-icon { font-size: 48px; opacity: 0.6; margin-bottom: 16px; }
	.dropzone h3 { font-size: 22px; margin: 0 0 8px; font-weight: 600; }
	.dropzone p { color: var(--text-dim); margin: 8px 0; }
	.hint { font-size: 13px; margin-top: 12px !important; }
	.browse-btn {
		display: inline-block;
		padding: 10px 20px;
		background: var(--surface-2);
		border: 1px solid var(--border);
		border-radius: 10px;
		font-weight: 500;
		cursor: pointer;
		transition: all 0.2s;
		margin: 8px 0;
	}
	.browse-btn:hover { background: var(--accent); border-color: var(--accent); color: white; }

	.file-card {
		display: flex;
		align-items: center;
		gap: 16px;
		padding: 16px;
		background: var(--surface-2);
		border-radius: 12px;
		margin-bottom: 16px;
	}
	.file-icon { font-size: 32px; }
	.file-meta { flex: 1; text-align: left; }
	.file-name { font-weight: 600; }
	.file-size { font-size: 13px; color: var(--text-dim); margin-top: 2px; }

	.primary {
		background: linear-gradient(135deg, var(--accent), #6b4ff5);
		color: white;
		padding: 10px 20px;
		border-radius: 10px;
		font-weight: 600;
		transition: transform 0.15s, box-shadow 0.15s;
	}
	.primary:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 10px 30px rgba(124, 92, 255, 0.4); }
	.primary:disabled { opacity: 0.5; cursor: not-allowed; }
	.primary.big { padding: 14px 32px; font-size: 16px; }
	.ghost {
		padding: 10px 18px;
		background: var(--surface);
		border: 1px solid var(--border);
		border-radius: 10px;
		font-weight: 500;
		transition: background 0.2s;
	}
	.ghost:hover { background: var(--surface-2); }
	.ghost.small { padding: 6px 12px; font-size: 13px; }

	.features {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
		gap: 16px;
		margin-bottom: 40px;
	}
	.feat {
		display: flex;
		gap: 14px;
		padding: 20px;
		background: var(--surface);
		border: 1px solid var(--border);
		border-radius: 14px;
	}
	.feat-icon {
		width: 38px; height: 38px;
		display: grid; place-items: center;
		background: var(--surface-2);
		border-radius: 10px;
		font-size: 18px;
		flex-shrink: 0;
	}
	.feat h4 { margin: 0 0 4px; font-size: 15px; font-weight: 600; }
	.feat p { margin: 0; font-size: 13px; color: var(--text-dim); line-height: 1.5; }

	.progress-card {
		background: var(--surface);
		border: 1px solid var(--border);
		border-radius: var(--radius);
		padding: 24px;
		margin: 24px 0;
	}
	.progress-head { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px; }
	.progress-status { font-weight: 600; color: var(--accent-2); margin-bottom: 4px; }
	.progress-status.err { color: var(--danger); }
	.progress-msg { color: var(--text-dim); font-size: 14px; }
	.elapsed {
		font-family: 'JetBrains Mono', monospace;
		font-size: 14px;
		color: var(--text-dim);
		padding: 4px 10px;
		background: var(--surface-2);
		border-radius: 8px;
	}
	.progress-bar { height: 8px; background: var(--surface-2); border-radius: 100px; overflow: hidden; }
	.progress-fill {
		height: 100%;
		background: linear-gradient(90deg, var(--accent), var(--accent-2));
		border-radius: 100px;
		transition: width 0.4s ease;
	}
	.progress-pct {
		text-align: right;
		font-size: 12px;
		color: var(--text-dim);
		margin-top: 6px;
		font-family: 'JetBrains Mono', monospace;
	}

	.results { margin-top: 24px; }
	.results-head {
		display: flex;
		justify-content: space-between;
		align-items: flex-end;
		margin-bottom: 24px;
		gap: 16px;
		flex-wrap: wrap;
	}
	.results-head h2 { margin: 0 0 4px; font-size: 28px; font-weight: 700; letter-spacing: -0.02em; }
	.actions { display: flex; gap: 10px; }

	.tabs {
		display: flex;
		gap: 6px;
		overflow-x: auto;
		padding-bottom: 4px;
		margin-bottom: 16px;
		border-bottom: 1px solid var(--border);
	}
	.tab {
		padding: 10px 16px;
		font-size: 14px;
		font-weight: 500;
		color: var(--text-dim);
		border-radius: 10px 10px 0 0;
		white-space: nowrap;
		display: flex;
		align-items: center;
		gap: 8px;
		border-bottom: 2px solid transparent;
		transition: all 0.15s;
	}
	.tab:hover { color: var(--text); background: var(--surface); }
	.tab.active { color: var(--text); border-bottom-color: var(--accent); }
	.tab-icon { color: var(--accent-2); }

	.content-card {
		background: var(--surface);
		border: 1px solid var(--border);
		border-radius: var(--radius);
		padding: 28px;
	}
	.content-head { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px; gap: 16px; }
	.content-head h3 { margin: 0 0 4px; font-size: 20px; font-weight: 700; }
	.content-head .sub { text-align: left; margin: 0; font-size: 13px; }
	.content-actions { display: flex; gap: 8px; }

	.summary-text {
		white-space: pre-wrap;
		line-height: 1.7;
		font-size: 15px;
		color: var(--text);
		max-height: 70vh;
		overflow-y: auto;
	}
	.transcript {
		font-family: 'JetBrains Mono', monospace;
		font-size: 13px;
		line-height: 1.7;
		color: var(--text-dim);
		white-space: pre-wrap;
		max-height: 70vh;
		overflow-y: auto;
		margin: 0;
	}

	footer { margin-top: 60px; text-align: center; font-size: 13px; color: var(--text-dim); }
</style>
