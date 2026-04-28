<script>
  import { Handle, Position } from '@xyflow/svelte';

  let { data } = $props();

  const yesNo = [
    ['lossless', 'Lossless'],
    ['intelligentEffort', 'Intelligent effort'],
    ['jxlModular', 'JXL modular'],
    ['keepTimestamps', 'Preserve timestamps'],
    ['downscalingEnabled', 'Enable downscaling'],
  ];
</script>

<div class="node-shell">
  <Handle type="target" position={Position.Left} />
  <Handle type="source" position={Position.Right} />

  <article class="flow-node encode-node">
    <div class="eyebrow">Step 2</div>
    <h3>Encode core</h3>
    <p class="subtitle">Choose target format, throughput, and the main image-processing behavior.</p>

    <div class="grid">
      <label>
        <span>Format</span>
        <select class="nodrag" value={data.form.format} onchange={(event) => data.onFieldChange('format', event.currentTarget.value)}>
          {#each data.options.formats as option}
            <option value={option}>{option}</option>
          {/each}
        </select>
      </label>

      <label>
        <span>Metadata</span>
        <select class="nodrag" value={data.form.keepMetadata} onchange={(event) => data.onFieldChange('keepMetadata', event.currentTarget.value)}>
          {#each data.options.metadata as option}
            <option value={option}>{option}</option>
          {/each}
        </select>
      </label>

      <label>
        <span>Quality</span>
        <input class="nodrag" type="number" min="1" max="100" value={data.form.quality} oninput={(event) => data.onFieldChange('quality', Number(event.currentTarget.value))} />
      </label>

      <label>
        <span>Effort</span>
        <input class="nodrag" type="number" min="1" max="10" value={data.form.effort} oninput={(event) => data.onFieldChange('effort', Number(event.currentTarget.value))} />
      </label>

      <label>
        <span>Threads</span>
        <input class="nodrag" type="number" min="1" max="32" value={data.form.usedThreadCount} oninput={(event) => data.onFieldChange('usedThreadCount', Number(event.currentTarget.value))} />
      </label>

      <label>
        <span>Order</span>
        <select class="nodrag" value={data.form.processingOrder} onchange={(event) => data.onFieldChange('processingOrder', event.currentTarget.value)}>
          {#each data.options.orders as option}
            <option value={option}>{option}</option>
          {/each}
        </select>
      </label>
    </div>

    <div class="toggles">
      {#each yesNo as [field, label]}
        <label class="toggle">
          <input class="nodrag" type="checkbox" checked={data.form[field]} onchange={(event) => data.onFieldChange(field, event.currentTarget.checked)} />
          <span>{label}</span>
        </label>
      {/each}
    </div>

    {#if data.form.downscalingEnabled}
      <div class="grid compact">
        <label>
          <span>Downscale mode</span>
          <select class="nodrag" value={data.form.downscaleMode} onchange={(event) => data.onFieldChange('downscaleMode', event.currentTarget.value)}>
            {#each data.options.downscaleModes as option}
              <option value={option}>{option}</option>
            {/each}
          </select>
        </label>
        <label>
          <span>Percent</span>
          <input class="nodrag" type="number" min="1" max="100" value={data.form.downscalePercent} oninput={(event) => data.onFieldChange('downscalePercent', Number(event.currentTarget.value))} />
        </label>
        <label>
          <span>Width</span>
          <input class="nodrag" type="number" min="1" value={data.form.downscaleWidth} oninput={(event) => data.onFieldChange('downscaleWidth', Number(event.currentTarget.value))} />
        </label>
        <label>
          <span>Height</span>
          <input class="nodrag" type="number" min="1" value={data.form.downscaleHeight} oninput={(event) => data.onFieldChange('downscaleHeight', Number(event.currentTarget.value))} />
        </label>
      </div>
    {/if}
  </article>
</div>

<style>
  .node-shell {
    position: relative;
  }

  .flow-node {
    width: 390px;
    border-radius: 26px;
    padding: 1rem;
    color: #eff6ff;
    background:
      radial-gradient(circle at top right, rgba(255, 255, 255, 0.18), transparent 40%),
      linear-gradient(180deg, rgba(3, 37, 65, 0.96), rgba(8, 47, 73, 0.94));
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 16px 36px rgba(3, 37, 65, 0.24);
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
    font-size: 1.2rem;
  }

  .subtitle {
    margin-top: 0.36rem;
    color: rgba(226, 232, 240, 0.82);
    line-height: 1.45;
    font-size: 0.84rem;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.8rem;
    margin-top: 1rem;
  }

  .compact {
    margin-top: 0.8rem;
  }

  label {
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

  input:focus,
  select:focus {
    outline: none;
    border-color: rgba(125, 211, 252, 0.52);
  }

  .toggles {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.55rem 0.9rem;
    margin-top: 0.95rem;
  }

  .toggle {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    color: rgba(226, 232, 240, 0.9);
  }

  .toggle span {
    text-transform: none;
    letter-spacing: 0;
    font-size: 0.82rem;
    font-weight: 500;
  }
</style>
