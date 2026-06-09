# analyzer/comparator.py
from dataclasses import dataclass
from datetime import datetime
from database.database import db
import logging

logger = logging.getLogger(__name__)


@dataclass
class PriceChange:
    """
    Resultado da comparação entre preço atual e histórico.
    Encapsula tudo que os módulos downstream precisam saber.
    """
    site_name: str
    url: str
    current_price: float
    previous_price: float | None   # None = primeira coleta do site
    change_pct: float              # positivo = alta, negativo = queda
    change_abs: float              # diferença em reais
    is_first_record: bool          # True se não havia preço anterior
    collected_at: datetime

    @property
    def dropped(self) -> bool:
        """Preço caiu em qualquer valor."""
        return self.change_pct < 0

    @property
    def increased(self) -> bool:
        """Preço subiu."""
        return self.change_pct > 0

    @property
    def unchanged(self) -> bool:
        """Preço igual ao anterior."""
        return self.change_pct == 0

    def summary(self) -> str:
        """Resumo legível para logs."""
        if self.is_first_record:
            return f"{self.site_name}: primeiro registro — R${self.current_price:.2f}"
        arrow = "↓" if self.dropped else ("↑" if self.increased else "→")
        return (
            f"{self.site_name}: R${self.previous_price:.2f} {arrow} "
            f"R${self.current_price:.2f} ({self.change_pct:+.1f}%)"
        )


def compare_price(site_name: str, url: str, current_price: float) -> PriceChange:
    """
    Compara o preço atual com o último registrado no banco.
    Sempre retorna um PriceChange — nunca lança exceção para o caller.
    """
    last_record = db.get_last_price(site_name)

    if last_record is None:
        # Primeira coleta: sem histórico para comparar
        logger.info(f"{site_name}: primeiro registro de preço")
        return PriceChange(
            site_name=site_name,
            url=url,
            current_price=current_price,
            previous_price=None,
            change_pct=0.0,
            change_abs=0.0,
            is_first_record=True,
            collected_at=datetime.now()
        )

    previous_price = last_record.price
    change_abs = current_price - previous_price

    # Evita divisão por zero (preço anterior era 0, improvável mas defensivo)
    if previous_price == 0:
        change_pct = 0.0
    else:
        change_pct = (change_abs / previous_price) * 100

    result = PriceChange(
        site_name=site_name,
        url=url,
        current_price=current_price,
        previous_price=previous_price,
        change_pct=round(change_pct, 2),
        change_abs=round(change_abs, 2),
        is_first_record=False,
        collected_at=datetime.now()
    )

    logger.info(result.summary())
    return result