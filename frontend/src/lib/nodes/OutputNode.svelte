<script>
  import { Handle, Position } from '@xyflow/svelte';

  let { data } = $props();

  const toggles = [
    ['customOutputDir', 'Custom output directory'],
    ['keepDirStruct', 'Keep folder structure'],
    ['deleteOriginal', 'Delete originals'],
  ];
</script>

<div class="node-shell">
  <Handle type="target" position={Position.Left} />
  <Handle type="source" position={Position.Right} />

  <article class="flow-node output-node">
    <div class="eyebrow">Step 3</div>
    <h3>Output policy</h3>
    <p class="subtitle">Control overwrite behavior, folder routing, and cleanup rules.</p>

    <div class="grid">
      <label>
        <span>Conflict mode</span>
        <select class="nodrag" value={data.form.ifFileExists} onchange={(event) => data.onFieldChange('ifFileExists', event.currentTarget.value)}>
          {#each data.options.conflicts as option}
            <option value={option}>{option}</option>
          {/each}
        </select>
      </label>

      <label>
        <span>Delete mode</span>
        <select class="nodrag" value={data.form.deleteOriginalMode} onchange={(event) => data.onFieldChange('deleteOriginalMode', event.currentTarget.value)}>
          {#each data.options.deleteModes as option}
            <option value={option}>{option}</option>
          {/each}
        </select>
      </label>
    </div>

    <div class="toggles">
      {#each toggles as [field, label]}
        <label class="toggle">
          <input class="nodrag" type="checkbox" checked={data.form[field]} onchange={(event) => data.onFieldChange(field, event.currentTarget.checked)} />
          <span>{label}</span>
        </label>
      {/each}
    </div>

    {#if data.form.customOutputDir}
      <label class="stack">
        <span>Output path</span>
        <input class="nodrag" value={data.form.customOutputDirPath} placeholder="/outputs/converted" oninput={(event) => data.onFieldChange('customOutputDirPath', event.currentTarget.value)} />
      </label>
    {/if}

    <div class="pool">
      <span>Smallest-lossless pool</span>
      <div class="pool-toggles">
        <label><input class="nodrag" type="checkbox" checked={data.form.smallestPng} onchange={(event) => data.onFieldChange('smallestPng', event.currentTarget.checked)} /> PNG</label>
        <label><input class="nodrag" type="checkbox" checked={data.form.smallestWebp} onchange={(event) => data.onFieldChange('smallestWebp', event.currentTarget.checked)} /> WebP</label>
        <label><input class="nodrag" type="checkbox" checked={data.form.smallestJxl} onchange={(event) => data.onFieldChange('smallestJxl', event.currentTarget.checked)} /> JXL</label>
      </div>
    </div>
  </article>
</div>

<style>
  .node-shell {
    position: relative;
  }

  .flow-node {
    width: 320px;
    border-radius: 26px;
    padding: 1rem;
    color: #f8fafc;
    background:
      radial-gradient(circle at top right, rgba(255, 255, 255, 0.18), transparent 40%),
      linear-gradient(180deg, rgba(67, 56, 202, 0.94), rgba(30, 41, 59, 0.95));
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 16px 36px rgba(67, 56, 202, 0.2);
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

  .subtitle {
    margin-top: 0.36rem;
    color: rgba(224, 231, 255, 0.84);
    line-height: 1.45;
    font-size: 0.84rem;
  }

  .grid {
    display: grid;
    gap: 0.8rem;
    margin-top: 1rem;
  }

  label,
  .stack {
    display: grid;
    gap: 0.36rem;
  }

  input,
  select {
    width: 100%;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 14px;
    background: rgba(15, 23, 42, 0.24);
    color: white;
    padding: 0.72rem 0.82rem;
    font: inherit;
  }

  .toggles,
  .pool-toggles {
    display: grid;
    gap: 0.55rem;
    margin-top: 0.9rem;
  }

  .toggle,
  .pool-toggles label {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    color: rgba(224, 231, 255, 0.9);
  }

  .toggle span,
  .pool-toggles label {
    text-transform: none;
    letter-spacing: 0;
    font-size: 0.82rem;
    font-weight: 500;
  }

  .pool {
    margin-top: 0.95rem;
    padding-top: 0.85rem;
    border-top: 1px solid rgba(255, 255, 255, 0.12);
  }
</style>
