function normalizeBaseUrl(baseUrl) {
  return String(baseUrl || '').trim().replace(/\/+$/, '');
}

async function requestJson(baseUrl, path, options = {}) {
  const response = await fetch(`${normalizeBaseUrl(baseUrl)}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (body?.detail) {
        detail = body.detail;
      }
    } catch {
      // ignore JSON parsing errors and keep the fallback detail
    }
    throw new Error(detail);
  }

  return response.json();
}

export function getDefaultBaseUrl() {
  return normalizeBaseUrl(import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000');
}

export function getHealth(baseUrl) {
  return requestJson(baseUrl, '/health');
}

export function listJobs(baseUrl) {
  return requestJson(baseUrl, '/api/jobs');
}

export function createJob(baseUrl, payload) {
  return requestJson(baseUrl, '/api/jobs', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function cancelJob(baseUrl, jobId) {
  return requestJson(baseUrl, `/api/jobs/${jobId}/cancel`, {
    method: 'POST',
  });
}

export function getUpdateStatus(baseUrl) {
  return requestJson(baseUrl, '/api/update');
}

export function openJobStream(baseUrl, jobId, handlers) {
  const source = new EventSource(`${normalizeBaseUrl(baseUrl)}/api/jobs/${jobId}/stream`);

  const onJob = (event) => {
    try {
      const payload = JSON.parse(event.data);
      handlers?.onJob?.(payload);
    } catch (error) {
      handlers?.onError?.(error);
    }
  };

  const onError = (error) => {
    handlers?.onError?.(error);
  };

  source.addEventListener('job', onJob);
  source.addEventListener('error', onError);

  return () => {
    source.removeEventListener('job', onJob);
    source.removeEventListener('error', onError);
    source.close();
  };
}
