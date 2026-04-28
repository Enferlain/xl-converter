<script>
  import { Handle, Position } from '@xyflow/svelte';

  let { data } = $props();
</script>

<div class="node-shell">
  <Handle type="target" position={Position.Left} />

  <article class="flow-node results-node">
    <div class="eyebrow">Step 4</div>
    <h3>Inspect results</h3>
    <p class="subtitle">Pick recent jobs and review the last backend snapshot without leaving the canvas.</p>

    <div class="snapshot">
      <div>
        <span>Completed</span>
        <strong>{data.job?.output?.completed ?? data.job?.progress_current ?? 0}</strong>
      </div>
      <div>
        <span>Total</span>
        <strong>{data.job?.output?.total ?? data.job?.progress_total ?? 0}</strong>
      </div>
      <div>
        <span>Exceptions</span>
        <strong>{data.job?.exceptions?.length ?? 0}</strong>
      </div>
    </div>

    <div class="job-list">
      {#if data.jobs.length}
        {#each data.jobs as job}
          <button
            class:selected={job.job_id === data.selectedJobId}
            class={`job-pill nodrag status-${job.status}`}
            type="button"
            onclick={() => data.onSelectJob(job.job_id)}
          >
            <strong>{job.status}</strong>
            <span>{job.job_id.slice(0, 8)}</span>
          </button>
        {/each}
      {:else}
        <p class="empty">No jobs yet. Queue one from the run node.</p>
      {/if}
    </div>

    <p class="footer">
      {#if data.updateStatus}
        {#if data.updateStatus.update_available}
          Update available: {data.updateStatus.latest_version}
        {:else}
          Backend version {data.updateStatus.current_version}
        {/if}
      {:else}
        Update status unavailable.
      {/if}
    </p>
  </article>
</div>

<style>
  .node-shell {
    position: relative;
  }

  .flow-node {
    width: 300px;
    border-radius: 26px;
    padding: 1rem;
    color: #f8fafc;
    background:
      radial-gradient(circle at top right, rgba(255, 255, 255, 0.18), transparent 38%),
      linear-gradient(180deg, rgba(6, 95, 70, 0.96), rgba(6, 78, 59, 0.94));
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 16px 36px rgba(6, 78, 59, 0.22);
  }

  .eyebrow,
  span {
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
    font-size: 1.18rem;
  }

  .subtitle,
  .footer,
  .empty {
    margin-top: 0.36rem;
    color: rgba(220, 252, 231, 0.84);
    line-height: 1.45;
    font-size: 0.84rem;
  }

  .snapshot {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.6rem;
    margin-top: 0.95rem;
  }

  .snapshot div {
    display: grid;
    gap: 0.22rem;
    border-radius: 16px;
    padding: 0.7rem;
    background: rgba(15, 23, 42, 0.18);
  }

  strong {
    font-size: 1rem;
  }

  .job-list {
    display: grid;
    gap: 0.55rem;
    margin-top: 0.9rem;
    max-height: 15rem;
    overflow: auto;
  }

  .job-pill {
    display: flex;
    justify-content: space-between;
    gap: 0.8rem;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 16px;
    background: rgba(255, 255, 255, 0.08);
    color: white;
    padding: 0.72rem 0.82rem;
    font: inherit;
  }

  .job-pill.selected {
    border-color: rgba(255, 255, 255, 0.42);
    background: rgba(255, 255, 255, 0.14);
  }

  .footer {
    margin-top: 0.95rem;
    padding-top: 0.8rem;
    border-top: 1px solid rgba(255, 255, 255, 0.12);
  }
</style>
