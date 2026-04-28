const DEFAULT_EXIFTOOL_ARGS = {
  'ExifTool - Wipe': '-all= -tagsFromFile @ -icc_profile:all -ColorSpace:all -Orientation $dst -overwrite_original',
  'ExifTool - Preserve': '-tagsFromFile $src $dst -overwrite_original',
  'ExifTool - Unsafe Wipe': '-all= -overwrite_original',
  'ExifTool - Custom': '',
};

export const formatOptions = [
  'JPEG XL',
  'AVIF',
  'WebP',
  'JPEG',
  'PNG',
  'Smallest Lossless',
  'Lossless JPEG Transcoding',
  'JPEG Reconstruction',
];

export const metadataOptions = [
  'Encoder - Preserve',
  'Encoder - Wipe',
  'ExifTool - Preserve',
  'ExifTool - Wipe',
  'ExifTool - Unsafe Wipe',
  'ExifTool - Custom',
];

export const conflictOptions = ['Rename', 'Replace', 'Skip'];
export const deleteModeOptions = ['To Trash', 'Permanently'];
export const downscaleModeOptions = ['Percent', 'Resolution', 'File Size', 'Shortest Side', 'Longest Side', 'Megapixels'];
export const processingOrderOptions = ['Original', 'Ascending', 'Descending', 'Random'];

function getSuggestedThreadCount() {
  if (typeof navigator === 'undefined' || !navigator.hardwareConcurrency) {
    return 4;
  }
  return Math.max(1, Math.min(16, Math.floor(navigator.hardwareConcurrency / 2) || 1));
}

export function createInitialForm() {
  return {
    inputText: '',
    anchorPath: '',
    format: 'JPEG XL',
    quality: 90,
    effort: 7,
    usedThreadCount: getSuggestedThreadCount(),
    lossless: false,
    maxCompression: false,
    intelligentEffort: true,
    jxlModular: false,
    jxlVerify: false,
    jxlNormalizeEnable: false,
    jxlNormalizeWhen: 'On Fail',
    aomAv1ChromaSubsampling: 'Default',
    jpegliChromaSubsampling: 'Default',
    jpgChromaSubsampling: 'Default',
    ifFileExists: 'Rename',
    customOutputDir: false,
    customOutputDirPath: '',
    keepDirStruct: false,
    deleteOriginal: false,
    deleteOriginalMode: 'To Trash',
    smallestPng: true,
    smallestWebp: true,
    smallestJxl: true,
    jxlPngFallback: false,
    downscalingEnabled: false,
    downscaleMode: 'Percent',
    downscalePercent: 80,
    downscaleWidth: 2048,
    downscaleHeight: 2048,
    downscaleFileSize: 300,
    shortestSide: 1920,
    longestSide: 2560,
    megapixels: 2,
    resample: 'Default',
    keepMetadata: 'Encoder - Preserve',
    keepTimestamps: true,
    processingOrder: 'Original',
  };
}

function parseInputItems(inputText, anchorPath) {
  return String(inputText)
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [path, localAnchor] = line.split('|').map((part) => part?.trim());
      if (!path) {
        return null;
      }
      return {
        path,
        anchor_path: localAnchor || anchorPath || null,
      };
    })
    .filter(Boolean);
}

export function buildConversionPayload(form) {
  const items = parseInputItems(form.inputText, form.anchorPath.trim());
  if (!items.length) {
    throw new Error('Add at least one image path before starting a conversion.');
  }

  return {
    items,
    output_settings: {
      format: form.format,
      quality: Number(form.quality),
      lossless: Boolean(form.lossless),
      max_compression: Boolean(form.maxCompression),
      effort: Number(form.effort),
      intelligent_effort: Boolean(form.intelligentEffort),
      jxl_modular: Boolean(form.jxlModular),
      jxl_verify: Boolean(form.jxlVerify),
      jxl_normalize_enable: Boolean(form.jxlNormalizeEnable),
      jxl_normalize_when: form.jxlNormalizeWhen,
      aom_av1_chroma_subsampling: form.aomAv1ChromaSubsampling,
      jpegli_chroma_subsampling: form.jpegliChromaSubsampling,
      jpg_chroma_subsampling: form.jpgChromaSubsampling,
      if_file_exists: form.ifFileExists,
      custom_output_dir: Boolean(form.customOutputDir),
      custom_output_dir_path: form.customOutputDirPath.trim(),
      keep_dir_struct: Boolean(form.keepDirStruct),
      delete_original: Boolean(form.deleteOriginal),
      delete_original_mode: form.deleteOriginalMode,
      smallest_format_pool: {
        png: Boolean(form.smallestPng),
        webp: Boolean(form.smallestWebp),
        jxl: Boolean(form.smallestJxl),
      },
      jxl_png_fallback: Boolean(form.jxlPngFallback),
    },
    modify_settings: {
      downscaling: {
        enabled: Boolean(form.downscalingEnabled),
        mode: form.downscaleMode,
        percent: Number(form.downscalePercent),
        width: Number(form.downscaleWidth),
        height: Number(form.downscaleHeight),
        file_size: Number(form.downscaleFileSize),
        shortest_side: Number(form.shortestSide),
        longest_side: Number(form.longestSide),
        megapixels: Number(form.megapixels),
        resample: form.resample,
      },
      misc: {
        keep_metadata: form.keepMetadata,
        keep_timestamps: Boolean(form.keepTimestamps),
      },
    },
    app_settings: {
      custom_resampling: false,
      sorting_disabled: false,
      disable_downscaling_startup: false,
      disable_delete_startup: false,
      enable_jxl_effort_10: false,
      disable_progressive_jpegli: false,
      enable_custom_args: false,
      cjxl_args: '',
      avifenc_args: '',
      cjpegli_args: '',
      im_args: '',
      enable_quality_precision_snapping: false,
      jpg_encoder: 'JPEGLI',
      jxl_auto_lossless_jpeg: true,
      ram_optimizer: 'Disabled',
      ram_optimizer_rules: '("all", 14, "1")',
      jxl_lossy_modular: Boolean(form.jxlModular),
      jxl_int_effort: Boolean(form.intelligentEffort),
      play_sound_on_finish: false,
      play_sound_on_finish_vol: 0.6,
      keep_if_larger: false,
      copy_if_larger: false,
      exiftool_args: DEFAULT_EXIFTOOL_ARGS,
      avif_encoder: 'AOM AV1',
      avif_bit_depth: 'Auto',
      avif_aom_iq_tune: false,
      processing_order: form.processingOrder,
      jxl_png_text_to_xlc: true,
      jxl_png_text_to_xmp: true,
    },
    used_thread_count: Math.max(1, Number(form.usedThreadCount) || 1),
  };
}
