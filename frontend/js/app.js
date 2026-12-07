import { api, getApiKey, setApiKey } from "./api.js";
import {
  renderCars,
  renderFuelList,
  renderLogs,
  renderMaintenanceList,
  renderRates,
  renderStats,
  showToast,
} from "./ui.js";

const state = {
  cars: [],
  selectedCarId: null,
};

function setDefaultDates() {
  const today = new Date().toISOString().slice(0, 10);
  document.querySelector('#fuel-form input[name="entry_date"]').value = today;
  document.querySelector('#maint-form input[name="record_date"]').value = today;
}

async function loadInitialData() {
  try {
    const ver = await api.getVersion();
    document.getElementById("app-version").textContent = `v${ver.version} (${ver.git_commit})`;
  } catch {
    document.getElementById("app-version").textContent = "offline";
  }

  if (!getApiKey()) {
    showToast("Введіть X-API-Key зверху для роботи з API", true);
    return;
  }

  try {
    const [rates, cars] = await Promise.all([api.getRates(), api.getCars()]);
    renderRates(rates);
    state.cars = cars;

    if (state.selectedCarId && !cars.some((c) => c.id === state.selectedCarId)) {
      state.selectedCarId = null;
    }
    if (!state.selectedCarId && cars.length) {
      state.selectedCarId = cars[0].id;
    }

    renderCars(state.cars, state.selectedCarId);
    await loadSelectedCarDetails();
  } catch (err) {
    showToast(err.message, true);
  }
}

async function loadSelectedCarDetails() {
  const emptyEl = document.getElementById("empty-state");
  const detailsEl = document.getElementById("car-details");

  if (!state.selectedCarId) {
    emptyEl.classList.remove("hidden");
    detailsEl.classList.add("hidden");
    return;
  }

  emptyEl.classList.add("hidden");
  detailsEl.classList.remove("hidden");

  try {
    const [stats, fuel, maint] = await Promise.all([
      api.getStats(state.selectedCarId),
      api.getFuel(state.selectedCarId),
      api.getMaintenance(state.selectedCarId),
    ]);
    renderStats(stats);
    renderFuelList(fuel);
    renderMaintenanceList(maint);
  } catch (err) {
    showToast(err.message, true);
  }
}

// Авторизація через X-API-Key
document.getElementById("auth-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const key = document.getElementById("api-key-input").value;
  setApiKey(key);
  showToast("API-ключ збережено");
  await loadInitialData();
});

// Додавання авто
document.getElementById("car-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    const created = await api.createCar({
      make: fd.get("make"),
      model: fd.get("model"),
      year: Number(fd.get("year")),
      mileage: Number(fd.get("mileage")),
    });
    e.target.reset();
    state.selectedCarId = created.id;
    showToast("Авто додано");
    await loadInitialData();
  } catch (err) {
    showToast(err.message, true);
  }
});

// Вибір або видалення авто (делегування подій)
document.getElementById("cars-list").addEventListener("click", async (e) => {
  const delBtn = e.target.closest("[data-delete-car]");
  if (delBtn) {
    e.stopPropagation();
    const id = Number(delBtn.dataset.deleteCar);
    try {
      await api.deleteCar(id);
      showToast("Авто видалено");
      await loadInitialData();
    } catch (err) {
      showToast(err.message, true);
    }
    return;
  }

  const card = e.target.closest("[data-select-car]");
  if (card) {
    state.selectedCarId = Number(card.dataset.selectCar);
    renderCars(state.cars, state.selectedCarId);
    await loadSelectedCarDetails();
  }
});

// Додавання заправки
document.getElementById("fuel-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.selectedCarId) return;
  const fd = new FormData(e.target);
  try {
    await api.addFuel(state.selectedCarId, {
      liters: Number(fd.get("liters")),
      price_per_liter: Number(fd.get("price_per_liter")),
      mileage: Number(fd.get("mileage")),
      entry_date: fd.get("entry_date"),
    });
    e.target.reset();
    setDefaultDates();
    showToast("Заправку додано");
    await loadInitialData();
  } catch (err) {
    showToast(err.message, true);
  }
});

// Видалення заправки
document.getElementById("fuel-list").addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-delete-fuel]");
  if (!btn) return;
  try {
    await api.deleteFuel(Number(btn.dataset.deleteFuel));
    showToast("Заправку видалено");
    await loadSelectedCarDetails();
  } catch (err) {
    showToast(err.message, true);
  }
});

// Додавання запису ТО
document.getElementById("maint-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!state.selectedCarId) return;
  const fd = new FormData(e.target);
  const nextDue = fd.get("next_due_mileage");
  try {
    await api.addMaintenance(state.selectedCarId, {
      description: fd.get("description"),
      cost: Number(fd.get("cost")),
      mileage: Number(fd.get("mileage")),
      next_due_mileage: nextDue ? Number(nextDue) : null,
      record_date: fd.get("record_date"),
    });
    e.target.reset();
    setDefaultDates();
    showToast("Запис ТО додано");
    await loadInitialData();
  } catch (err) {
    showToast(err.message, true);
  }
});

// Видалення запису ТО
document.getElementById("maint-list").addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-delete-maint]");
  if (!btn) return;
  try {
    await api.deleteMaintenance(Number(btn.dataset.deleteMaint));
    showToast("Запис ТО видалено");
    await loadSelectedCarDetails();
  } catch (err) {
    showToast(err.message, true);
  }
});

document.getElementById("refresh-btn").addEventListener("click", loadInitialData);

document.getElementById("load-logs-btn").addEventListener("click", async () => {
  try {
    const logs = await api.getLogs(15);
    renderLogs(logs);
  } catch (err) {
    showToast(err.message, true);
  }
});

// Ініціалізація при завантаженні сторінки
document.getElementById("api-key-input").value = getApiKey();
setDefaultDates();
loadInitialData();