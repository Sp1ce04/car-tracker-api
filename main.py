import subprocess
from fastapi import FastAPI

APP_VERSION = "0.1.0"


def get_git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except Exception:
        return "unknown"


app = FastAPI(
    title="Car Tracker API",
    description="API для обліку авто, заправок, ТО та витрат у різних валютах (НБУ)",
    version=APP_VERSION,
)


@app.get("/health", tags=["Service"])
def health_check():
    return {"status": "ok"}


@app.get("/version", tags=["Service"])
def get_version():
    return {
        "version": APP_VERSION,
        "git_commit": get_git_commit(),
    }