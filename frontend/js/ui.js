export function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

let toastTimer = null;
export function showToast(message, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.classList.toggle("toast--error", isError);
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 3500);
}

export function renderRates(data) {
  const el = document.getElementById("rates-bar");
  const { USD, EUR } = data.rates;
  el.textContent = `НБУ (${data.source}): USD ${USD.toFixed(2)} ₴ · EUR ${EUR.toFixed(2)} ₴`;
}

export function renderCars(cars, selectedCarId) {
  const container = document.getElementById("cars-list");
  if (!cars.length) {
    container.innerHTML = `<p class="car-item__meta">Список порожній. Додайте перше авто.</p>`;
    return;
  }

  container.innerHTML = cars
    .map(
      (car) => `
      <div class="car-item ${car.id === selectedCarId ? "car-item--active" : ""}" data-select-car="${car.id}">
        <div>
          <strong>${escapeHtml(car.make)} ${escapeHtml(car.model)}</strong>
          <div class="car-item__meta">${car.year} р. · ${car.mileage.toLocaleString("uk-UA")} км</div>
        </div>
        <button class="btn btn--danger" data-delete-car="${car.id}" title="Видалити авто">✕</button>
      </div>
    `
    )
    .join("");
}

export function renderStats(stats) {
  document.getElementById("selected-car-title").textContent = stats.car;
  const consumption =
    stats.avg_consumption_l_per_100km !== null
      ? `${stats.avg_consumption_l_per_100km} л/100 км`
      : "Потрібно ≥2 заправки";

  const usd = stats.total_converted.usd !== null ? `$${stats.total_converted.usd}` : "—";
  const eur = stats.total_converted.eur !== null ? `€${stats.total_converted.eur}` : "—";

  document.getElementById("stats-grid").innerHTML = `
    <div class="stat-box">
      <div class="stat-box__label">Середня витрата</div>
      <div class="stat-box__value">${consumption}</div>
    </div>
    <div class="stat-box">
      <div class="stat-box__label">Пальне (всього)</div>
      <div class="stat-box__value">${stats.costs_uah.fuel} ₴ (${stats.total_liters} л)</div>
    </div>
    <div class="stat-box">
      <div class="stat-box__label">ТО та ремонти</div>
      <div class="stat-box__value">${stats.costs_uah.maintenance} ₴</div>
    </div>
    <div class="stat-box">
      <div class="stat-box__label">Усього витрат (UAH)</div>
      <div class="stat-box__value">${stats.costs_uah.total} ₴</div>
    </div>
    <div class="stat-box">
      <div class="stat-box__label">У валюті (НБУ)</div>
      <div class="stat-box__value">${usd} / ${eur}</div>
    </div>
  `;
}

export function renderFuelList(entries) {
  const container = document.getElementById("fuel-list");
  if (!entries.length) {
    container.innerHTML = `<p class="record-meta">Заправок ще немає.</p>`;
    return;
  }

  container.innerHTML = entries
    .map(
      (f) => `
      <div class="record-item">
        <div>
          <strong>${f.liters} л × ${f.price_per_liter} ₴ = ${f.total_cost} ₴</strong>
          <div class="record-meta">${escapeHtml(f.date)} · Пробіг: ${f.mileage.toLocaleString("uk-UA")} км</div>
        </div>
        <button class="btn btn--danger" data-delete-fuel="${f.id}">Видалити</button>
      </div>
    `
    )
    .join("");
}

const STATUS_LABELS = {
  ok: { text: "Норма", cls: "badge--ok" },
  soon: { text: "Скоро ТО", cls: "badge--soon" },
  overdue: { text: "Прострочено", cls: "badge--overdue" },
  no_reminder: { text: "Без нагадування", cls: "" },
};

export function renderMaintenanceList(records) {
  const container = document.getElementById("maint-list");
  if (!records.length) {
    container.innerHTML = `<p class="record-meta">Записів ТО ще немає.</p>`;
    return;
  }

  container.innerHTML = records
    .map((m) => {
      const st = STATUS_LABELS[m.status] || STATUS_LABELS.no_reminder;
      const dueText =
        m.next_due_mileage !== null
          ? ` · Наступне на ${m.next_due_mileage.toLocaleString("uk-UA")} км (${m.km_until_due} км)`
          : "";
      return `
        <div class="record-item">
          <div>
            <strong>${escapeHtml(m.description)}</strong> — ${m.cost} ₴
            <span class="badge ${st.cls}">${st.text}</span>
            <div class="record-meta">${escapeHtml(m.date)} · Пробіг: ${m.mileage.toLocaleString("uk-UA")} км${dueText}</div>
          </div>
          <button class="btn btn--danger" data-delete-maint="${m.id}">Видалити</button>
        </div>
      `;
    })
    .join("");
}

export function renderLogs(logs) {
  const container = document.getElementById("logs-list");
  if (!logs.length) {
    container.innerHTML = `<p class="record-meta">Логів немає.</p>`;
    return;
  }
  container.innerHTML = logs
    .map(
      (l) => `
      <div class="log-row">
        [${escapeHtml(l.timestamp)}] <strong>${escapeHtml(l.method)}</strong> ${escapeHtml(l.path)} → ${l.status_code} (${escapeHtml(l.api_key_owner)})
      </div>
    `
    )
    .join("");
}