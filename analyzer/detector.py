# analyzer/detector.py
from dataclasses import dataclass
from .comparator import PriceChange
from database.database import db
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


@dataclass
class PriceEvent:
    """
    Classificação do evento de preço.
    É o que o notifier consome para decidir se alerta e como formatar.
    """
    change: PriceChange
    is_promotion: bool        # Queda >= threshold configurado
    is_historical_min: bool   # Menor preço já visto
    should_alert: bool        # Deve enviar alerta agora?
    event_type: str           # "drop" | "promotion" | "min" | "increase" | "stable"


def classify_event(change: PriceChange) -> PriceEvent:
    """
    Recebe o resultado do comparador e decide o que aconteceu.
    """
    # Primeira coleta: apenas registra, sem alertar
    if change.is_first_record:
        return PriceEvent(
            change=change,
            is_promotion=False,
            is_historical_min=False,
            should_alert=False,
            event_type="first_record"
        )

    threshold = settings.PRICE_DROP_THRESHOLD  # padrão: 5.0%

    # Classifica o tipo de evento
    if change.dropped:
        drop_pct = abs(change.change_pct)
        is_promotion = drop_pct >= threshold
        is_min = _is_historical_minimum(change.site_name, change.current_price)
        should_alert = is_promotion or is_min

        if is_min:
            event_type = "min"
        elif is_promotion:
            event_type = "promotion"
        else:
            event_type = "drop"

        if should_alert:
            logger.info(
                f"🚨 ALERTA [{event_type.upper()}] {change.site_name}: "
                f"-{drop_pct:.1f}% (R${change.change_abs:.2f})"
            )

    elif change.increased:
        is_promotion = False
        is_min = False
        should_alert = False
        event_type = "increase"

    else:
        is_promotion = False
        is_min = False
        should_alert = False
        event_type = "stable"

    return PriceEvent(
        change=change,
        is_promotion=is_promotion,
        is_historical_min=is_min,
        should_alert=should_alert,
        event_type=event_type
    )


def _is_historical_minimum(site_name: str, current_price: float) -> bool:
    """
    Verifica se o preço atual é o menor já registrado para este site.
    Consulta todo o histórico do banco — não apenas o último.
    """
    history = db.get_price_history(site_name, limit=1000)

    if not history:
        return False

    min_price_ever = min(record.price for record in history)

    is_min = current_price < min_price_ever
    if is_min:
        logger.info(
            f"📉 Mínimo histórico! {site_name}: "
            f"R${current_price:.2f} (anterior mínimo: R${min_price_ever:.2f})"
        )
    return is_min