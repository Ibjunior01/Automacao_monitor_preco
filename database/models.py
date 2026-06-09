# database/models.py
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime, timezone


class Base(DeclarativeBase):
    pass


class PriceRecord(Base):
    """Cada linha representa uma coleta de preço em um momento específico."""
    __tablename__ = "price_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    site_name = Column(String(200), nullable=False, index=True)
    url = Column(String(500), nullable=False)
    price = Column(Float, nullable=False)
    currency = Column(String(10), default="BRL")
    collected_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_promotion = Column(Boolean, default=False)
    price_drop_pct = Column(Float, default=0.0)  # % de queda vs coleta anterior

    def __repr__(self):
        return f"<PriceRecord {self.site_name}: R${self.price:.2f} em {self.collected_at}>"


class Alert(Base):
    """Registro de alertas enviados — evita spam de notificações."""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    site_name = Column(String(200), nullable=False)
    old_price = Column(Float, nullable=False)
    new_price = Column(Float, nullable=False)
    drop_pct = Column(Float, nullable=False)
    sent_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    channel = Column(String(50), default="telegram")