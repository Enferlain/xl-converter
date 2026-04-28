<script>
  import { Handle, Position } from '@xyflow/svelte';

  let { data } = $props();

  function pct(progress) {
    const clamped = Math.max(0, Math.min(1, Number(progress) || 0));
    return `${Math.round(clamped * 100)}%`;
  }
</script>

<div class="node-shell">
  <Handle type="target" position={Position.Left} />
  <Handle type="source" position={Position.Right} />

  <article class="flow-node job-node">
    <div class="eyebrow">Step 3</div>
    <h3>Run backend job</h3>
    <p class="subtitle">Send the request, stream progress, and cancel from the same node.</p>

    <div class="status-row">
      <div>
        <span class="caption">Status</span>
        <strong>{data.job?.status || 'idle'}</strong>
      </div>
      <div>
        <span class="caption">Job</span>
        <strong>{data.job?.job_id ? data.job.job_id.slice(0, 8) : 'none'}</strong>
      </div>
    </div>

    <div class="progress-shell">
      <div class="progress-fill" style={`width: ${pct(data.progress)}`}></div>
    </div>

    <div class="copy">
      <p>{data.job?.progress_line1 || 'Ready to queue a conversion.'}</p>
      <p>{data.job?.progress_line2 || 'The backend will stream full snapshots over SSE.'}</p>
    </div>

    <div class="actions">
      <button class="primary nodrag" type="button" disabled={data.busy} onclick={data.onSubmit}>
        {data.busy ? 'Working...' : 'Queue conversion'}
      </button>
      <button class="ghost nodrag" type="button" disabled={data.busy} onclick={data.onReset}>
        Reset
      </button>
      <button class="danger nodrag" type="button" disabled={data.disableCancel || data.busy} onclick={data.onCancel}>
        Cancel
      </button>
    </div>

    {#if data.job?.error}
      <p class="error">{data.job.error}</p>
    {/if}
  </article>
</div>

<style>
  .node-shell {
    position: relative;
  }

  .flow-node {
    width: 340px;
    border-radius: 26px;
    padding: 1rem;
    color: #f8fafc;
    background:
      radial-gradient(circle at top right, rgba(255, 255, 255, 0.22), transparent 38%),
      linear-gradient(180deg, rgba(12, 74, 110, 0.96), rgba(15, 23, 42, 0.95));
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 16px 36px rgba(15, 23, 42, 0.24);
  }

  .eyebrow,
  .caption {
    text-transform: uppercase;
    letter-spacing: 0.12em;
    font-size: 0.66rem;
    font-weight: 700;
  }

  h3,
  p {
    margin: 0;
  }

  h3 {
    margin-top: 0.5rem;
    font-size: 1.2rem;
  }

  .subtitle,
  .copy p {
    color: rgba(226, 232, 240, 0.84);
    line-height: 1.45;
    font-size: 0.84rem;
  }

  .subtitle {
    margin-top: 0.36rem;
  }

  .status-row {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.8rem;
    margin-top: 0.95rem;
  }

  .status-row div {
    display: grid;
    gap: 0.24rem;
  }

  strong {
    font-size: 1rem;
  }

  .progress-shell {
    margin-top: 0.9rem;
    height: 0.68rem;
    border-radius: 999px;
    overflow: hidden;
    background: rgba(255, 255, 255, 0.1);
  }

  .progress-fill {
    height: 100%;
    border-radius: inherit;
    background: linear-gradient(90deg, #38bdf8, #f8fafc);
  }

  .copy {
    display: grid;
    gap: 0.35rem;
    margin-top: 0.85rem;
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 0.65rem;
    margin-top: 1rem;
  }

  button {
    border: none;
    border-radius: 999px;
    padding: 0.78rem 1rem;
    font: inherit;
    font-weight: 700;
  }

  .primary {
    background: linear-gradient(135deg, #fb7185, #f97316);
    color: white;
  }

  .ghost {
    background: rgba(255, 255, 255, 0.1);
    color: white;
  }

  .danger {
    background: rgba(239, 68, 68, 0.18);
    color: #fecaca;
  }

  button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .error {
    margin-top: 0.9rem;
    padding-top: 0.8rem;
    border-top: 1px solid rgba(255, 255, 255, 0.12);
    color: #fecaca;
  }
</style>
