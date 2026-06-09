# database/database.py
from sqlalchemy import create_engine, desc
from sqlalchemy.orm import sessionmaker, Session
from .models import Base, PriceRecord, Alert
from config.settings import settings
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Gerencia conexão e operações com o banco SQLite."""

    def __init__(self):
        db_path = Path(settings.DATABASE_PATH)
        db_path.parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
            echo=False
        )
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
        logger.info(f"Banco inicializado em {db_path}")

    def get_session(self) -> Session:
        return self.SessionLocal()

    def save_price(self, site_name: str, url: str, price: float,
                   currency: str = "BRL", is_promotion: bool = False,
                   price_drop_pct: float = 0.0) -> PriceRecord:
        """Salva uma nova coleta de preço."""
        with self.get_session() as session:
            record = PriceRecord(
                site_name=site_name,
                url=url,
                price=price,
                currency=currency,
                is_promotion=is_promotion,
                price_drop_pct=price_drop_pct
            )
            session.add(record)
            session.commit()
            session.refresh(record)
            logger.debug(f"Preço salvo: {site_name} -> R${price:.2f}")
            return record

    def get_last_price(self, site_name: str) -> PriceRecord | None:
        """Retorna a coleta mais recente de um site."""
        with self.get_session() as session:
            return (
                session.query(PriceRecord)
                .filter(PriceRecord.site_name == site_name)
                .order_by(desc(PriceRecord.collected_at))
                .first()
            )

    def get_price_history(self, site_name: str, limit: int = 100) -> list[PriceRecord]:
        """Retorna o histórico de preços de um site."""
        with self.get_session() as session:
            return (
                session.query(PriceRecord)
                .filter(PriceRecord.site_name == site_name)
                .order_by(desc(PriceRecord.collected_at))
                .limit(limit)
                .all()
            )

    def save_alert(self, site_name: str, old_price: float,
                   new_price: float, drop_pct: float) -> Alert:
        """Registra um alerta enviado."""
        with self.get_session() as session:
            alert = Alert(
                site_name=site_name,
                old_price=old_price,
                new_price=new_price,
                drop_pct=drop_pct
            )
            session.add(alert)
            session.commit()
            return alert


# Singleton
db = DatabaseManager()