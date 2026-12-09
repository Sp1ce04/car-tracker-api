import subprocess
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from security import get_key_owner, verify_api_key

from database import get_connection, init_db
from schemas import CarCreate, FuelCreate, MaintenanceCreate

from nbu import get_nbu_rates

APP_VERSION = "1.0.0"


def get_git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except Exception:
        return "unknown"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Car Tracker API",
    description="API для обліку авто, заправок, ТО та витрат у різних валютах (НБУ)",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    response = await call_next(request)
    owner = get_key_owner(request.headers.get("X-API-Key"))
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO request_logs (api_key_owner, method, path, status_code, timestamp) VALUES (?, ?, ?, ?, ?)",
                (owner, request.method, request.url.path, response.status_code, ts),
            )
    except Exception:
        pass
    return response


# --- Службові ендп ---

@app.get("/health", tags=["Service"])
def health_check():
    return {"status": "ok"}


@app.get("/version", tags=["Service"])
def get_version():
    return {"version": APP_VERSION, "git_commit": get_git_commit()}


# --- Автомобілі 5 ендп ---

@app.post("/cars", status_code=201, tags=["Cars"], dependencies=[Depends(verify_api_key)])
def create_car(car: CarCreate):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO cars (make, model, year, mileage) VALUES (?, ?, ?, ?)",
            (car.make, car.model, car.year, car.mileage),
        )
        row = conn.execute("SELECT * FROM cars WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


@app.get("/cars", tags=["Cars"], dependencies=[Depends(verify_api_key)])
def list_cars():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM cars ORDER BY id").fetchall()
        return [dict(r) for r in rows]


@app.get("/cars/{car_id}", tags=["Cars"], dependencies=[Depends(verify_api_key)])
def get_car(car_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Car not found")
        return dict(row)


@app.put("/cars/{car_id}", tags=["Cars"], dependencies=[Depends(verify_api_key)])
def update_car(car_id: int, car: CarCreate):
    with get_connection() as conn:
        cur = conn.execute(
            "UPDATE cars SET make = ?, model = ?, year = ?, mileage = ? WHERE id = ?",
            (car.make, car.model, car.year, car.mileage, car_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Car not found")
        row = conn.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
        return dict(row)


@app.delete("/cars/{car_id}", tags=["Cars"], dependencies=[Depends(verify_api_key)])
def delete_car(car_id: int):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM cars WHERE id = ?", (car_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Car not found")
        return {"deleted": True, "car_id": car_id}


# --- Заправки 4 ендп ---

@app.post("/cars/{car_id}/fuel", status_code=201, tags=["Fuel"], dependencies=[Depends(verify_api_key)])
def add_fuel(car_id: int, fuel: FuelCreate):
    total_cost = round(fuel.liters * fuel.price_per_liter, 2)
    with get_connection() as conn:
        car = conn.execute("SELECT id, mileage FROM cars WHERE id = ?", (car_id,)).fetchone()
        if not car:
            raise HTTPException(status_code=404, detail="Car not found")

        cur = conn.execute(
            """
            INSERT INTO fuel_entries (car_id, liters, price_per_liter, total_cost, mileage, date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (car_id, fuel.liters, fuel.price_per_liter, total_cost, fuel.mileage, fuel.entry_date),
        )
        # Автоматично оновлюємо пробіг авто, якщо в заправці він більший
        if fuel.mileage > car["mileage"]:
            conn.execute("UPDATE cars SET mileage = ? WHERE id = ?", (fuel.mileage, car_id))

        row = conn.execute("SELECT * FROM fuel_entries WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


@app.get("/cars/{car_id}/fuel", tags=["Fuel"], dependencies=[Depends(verify_api_key)])
def list_fuel(car_id: int):
    with get_connection() as conn:
        if not conn.execute("SELECT 1 FROM cars WHERE id = ?", (car_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Car not found")
        rows = conn.execute(
            "SELECT * FROM fuel_entries WHERE car_id = ? ORDER BY mileage DESC, id DESC",
            (car_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@app.put("/fuel/{fuel_id}", tags=["Fuel"], dependencies=[Depends(verify_api_key)])
def update_fuel(fuel_id: int, fuel: FuelCreate):
    total_cost = round(fuel.liters * fuel.price_per_liter, 2)
    with get_connection() as conn:
        cur = conn.execute(
            """
            UPDATE fuel_entries
            SET liters = ?, price_per_liter = ?, total_cost = ?, mileage = ?, date = ?
            WHERE id = ?
            """,
            (fuel.liters, fuel.price_per_liter, total_cost, fuel.mileage, fuel.entry_date, fuel_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Fuel entry not found")
        row = conn.execute("SELECT * FROM fuel_entries WHERE id = ?", (fuel_id,)).fetchone()
        return dict(row)


@app.delete("/fuel/{fuel_id}", tags=["Fuel"], dependencies=[Depends(verify_api_key)])
def delete_fuel(fuel_id: int):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM fuel_entries WHERE id = ?", (fuel_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Fuel entry not found")
        return {"deleted": True, "fuel_id": fuel_id}


# --- ТО та ремонти 3 ендп ---

@app.post("/cars/{car_id}/maintenance", status_code=201, tags=["Maintenance"], dependencies=[Depends(verify_api_key)])
def add_maintenance(car_id: int, rec: MaintenanceCreate):
    with get_connection() as conn:
        car = conn.execute("SELECT id, mileage FROM cars WHERE id = ?", (car_id,)).fetchone()
        if not car:
            raise HTTPException(status_code=404, detail="Car not found")

        cur = conn.execute(
            """
            INSERT INTO maintenance_records (car_id, description, cost, mileage, next_due_mileage, date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (car_id, rec.description, rec.cost, rec.mileage, rec.next_due_mileage, rec.record_date),
        )
        if rec.mileage > car["mileage"]:
            conn.execute("UPDATE cars SET mileage = ? WHERE id = ?", (rec.mileage, car_id))

        row = conn.execute("SELECT * FROM maintenance_records WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


@app.get("/cars/{car_id}/maintenance", tags=["Maintenance"], dependencies=[Depends(verify_api_key)])
def list_maintenance(car_id: int):
    with get_connection() as conn:
        car = conn.execute("SELECT mileage FROM cars WHERE id = ?", (car_id,)).fetchone()
        if not car:
            raise HTTPException(status_code=404, detail="Car not found")

        rows = conn.execute(
            "SELECT * FROM maintenance_records WHERE car_id = ? ORDER BY mileage DESC, id DESC",
            (car_id,),
        ).fetchall()
        result = []
        for r in rows:
            item = dict(r)
            if item["next_due_mileage"] is not None:
                remaining = item["next_due_mileage"] - car["mileage"]
                item["km_until_due"] = remaining
                item["status"] = "overdue" if remaining <= 0 else ("soon" if remaining <= 1000 else "ok")
            else:
                item["km_until_due"] = None
                item["status"] = "no_reminder"
            result.append(item)
        return result


@app.delete("/maintenance/{record_id}", tags=["Maintenance"], dependencies=[Depends(verify_api_key)])
def delete_maintenance(record_id: int):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM maintenance_records WHERE id = ?", (record_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Maintenance record not found")
        return {"deleted": True, "record_id": record_id}

# --- Аналітика та курси НБУ 2 ендп ---

@app.get("/rates", tags=["Analytics"], dependencies=[Depends(verify_api_key)])
def nbu_rates():
    try:
        return get_nbu_rates()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"NBU API unavailable: {e}")


@app.get("/cars/{car_id}/stats", tags=["Analytics"], dependencies=[Depends(verify_api_key)])
def car_stats(car_id: int):
    with get_connection() as conn:
        car = conn.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
        if not car:
            raise HTTPException(status_code=404, detail="Car not found")

        fuel_rows = conn.execute(
            "SELECT liters, total_cost, mileage FROM fuel_entries WHERE car_id = ? ORDER BY mileage ASC, id ASC",
            (car_id,),
        ).fetchall()
        maint_row = conn.execute(
            "SELECT COALESCE(SUM(cost), 0) AS total_maint, COUNT(*) AS maint_count FROM maintenance_records WHERE car_id = ?",
            (car_id,),
        ).fetchone()

    total_liters = round(sum(r["liters"] for r in fuel_rows), 2)
    total_fuel_uah = round(sum(r["total_cost"] for r in fuel_rows), 2)
    total_maint_uah = round(maint_row["total_maint"], 2)
    total_uah = round(total_fuel_uah + total_maint_uah, 2)

    # Середня витрата л/100 км рахується, якщо є щонайменше 2 заправки з різним пробігом
    avg_consumption = None
    distance_km = 0
    if len(fuel_rows) >= 2:
        distance_km = fuel_rows[-1]["mileage"] - fuel_rows[0]["mileage"]
        if distance_km > 0:
            # Беремо пальне, витрачене після першої заправки
            liters_between = sum(r["liters"] for r in fuel_rows[1:])
            avg_consumption = round((liters_between / distance_km) * 100, 2)

    # Конвертація в дол/євр через НБУ, НБУ впаде статистика в грн працюватиме
    rates_info = None
    total_usd = None
    total_eur = None
    try:
        rates_info = get_nbu_rates()
        usd_rate = rates_info["rates"]["USD"]
        eur_rate = rates_info["rates"]["EUR"]
        total_usd = round(total_uah / usd_rate, 2)
        total_eur = round(total_uah / eur_rate, 2)
    except Exception:
        rates_info = {"source": "unavailable", "rates": None}

    return {
        "car": f"{car['make']} {car['model']} ({car['year']})",
        "fuel_entries_count": len(fuel_rows),
        "maintenance_count": maint_row["maint_count"],
        "total_liters": total_liters,
        "distance_tracked_km": distance_km,
        "avg_consumption_l_per_100km": avg_consumption,
        "costs_uah": {
            "fuel": total_fuel_uah,
            "maintenance": total_maint_uah,
            "total": total_uah,
        },
        "total_converted": {
            "usd": total_usd,
            "eur": total_eur,
            "rates_source": rates_info["source"],
        },
    }

# --- Перегляд логів ендп ---

@app.get("/logs", tags=["Service"], dependencies=[Depends(verify_api_key)])
def get_logs(limit: int = 20):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM request_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]