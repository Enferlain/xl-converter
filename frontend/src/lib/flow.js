function createNode({ id, type, x, y, width, height, data }) {
  return {
    id,
    type,
    draggable: true,
    position: { x, y },
    initialWidth: width,
    initialHeight: height,
    data,
  };
}

function itemSummary(payload) {
  const count = payload?.items?.length || 0;
  if (!count) {
    return 'Use one absolute path per line. Optional `| anchor path` keeps folder mirroring stable.';
  }
  return `${count} input path${count === 1 ? '' : 's'} prepared for the backend request.`;
}

function formatStrategy(form) {
  if (form.format === 'JPEG XL') {
    if (form.lossless) {
      return {
        title: 'JPEG XL archival branch',
        subtitle: 'This route favors preservation and container-aware metadata handling.',
        rows: [
          { label: 'Mode', value: 'Lossless JPEG XL' },
          { label: 'Metadata', value: form.keepMetadata },
          { label: 'Validator', value: form.jxlVerify ? 'Verification enabled' : 'Verification disabled' },
        ],
        footer: form.intelligentEffort
          ? 'Intelligent effort is on, but lossless flows usually settle into deterministic encoder choices.'
          : 'This is the safest branch for long-term retention and high-fidelity reprocessing.',
      };
    }

    return {
      title: 'JPEG XL delivery branch',
      subtitle: 'A modern still-image path with optional modular and PNG-container behaviors.',
      rows: [
        { label: 'Quality', value: `${form.quality}` },
        { label: 'Effort', value: `${form.effort}` },
        { label: 'Flavor', value: form.jxlModular ? 'Lossy modular' : 'VarDCT / standard' },
      ],
      footer: 'Good default when you want size wins without walking away from metadata-aware workflows.',
    };
  }

  if (form.format === 'AVIF') {
    return {
      title: 'AVIF web branch',
      subtitle: 'Heavier encode cost, strong compression, and especially useful for delivery pipelines.',
      rows: [
        { label: 'Quality', value: `${form.quality}` },
        { label: 'Effort', value: `${form.effort}` },
        { label: 'Resize', value: form.downscalingEnabled ? form.downscaleMode : 'No downscale' },
      ],
      footer: 'This branch benefits most when you pair it with a deliberate output directory and predictable conflict policy.',
    };
  }

  if (form.format === 'JPEG') {
    return {
      title: 'JPEG compatibility branch',
      subtitle: 'Broadest downstream compatibility and useful as a safe fallback lane.',
      rows: [
        { label: 'Quality', value: `${form.quality}` },
        { label: 'Conflict', value: form.ifFileExists },
        { label: 'Metadata', value: form.keepMetadata },
      ],
      footer: 'Use this path when your next consumer is less modern than your archive.',
    };
  }

  return {
    title: `${form.format} branch`,
    subtitle: 'A simplified route that still respects the same backend job model.',
    rows: [
      { label: 'Quality', value: `${form.quality}` },
      { label: 'Threads', value: `${form.usedThreadCount}` },
      { label: 'Metadata', value: form.keepMetadata },
    ],
    footer: 'The run node will still emit the same backend payload shape no matter which branch is active.',
  };
}

export function buildFlowGraph({
  payload,
  form,
  currentJob,
  jobs,
  selectedJobId,
  updateStatus,
  options,
  presets,
  onFieldChange,
  onApplyPreset,
  onSubmit,
  onCancel,
  onReset,
  onSelectJob,
  busy,
}) {
  const progress = currentJob?.progress_total
    ? currentJob.progress_current / currentJob.progress_total
    : currentJob?.status === 'completed'
      ? 1
      : 0;
  const strategy = formatStrategy(form);

  const nodes = [
    createNode({
      id: 'presets',
      type: 'presetsNode',
      x: 80,
      y: 100,
      width: 250,
      height: 260,
      data: {
        presets,
        onApplyPreset,
      },
    }),
    createNode({
      id: 'source',
      type: 'sourceNode',
      x: 80,
      y: 410,
      width: 320,
      height: 420,
      data: {
        inputText: form.inputText,
        anchorPath: form.anchorPath,
        itemSummary: itemSummary(payload),
        onFieldChange,
      },
    }),
    createNode({
      id: 'encode',
      type: 'encodeNode',
      x: 470,
      y: 150,
      width: 390,
      height: form.downscalingEnabled ? 560 : 420,
      data: {
        form,
        onFieldChange,
        options,
      },
    }),
    createNode({
      id: 'strategy',
      type: 'strategyNode',
      x: 930,
      y: 120,
      width: 290,
      height: 260,
      data: strategy,
    }),
    createNode({
      id: 'output',
      type: 'outputNode',
      x: 930,
      y: 430,
      width: 320,
      height: form.customOutputDir ? 370 : 320,
      data: {
        form,
        onFieldChange,
        options,
      },
    }),
    createNode({
      id: 'job',
      type: 'jobNode',
      x: 1340,
      y: 280,
      width: 340,
      height: currentJob?.error ? 320 : 280,
      data: {
        job: currentJob,
        progress,
        busy,
        disableCancel: !currentJob || ['completed', 'failed', 'canceled', 'rejected'].includes(currentJob.status),
        onSubmit,
        onCancel,
        onReset,
      },
    }),
    createNode({
      id: 'results',
      type: 'resultsNode',
      x: 1760,
      y: 180,
      width: 300,
      height: 380,
      data: {
        job: currentJob,
        jobs: jobs.slice(0, 6),
        selectedJobId,
        updateStatus,
        onSelectJob,
      },
    }),
  ];

  const running = ['queued', 'running'].includes(currentJob?.status);
  const edges = [
    { id: 'presets-encode', source: 'presets', target: 'encode', type: 'smoothstep', label: 'profile seed', animated: false },
    { id: 'source-encode', source: 'source', target: 'encode', type: 'smoothstep', label: 'manifest', animated: running },
    { id: 'encode-strategy', source: 'encode', target: 'strategy', type: 'smoothstep', label: 'format branch', animated: running },
    { id: 'encode-output', source: 'encode', target: 'output', type: 'smoothstep', label: 'routing intent', animated: running },
    { id: 'strategy-job', source: 'strategy', target: 'job', type: 'smoothstep', label: 'encoder choices', animated: running },
    { id: 'output-job', source: 'output', target: 'job', type: 'smoothstep', label: 'write policy', animated: running },
    { id: 'job-results', source: 'job', target: 'results', type: 'smoothstep', label: 'stream', animated: running },
  ];

  return { nodes, edges };
}
