from pydantic import BaseModel, Field
from typing import List
import os

class Settings(BaseModel):
    # WebSocket
    ws_url: str = Field(default="wss://stream.binance.com:9443/ws")
    streams: List[str] = Field(default_factory=lambda: ["btcusdt@trade"])
    ping_interval: int = 20
    ping_timeout: int = 10

    # MySQL
    mysql_host: str = Field(default=os.getenv("MYSQL_HOST", "127.0.0.1"))
    mysql_port: int = Field(default=int(os.getenv("MYSQL_PORT", "3306")))
    mysql_user: str = Field(default=os.getenv("MYSQL_USER", "appuser"))
    mysql_password: str = Field(default=os.getenv("MYSQL_PASSWORD", "strongpass"))
    mysql_db: str = Field(default=os.getenv("MYSQL_DB", "binance"))

    # Batching
    batch_size: int = 200
    batch_interval_sec: float = 1.0

    # Logging
    log_level: str = Field(default=os.getenv("LOG_LEVEL", "INFO"))
    log_file: str | None = Field(default=os.getenv("LOG_FILE"))  # optional

def load_settings() -> Settings:
    # optional .env
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    return Settings()
