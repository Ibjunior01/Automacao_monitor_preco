# scraper/logger.py  (na verdade fica em config/logger.py)
import logging
import logging.handlers
from pathlib import Path
from config.settings import settings


def setup_logging():
    """
    Configura logging para console E arquivo simultaneamente.
    Cada módulo importa logging.getLogger(__name__) e herda essa config.
    """
    log_path = Path(settings.LOG_FILE)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Formato: timestamp | nível | módulo | mensagem
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL)

    # Handler 1: Console (colorido implicitamente pelo terminal)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # Handler 2: Arquivo com rotação — máx 5MB, guarda 7 backups
    file_handler = logging.handlers.RotatingFileHandler(
        filename=log_path,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=7,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)