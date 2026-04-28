<script>
  import { onDestroy, onMount } from 'svelte';
  import { Background, Controls, MiniMap, SvelteFlow } from '@xyflow/svelte';
  import '@xyflow/svelte/dist/style.css';

  import { cancelJob, createJob, getDefaultBaseUrl, getHealth, getUpdateStatus, listJobs, openJobStream } from './lib/api.js';
  import { buildConversionPayload, conflictOptions, createInitialForm, deleteModeOptions, downscaleModeOptions, formatOptions, metadataOptions, processingOrderOptions } from './lib/defaults.js';
  import { buildFlowGraph } from './lib/flow.js';
  import PresetsNode from './lib/nodes/PresetsNode.svelte';
  import SourceNode from './lib/nodes/SourceNode.svelte';
  import EncodeNode from './lib/nodes/EncodeNode.svelte';
  import OutputNode from './lib/nodes/OutputNode.svelte';
  import StrategyNode from './lib/nodes/StrategyNode.svelte';
  import JobNode from './lib/nodes/JobNode.svelte';
  import ResultsNode from './lib/nodes/ResultsNode.svelte';

  const nodeTypes = {
    presetsNode: PresetsNode,
    sourceNode: SourceNode,
    encodeNode: EncodeNode,
    outputNode: OutputNode,
    strategyNode: StrategyNode,
    jobNode: JobNode,
    resultsNode: ResultsNode,
  };

  const flowOptions = {
    formats: formatOptions,
    metadata: metadataOptions,
    conflicts: conflictOptions,
    deleteModes: deleteModeOptions,
    downscaleModes: downscaleModeOptions,
    orders: processingOrderOptions,
  };

  let baseUrl = getDefaultBaseUrl();
  let form = createInitialForm();
  let jobs = [];
  let selectedJobId = null;
  let currentJob = null;
  let updateStatus = null;
  let health = null;
  let busy = false;
  let notice = '';
  let errorMessage = '';
  let stopStreaming = null;
  let nodes = [];
  let edges = [];
  let canvasWidth = 0;
  let canvasHeight = 0;

  const flowPresets = [
    {
      id: 'archive-jxl',
      name: 'Archive JXL',
      summary: 'Balanced JPEG XL with metadata kept and no downscale.',
      patch: {
        format: 'JPEG XL',
        quality: 92,
        effort: 8,
        lossless: false,
        intelligentEffort: true,
        jxlModular: false,
        keepMetadata: 'ExifTool - Preserve',
        keepTimestamps: true,
        downscalingEnabled: false,
      },
    },
    {
      id: 'lossless-jxl',
      name: 'Lossless JXL',
      summary: 'Preserve image data, verify output, and favor safe archival settings.',
      patch: {
        format: 'JPEG XL',
        quality: 100,
        effort: 9,
        lossless: true,
        intelligentEffort: false,
        jxlModular: false,
        jxlVerify: true,
        keepMetadata: 'Encoder - Preserve',
        downscalingEnabled: false,
      },
    },
    {
      id: 'web-avif',
      name: 'Web AVIF',
      summary: 'Aggressive web profile with AVIF and a longest-side downscale.',
      patch: {
        format: 'AVIF',
        quality: 62,
        effort: 6,
        lossless: false,
        downscalingEnabled: true,
        downscaleMode: 'Longest Side',
        longestSide: 2560,
        keepMetadata: 'Encoder - Preserve',
      },
    },
    {
      id: 'jpeg-safe',
      name: 'JPEG Safe',
      summary: 'Conservative JPEG output with broad compatibility.',
      patch: {
        format: 'JPEG',
        quality: 90,
        effort: 7,
        lossless: false,
        keepMetadata: 'ExifTool - Preserve',
        downscalingEnabled: false,
      },
    },
  ];

  function sortJobs(items) {
    return [...items].sort((left, right) => new Date(right.created_at) - new Date(left.created_at));
  }

  function upsertJob(job) {
    const next = [...jobs];
    const index = next.findIndex((item) => item.job_id === job.job_id);
    if (index === -1) {
      next.unshift(job);
    } else {
      next[index] = { ...next[index], ...job };
    }
    jobs = sortJobs(next);
    if (!selectedJobId || selectedJobId === job.job_id) {
      selectedJobId = job.job_id;
      currentJob = job;
    }
  }

  function clearStream() {
    if (stopStreaming) {
      stopStreaming();
      stopStreaming = null;
    }
  }

  function updateFormField(field, value) {
    form = {
      ...form,
      [field]: value,
    };
  }

  function applyPreset(presetId) {
    const preset = flowPresets.find((entry) => entry.id === presetId);
    if (!preset) {
      return;
    }

    form = {
      ...form,
      ...preset.patch,
    };
    notice = `Preset applied: ${preset.name}.`;
    errorMessage = '';
  }

  async function refreshStatus() {
    errorMessage = '';
    try {
      const [healthResponse, updateResponse, jobsResponse] = await Promise.all([
        getHealth(baseUrl),
        getUpdateStatus(baseUrl),
        listJobs(baseUrl),
      ]);
      health = healthResponse;
      updateStatus = updateResponse;
      jobs = sortJobs(jobsResponse);
      if (!selectedJobId && jobs.length) {
        selectJob(jobs[0].job_id);
      } else if (selectedJobId) {
        currentJob = jobs.find((job) => job.job_id === selectedJobId) || currentJob;
      }
    } catch (error) {
      errorMessage = error.message;
    }
  }

  function selectJob(jobId) {
    selectedJobId = jobId;
    currentJob = jobs.find((job) => job.job_id === jobId) || currentJob;
    clearStream();
    stopStreaming = openJobStream(baseUrl, jobId, {
      onJob: (job) => {
        upsertJob(job);
      },
      onError: () => {
        // Keep the latest snapshot visible. Manual refresh can re-open the stream.
      },
    });
  }

  async function submitJob() {
    busy = true;
    notice = '';
    errorMessage = '';

    try {
      const payload = buildConversionPayload(form);
      const created = await createJob(baseUrl, payload);
      upsertJob(created);
      notice = 'Conversion queued from the flow canvas.';
      selectJob(created.job_id);
    } catch (error) {
      errorMessage = error.message;
    } finally {
      busy = false;
    }
  }

  async function requestCancel() {
    if (!currentJob?.job_id) {
      return;
    }

    busy = true;
    notice = '';
    errorMessage = '';

    try {
      const canceled = await cancelJob(baseUrl, currentJob.job_id);
      upsertJob(canceled);
      notice = 'Cancellation signal sent to the backend.';
    } catch (error) {
      errorMessage = error.message;
    } finally {
      busy = false;
    }
  }

  function resetForm() {
    form = createInitialForm();
    errorMessage = '';
    notice = 'Flow controls reset to the default conversion profile.';
  }

  $: {
    let payload = null;
    try {
      payload = buildConversionPayload(form);
    } catch {
      payload = null;
    }

    ({ nodes, edges } = buildFlowGraph({
      payload,
      form,
      currentJob,
      jobs,
      selectedJobId,
      updateStatus,
      options: flowOptions,
      presets: flowPresets,
      onFieldChange: updateFormField,
      onApplyPreset: applyPreset,
      onSubmit: submitJob,
      onCancel: requestCancel,
      onReset: resetForm,
      onSelectJob: selectJob,
      busy,
    }));
  }

  onMount(() => {
    refreshStatus();
  });

  onDestroy(() => {
    clearStream();
  });
