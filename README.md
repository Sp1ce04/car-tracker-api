# Car Tracker API

REST API та веб-інтерфейс для обліку автомобілів, заправок, технічного обслуговування та аналітики витрат із конвертацією валют за курсом НБУ.

**Виконав:** Стадник Максим Володимирович, група КІСК-11  
**Репозиторій:** `https://github.com/Sp1ce04/car-tracker-api`

---

## 1. Адреси розгорнутого проєкту

| Компонент | Адреса |
|-----------|--------|
| Веб-інтерфейс | `https://maxym-stadnik.politechlinux.webuniverseua.com/car/` |
| API (Base URL) | `https://api.maxym-stadnik.politechlinux.webuniverseua.com/car` |
| Документація (Swagger UI) | `https://api.maxym-stadnik.politechlinux.webuniverseua.com/car/docs` |

---

## 2. Архітектура та стек

```text
Браузер ── HTTPS :443 ──► Nginx
                            ├── maxym-stadnik.../car/     ──► /var/www/html/car/ (HTML/CSS/JS)
                            └── api.maxym-stadnik.../car/ ──► 127.0.0.1:8000 (FastAPI / Uvicorn)
                                                                  ├── SQLite (car_tracker.db)
                                                                  └── API НБУ (bank.gov.ua)
```

- **Backend:** Python 3, FastAPI, Uvicorn, Pydantic, HTTPX.
- **База даних:** SQLite (`car_tracker.db`) — 4 таблиці (`cars`, `fuel_entries`, `maintenance_records`, `request_logs`) із зовнішніми ключами та каскадним видаленням.
- **Зовнішній сервіс:** API НБУ (`bank.gov.ua`) для отримання курсів `USD` і `EUR`. Реалізовано кешування в пам'яті (TTL — 1 година) та fallback на кеш у разі недоступності зовнішнього API.
- **Frontend:** HTML5, CSS3, Vanilla JS (ES Modules), без сторонніх фреймворків.
- **Інфраструктура:** Ubuntu 22.04 VPS, служба `systemd` (`car-tracker.service`), Nginx Reverse Proxy, SSL-сертифікат Let's Encrypt.

---

## 3. Структура проєкту

```text
car-tracker-api/
├── main.py             # Точка входу FastAPI, маршрути, CORS, middleware логування
├── database.py         # Підключення до SQLite та ініціалізація таблиць
├── schemas.py          # Pydantic-схеми валідації вхідних даних
├── nbu.py              # Клієнт API НБУ з кешуванням та обробкою збоїв
├── security.py         # Автентифікація (X-API-Key) та Rate Limiting
├── requirements.txt    # Залежності Python
└── frontend/
    ├── index.html      # Розмітка веб-інтерфейсу
    ├── css/
    │   └── styles.css  # Стилі та адаптивна сітка
    └── js/
        ├── config.js   # Конфігурація URL API
        ├── api.js      # HTTP-клієнт (fetch, X-API-Key, обробка помилок)
        ├── ui.js       # Рендер інтерфейсу та екранування HTML
        └── app.js      # Логіка стану та обробники подій
```

---

## 4. Безпека та обмеження

- **Автентифікація:** усі основні ендпоінти вимагають заголовок `X-API-Key`. Без ключа або з невалідним ключем API повертає `401 Unauthorized`. Ключі передаються через змінну середовища `API_KEYS`.
- **Публічні ендпоінти (без ключа):** `/health`, `/version`, `/docs`, `/openapi.json`.
- **Rate Limiting:** обмеження **30 запитів за 60 секунд** на один API-ключ (ковзне вікно). При перевищенні повертається `429 Too Many Requests`.
- **Логування:** кожен запит (власник ключа, HTTP-метод, шлях, код відповіді, UTC-час) зберігається в таблиці `request_logs`.
- **CORS:** налаштовано `CORSMiddleware` для роботи браузерного клієнта з іншого субдомену.

