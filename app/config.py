from pathlib import Path

class DatabaseConfig:
    DB_PATH = Path(__file__).resolve().parent.parent / "monitor.db"

class RequestsConfig:
    DEFAULT_TIMEOUT = 5.0