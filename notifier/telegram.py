# notifier/telegram.py
import requests
from analyzer.detector import PriceEvent
from database.database import db
from config.settings import settings
from datetime import datetime, timezone, timedelta
import logging

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


def send_alert(event: PriceEvent) -> bool:
    """
    Envia alerta via Telegram se o evento justificar.
    Retorna True se enviado com sucesso, False caso contrário.
    """
    if not event.should_alert:
        return False

    # Anti-spam: não reenvia o mesmo alerta nas últimas 4 horas
    if _alert_already_sent_recently(event.change.site_name, hours=4):
        logger.info(
            f"Alerta suprimido (anti-spam): {event.change.site_name} "
            f"já notificado nas últimas 4h"
        )
        return False

    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        logger.error("Credenciais do Telegram não configuradas no .env")
        return False

    message = _format_message(event)

    try:
        url = TELEGRAM_API.format(token=settings.TELEGRAM_BOT_TOKEN)
        response = requests.post(
            url,
            json={
                "chat_id": settings.TELEGRAM_CHAT_ID,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": False
            },
            timeout=10
        )
        response.raise_for_status()

        # Registra o alerta no banco para controle anti-spam
        db.save_alert(
            site_name=event.change.site_name,
            old_price=event.change.previous_price,
            new_price=event.change.current_price,
            drop_pct=abs(event.change.change_pct)
        )

        logger.info(f"✅ Alerta Telegram enviado: {event.change.site_name}")
        return True

    except requests.exceptions.Timeout:
        logger.error("Telegram API: timeout após 10s")
    except requests.exceptions.HTTPError as e:
        logger.error(f"Telegram API erro HTTP: {e.response.status_code} — {e.response.text}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Telegram API erro de rede: {e}")

    return False


def _format_message(event: PriceEvent) -> str:
    """
    Formata a mensagem de alerta com HTML do Telegram.
    Cada tipo de evento tem um emoji e título diferentes.
    """
    change = event.change

    # Cabeçalho por tipo de evento
    headers = {
        "min":       "📉 MÍNIMO HISTÓRICO DETECTADO!",
        "promotion": "🔥 PROMOÇÃO DETECTADA!",
        "drop":      "⬇️ Queda de preço",
    }
    header = headers.get(event.event_type, "📊 Atualização de preço")

    drop_pct = abs(change.change_pct)
    economy = abs(change.change_abs)

    # Tags HTML que o Telegram suporta: <b>, <i>, <code>, <a>
    message = (
        f"<b>{header}</b>\n\n"
        f"🏪 <b>Site:</b> {change.site_name}\n"
        f"💰 <b>Preço anterior:</b> R${change.previous_price:.2f}\n"
        f"✅ <b>Preço atual:</b> <b>R${change.current_price:.2f}</b>\n"
        f"📉 <b>Queda:</b> -{drop_pct:.1f}% (economia de R${economy:.2f})\n"
    )

    if event.is_historical_min:
        message += f"\n⭐ <i>Este é o menor preço já registrado!</i>\n"

    message += (
        f"\n🔗 <a href='{change.url}'>Ver produto</a>\n"
        f"\n<i>Monitorado em {datetime.now().strftime('%d/%m/%Y %H:%M')}</i>"
    )

    return message


def _alert_already_sent_recently(site_name: str, hours: int = 4) -> bool:
    """
    Consulta o banco para ver se já enviamos alerta
    para este site nas últimas N horas.
    """
    from database.models import Alert
    from sqlalchemy import desc

    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

    with db.get_session() as session:
        recent = (
            session.query(Alert)
            .filter(
                Alert.site_name == site_name,
                Alert.sent_at >= cutoff
            )
            .first()
        )
        return recent is not None