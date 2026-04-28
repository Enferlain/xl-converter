<script>
  import { Handle, Position } from '@xyflow/svelte';

  let { data } = $props();
</script>

<div class="node-shell">
  <Handle type="source" position={Position.Right} />

  <article class="flow-node presets-node">
    <div class="eyebrow">Launchpad</div>
    <h3>Preset starts</h3>
    <p class="subtitle">Stamp a proven profile onto the graph, then fine-tune downstream nodes.</p>

    <div class="preset-list">
      {#each data.presets as preset}
        <button class="preset nodrag" type="button" onclick={() => data.onApplyPreset(preset.id)}>
          <strong>{preset.name}</strong>
          <span>{preset.summary}</span>
        </button>
      {/each}
    </div>
  </article>
</div>

<style>
  .node-shell {
    position: relative;
  }

  .flow-node {
    width: 250px;
    border-radius: 24px;
    padding: 1rem;
    color: #fff7ed;
    background:
      radial-gradient(circle at top right, rgba(255, 255, 255, 0.16), transparent 40%),
      linear-gradient(180deg, rgba(127, 29, 29, 0.96), rgba(120, 53, 15, 0.94));
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 16px 36px rgba(127, 29, 29, 0.22);
  }

  .eyebrow,
  span {
    text-transform: uppercase;
    letter-spacing: 0.12em;
    font-size: 0.64rem;
    font-weight: 700;
  }

  h3,
  p {
    margin: 0;
  }

  h3 {
    margin-top: 0.45rem;
    font-size: 1.15rem;
  }

  .subtitle {
    margin-top: 0.34rem;
    color: rgba(255, 237, 213, 0.84);
    line-height: 1.45;
    font-size: 0.82rem;
  }

  .preset-list {
    display: grid;
    gap: 0.6rem;
    margin-top: 0.9rem;
  }

  .preset {
    display: grid;
    gap: 0.24rem;
    text-align: left;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 16px;
    padding: 0.72rem 0.8rem;
    background: rgba(15, 23, 42, 0.16);
    color: inherit;
    font: inherit;
  }

  .preset strong {
    font-size: 0.94rem;
  }

  .preset span {
    text-transform: none;
    letter-spacing: 0;
    font-size: 0.77rem;
    font-weight: 500;
    color: rgba(255, 237, 213, 0.78);
  }
</style>
