import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const api = axios.create({ baseURL: API_BASE_URL });

/** Tập trung tạo URL cho static assets (thumbnails, frames). */
export function getImageUrl(path: string): string {
  return `${API_BASE_URL}${path}`;
}

export default api;