---

## 5. Список Endpoints

### Службові
| Метод | Шлях | Авторизація | Опис |
|-------|------|-------------|------|
| `GET` | `/health` | Ні | Перевірка стану сервісу (`{"status": "ok"}`) |
| `GET` | `/version` | Ні | Версія застосунку та короткий хеш поточного Git-коміту |
| `GET` | `/logs` | Так | Останні записи журналу запитів (параметр `limit`, за замовчуванням 20) |

### Автомобілі (`Cars`)
| Метод | Шлях | Авторизація | Опис |
|-------|------|-------------|------|
| `POST` | `/cars` | Так | Додати новий автомобіль |
| `GET` | `/cars` | Так | Отримати список усіх автомобілів |
| `GET` | `/cars/{car_id}` | Так | Отримати дані конкретного автомобіля |
| `PUT` | `/cars/{car_id}` | Так | Оновити дані автомобіля |
| `DELETE` | `/cars/{car_id}` | Так | Видалити автомобіль (каскадно видаляє його заправки й ТО) |

### Заправки (`Fuel`)
| Метод | Шлях | Авторизація | Опис |
|-------|------|-------------|------|
| `POST` | `/cars/{car_id}/fuel` | Так | Додати заправку (автоматично рахує `total_cost` і оновлює пробіг авто) |
| `GET` | `/cars/{car_id}/fuel` | Так | Список заправок автомобіля |
| `PUT` | `/fuel/{fuel_id}` | Так | Оновити запис заправки |
| `DELETE` | `/fuel/{fuel_id}` | Так | Видалити запис заправки |

### ТО та ремонти (`Maintenance`)
| Метод | Шлях | Авторизація | Опис |
|-------|------|-------------|------|
| `POST` | `/cars/{car_id}/maintenance` | Так | Додати запис ТО/ремонту (із можливістю задати `next_due_mileage`) |
| `GET` | `/cars/{car_id}/maintenance` | Так | Історія ТО з розрахунком залишку км та статусу (`ok`, `soon`, `overdue`) |
| `DELETE` | `/maintenance/{record_id}` | Так | Видалити запис ТО |

### Аналітика (`Analytics`)
| Метод | Шлях | Авторизація | Опис |
|-------|------|-------------|------|
| `GET` | `/rates` | Так | Актуальні курси `USD` та `EUR` з НБУ (із зазначенням джерела: `nbu_live` / `cache` / `stale_cache`) |
| `GET` | `/cars/{car_id}/stats` | Так | Середня витрата пального (л/100 км) та сумарні витрати у `UAH`, `USD`, `EUR` |

---

## 6. Локальний запуск

```bash
git clone https://github.com/Sp1ce04/car-tracker-api.git
cd car-tracker-api

python3 -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .\.venv\Scripts\Activate.ps1   # Windows PowerShell

pip install -r requirements.txt
uvicorn main:app --reload
```

Після запуску API доступне за адресою `http://127.0.0.1:8000`, Swagger UI — `http://127.0.0.1:8000/docs`.

---

## 7. Приклади перевірки через `curl`

Перевірка версії (публічний ендпоінт):
```bash
curl https://api.maxym-stadnik.politechlinux.webuniverseua.com/car/version
```

Запит без API-ключа (повертає `401 Unauthorized`):
```bash
curl -i https://api.maxym-stadnik.politechlinux.webuniverseua.com/car/cars
```

Отримання списку авто з ключем:
```bash
curl -H "X-API-Key: <API_KEY>" https://api.maxym-stadnik.politechlinux.webuniverseua.com/car/cars
```

Додавання автомобіля:
```bash
curl -X POST https://api.maxym-stadnik.politechlinux.webuniverseua.com/car/cars \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <API_KEY>" \
  -d '{"make": "Volkswagen", "model": "Golf", "year": 2018, "mileage": 145000}'
```