import { API_BASE_URL, STORAGE_KEY } from "./config.js";

export function getApiKey() {
  return localStorage.getItem(STORAGE_KEY) || "";
}

export function setApiKey(key) {
  localStorage.setItem(STORAGE_KEY, key.trim());
}

async function request(path, options = {}, requiresAuth = true) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  if (requiresAuth) {
    const key = getApiKey();
    if (key) headers["X-API-Key"] = key;
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      const errData = await res.json();
      if (errData.detail) message = `${res.status}: ${errData.detail}`;
    } catch {
      // ігноруємо, якщо відповідь не JSON
    }
    throw new Error(message);
  }

  return res.json();
}

export const api = {
  getVersion: () => request("/version", {}, false),
  getRates: () => request("/rates"),
  getCars: () => request("/cars"),
  createCar: (data) => request("/cars", { method: "POST", body: JSON.stringify(data) }),
  deleteCar: (id) => request(`/cars/${id}`, { method: "DELETE" }),
  getFuel: (carId) => request(`/cars/${carId}/fuel`),
  addFuel: (carId, data) => request(`/cars/${carId}/fuel`, { method: "POST", body: JSON.stringify(data) }),
  deleteFuel: (id) => request(`/fuel/${id}`, { method: "DELETE" }),
  getMaintenance: (carId) => request(`/cars/${carId}/maintenance`),
  addMaintenance: (carId, data) => request(`/cars/${carId}/maintenance`, { method: "POST", body: JSON.stringify(data) }),
  deleteMaintenance: (id) => request(`/maintenance/${id}`, { method: "DELETE" }),
  getStats: (carId) => request(`/cars/${carId}/stats`),
  getLogs: (limit = 15) => request(`/logs?limit=${limit}`),
};