</script>

<svelte:head>
  <title>XL Converter Flow UI</title>
  <meta
    name="description"
    content="A node-first Svelte + XYFlow control room for the XL Converter FastAPI backend."
  />
</svelte:head>

<div class="shell">
  <div class="flow-canvas" bind:clientWidth={canvasWidth} bind:clientHeight={canvasHeight}>
    <SvelteFlow
      bind:nodes
      bind:edges
      {nodeTypes}
      width={canvasWidth}
      height={canvasHeight}
      minZoom={0.2}
      maxZoom={1.8}
      fitView
      fitViewOptions={{ padding: 0.16 }}
    >
      <Background variant="dots" gap={20} size={1.1} />
      <Controls />
      <MiniMap pannable zoomable />
    </SvelteFlow>
  </div>

  <header class="brand-panel">
    <p class="kicker">XL Converter</p>
    <h1>Node-first Conversion Flow</h1>
    <p class="lede">
      Build the request inside the graph, queue the backend job from the graph, and inspect results without leaving the board.
    </p>
  </header>

  <section class="control-panel">
    <label class="base-url">
      <span>Backend URL</span>
      <input bind:value={baseUrl} placeholder="http://127.0.0.1:8000" />
    </label>

    <div class="toolbar">
      <button class="ghost" type="button" onclick={refreshStatus}>Refresh backend</button>
      <div class="server-pill">
        <span class:online={health?.status === 'ok'}></span>
        {health?.status === 'ok' ? 'Backend reachable' : 'Waiting for backend'}
      </div>
    </div>
  </section>

  {#if errorMessage}
    <div class="banner error">{errorMessage}</div>
  {:else if notice}
    <div class="banner">{notice}</div>
  {/if}
</div>
