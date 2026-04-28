<script>
  import { Handle, Position } from '@xyflow/svelte';

  let { data } = $props();
</script>

<div class="node-shell">
  <Handle type="source" position={Position.Right} />

  <article class="flow-node source-node">
    <div class="eyebrow">Step 1</div>
    <h3>Source paths</h3>
    <p class="subtitle">Point the backend at local files and folders it can already see.</p>

    <label class="stack">
      <span>Input manifest</span>
      <textarea
        class="nodrag"
        rows="8"
        value={data.inputText}
        placeholder="/images/hero.png&#10;/images/photo.jpg | /images"
        oninput={(event) => data.onFieldChange('inputText', event.currentTarget.value)}
      ></textarea>
    </label>

    <label class="stack">
      <span>Fallback anchor path</span>
      <input
        class="nodrag"
        value={data.anchorPath}
        placeholder="/images"
        oninput={(event) => data.onFieldChange('anchorPath', event.currentTarget.value)}
      />
    </label>

    <p class="footer">{data.itemSummary}</p>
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
      radial-gradient(circle at top right, rgba(255, 255, 255, 0.22), transparent 38%),
      linear-gradient(180deg, rgba(120, 53, 15, 0.96), rgba(67, 20, 7, 0.94));
    border: 1px solid rgba(255, 255, 255, 0.12);
    box-shadow: 0 16px 36px rgba(120, 53, 15, 0.24);
  }

  .eyebrow,
  span {
    text-transform: uppercase;
    letter-spacing: 0.12em;
    font-size: 0.68rem;
    font-weight: 700;
  }

  h3,
  p {
    margin: 0;
  }

  h3 {
    margin-top: 0.5rem;
    font-size: 1.22rem;
  }

  .subtitle,
  .footer {
    margin-top: 0.38rem;
    color: rgba(255, 247, 237, 0.82);
    line-height: 1.45;
    font-size: 0.84rem;
  }

  .stack {
    display: grid;
    gap: 0.4rem;
    margin-top: 0.9rem;
  }

  textarea,
  input {
    width: 100%;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 16px;
    background: rgba(17, 24, 39, 0.22);
    color: white;
    padding: 0.8rem 0.9rem;
    font: inherit;
  }

  textarea {
    resize: vertical;
    min-height: 10rem;
  }

  textarea:focus,
  input:focus {
    outline: none;
    border-color: rgba(255, 255, 255, 0.42);
  }

  .footer {
    margin-top: 0.9rem;
    padding-top: 0.8rem;
    border-top: 1px solid rgba(255, 255, 255, 0.12);
  }
</style>
