# main.py
import time
import logging
from config.logger import setup_logging
from config.settings import settings
from scraper.driver import DriverManager
from scraper.scraper import fetch_page
from scraper.parser import extract_price
from analyzer.comparator import compare_price
from analyzer.detector import classify_event
from notifier.telegram import send_alert
from database.database import db

# Configura logging ANTES de qualquer outro import que use logger
setup_logging()
logger = logging.getLogger(__name__)


def run_monitor():
    """
    Ciclo completo de monitoramento para todos os sites ativos.
    Executa uma rodada e retorna — o agendamento é externo.
    """
    sites = settings.load_sites_config()
    active_sites = [s for s in sites if s.get("active", True)]

    logger.info(f"{'='*50}")
    logger.info(f"Iniciando rodada — {len(active_sites)} site(s) ativos")
    logger.info(f"{'='*50}")

    results = {"success": 0, "failure": 0, "alerts": 0}

    # Um único driver para todos os sites da rodada
    # Mais eficiente que abrir/fechar por site
    with DriverManager() as driver:
        for site in active_sites:
            site_name = site["name"]
            url = site["url"]
            selector = site["price_selector"]
            currency = site.get("currency", "BRL")

            logger.info(f"--- Processando: {site_name} ---")

            # 1. Coleta o HTML
            scroll = site.get("scroll", False)
            html = fetch_page(driver, url, selector, scroll=scroll)
            if html is None:
                logger.error(f"Falha na coleta: {site_name}")
                results["failure"] += 1
                continue

            # 2. Extrai o preço
            is_aggregator = site.get("aggregator", False)

            if is_aggregator:
                from scraper.parser import extract_lowest_price
                price = extract_lowest_price(html, selector, site_name)
            else:
                price = extract_price(html, selector, site_name)

            if price is None:
                logger.error(f"Falha na extração: {site_name}")
                results["failure"] += 1
                continue

            # 3. Compara com histórico
            change = compare_price(site_name, url, price)

            # 4. Classifica o evento
            event = classify_event(change)

            # 5. Salva no banco com metadados do evento
            db.save_price(
                site_name=site_name,
                url=url,
                price=price,
                currency=currency,
                is_promotion=event.is_promotion,
                price_drop_pct=abs(change.change_pct)
            )

            # 6. Envia alerta se necessário
            if event.should_alert:
                sent = send_alert(event)
                if sent:
                    results["alerts"] += 1

            results["success"] += 1

    # Relatório da rodada
    logger.info(f"{'='*50}")
    logger.info(
        f"Rodada concluída — "
        f"✅ {results['success']} sucesso(s) | "
        f"❌ {results['failure']} falha(s) | "
        f"🔔 {results['alerts']} alerta(s) enviado(s)"
    )
    logger.info(f"{'='*50}")
    return results


def run_scheduler():
    """
    Loop infinito com intervalo configurável via .env.
    Use isto para execução contínua em produção.
    Para agendar com cron, chame run_monitor() diretamente.
    """
    interval_minutes = settings.CHECK_INTERVAL
    logger.info(f"Scheduler iniciado — intervalo: {interval_minutes} min")

    while True:
        try:
            run_monitor()
        except Exception as e:
            # O scheduler nunca morre por erro em uma rodada
            logger.critical(f"Erro crítico na rodada: {e}", exc_info=True)

        logger.info(f"Próxima rodada em {interval_minutes} minuto(s)...")
        time.sleep(interval_minutes * 60)


if __name__ == "__main__":
    run_scheduler()