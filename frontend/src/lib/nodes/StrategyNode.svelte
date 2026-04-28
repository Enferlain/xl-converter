<script>
  import { Handle, Position } from '@xyflow/svelte';

  let { data } = $props();
</script>

<div class="node-shell">
  <Handle type="target" position={Position.Left} />
  <Handle type="source" position={Position.Right} />

  <article class="flow-node strategy-node">
    <div class="eyebrow">Branch</div>
    <h3>{data.title}</h3>
    <p class="subtitle">{data.subtitle}</p>

    <dl>
      {#each data.rows as row}
        <div>
          <dt>{row.label}</dt>
          <dd>{row.value}</dd>
        </div>
      {/each}
    </dl>

    <p class="footer">{data.footer}</p>
  </article>
</div>

<style>
  .node-shell {
    position: relative;
  }

  .flow-node {
    width: 290px;
    border-radius: 24px;
    padding: 1rem;
    color: #ecfeff;
    background:
      radial-gradient(circle at top right, rgba(255, 255, 255, 0.18), transparent 42%),
      linear-gradient(180deg, rgba(8, 145, 178, 0.94), rgba(14, 116, 144, 0.95));
    border: 1px solid rgba(255, 255, 255, 0.1);
    box-shadow: 0 16px 36px rgba(8, 145, 178, 0.18);
  }

  .eyebrow,
  dt {
    text-transform: uppercase;
    letter-spacing: 0.12em;
    font-size: 0.66rem;
    font-weight: 700;
  }

  h3,
  p,
  dd {
    margin: 0;
  }

  h3 {
    margin-top: 0.5rem;
    font-size: 1.18rem;
  }

  .subtitle,
  .footer {
    margin-top: 0.36rem;
    color: rgba(236, 254, 255, 0.84);
    line-height: 1.45;
    font-size: 0.84rem;
  }

  dl {
    display: grid;
    gap: 0.7rem;
    margin-top: 0.95rem;
  }

  dl div {
    display: grid;
    gap: 0.18rem;
  }

  dd {
    font-size: 0.88rem;
    line-height: 1.35;
  }

  .footer {
    margin-top: 0.95rem;
    padding-top: 0.85rem;
    border-top: 1px solid rgba(255, 255, 255, 0.12);
  }
</style>
