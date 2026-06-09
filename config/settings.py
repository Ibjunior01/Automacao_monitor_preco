# config/settings.py
from pathlib import Path
from dotenv import load_dotenv
import os
import yaml

# Carrega o .env da raiz do projeto
load_dotenv(Path(__file__).parent.parent / ".env")

class Settings:
    """Centraliza todas as configurações da aplicação."""

    # Telegram
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")

    # Banco de dados
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "./database/prices.db")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "./logs/monitor.log")

    # Análise
    PRICE_DROP_THRESHOLD: float = float(os.getenv("PRICE_DROP_THRESHOLD", "5.0"))
    CHECK_INTERVAL: int = int(os.getenv("CHECK_INTERVAL", "60"))

    @staticmethod
    def load_sites_config() -> list[dict]:
        """Carrega a lista de sites do arquivo YAML."""
        config_path = Path(__file__).parent / "sites_config.yaml"
        with open(config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return data.get("sites", [])


# Instância singleton — importada pelos outros módulos
settings = Settings()