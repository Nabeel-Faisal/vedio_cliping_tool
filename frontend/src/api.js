import axios from "axios";

const BASE = "http://localhost:8000";

export async function uploadFile(file, onProgress) {
  const form = new FormData();
  form.append("file", file);
  const res = await axios.post(`${BASE}/upload`, form, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (e) => {
      if (onProgress) onProgress(Math.round((e.loaded * 100) / e.total));
    },
  });
  return res.data;
}

export async function uploadUrl(url) {
  const form = new FormData();
  form.append("url", url);
  const res = await axios.post(`${BASE}/upload-url`, form);
  return res.data;
}

export async function startProcess(jobId, contentType, maxHighlights, sensitivity) {
  const form = new FormData();
  form.append("job_id", jobId);
  form.append("content_type", contentType);
  form.append("max_highlights", String(maxHighlights));
  form.append("sensitivity", sensitivity);
  const res = await axios.post(`${BASE}/process`, form);
  return res.data;
}

export async function getStatus(jobId) {
  const res = await axios.get(`${BASE}/status/${jobId}`);
  return res.data;
}

export async function getClips(jobId) {
  const res = await axios.get(`${BASE}/clips/${jobId}`);
  return res.data;
}

export function downloadUrl(jobId, fileType) {
  return `${BASE}/download/${jobId}/${fileType}`;
}

export function clipPreviewUrl(jobId, clipIndex) {
  return `${BASE}/clip-preview/${jobId}/${clipIndex}`;
}
