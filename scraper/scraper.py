# scraper/scraper.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
import time
import random
import logging

logger = logging.getLogger(__name__)

# Configurações de retry
MAX_RETRIES = 3
BASE_DELAY = 2  # segundos — dobra a cada tentativa (exponential backoff)


# scraper/scraper.py — atualize a assinatura de fetch_page

def fetch_page(driver, url: str, css_selector: str,
               scroll: bool = False) -> str | None:
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"[Tentativa {attempt}/{MAX_RETRIES}] Acessando: {url}")
            driver.get(url)
            _human_delay()

            WebDriverWait(driver, timeout=15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, css_selector))
            )

            # Se for página de busca/agregador, scrola para carregar tudo
            if scroll:
                _scroll_to_load_all(driver)
            else:
                _simulate_scroll(driver)

            html = driver.page_source
            logger.info(f"HTML coletado: {len(html)} caracteres")
            return html

        except TimeoutException:
            logger.warning(f"Timeout: '{css_selector}' não encontrado em {url}")
            _wait_backoff(attempt)
        except WebDriverException as e:
            logger.error(f"Erro do WebDriver: {e}")
            _wait_backoff(attempt)
        except Exception as e:
            logger.error(f"Erro inesperado: {e}")
            _wait_backoff(attempt)

    logger.error(f"Falha após {MAX_RETRIES} tentativas: {url}")
    return None


def _human_delay():
    """Delay aleatório entre 1.5s e 4s — imita tempo de leitura humana."""
    delay = random.uniform(1.5, 4.0)
    logger.debug(f"Aguardando {delay:.1f}s (delay humano)")
    time.sleep(delay)


def _simulate_scroll(driver):
    """Scroll suave até o meio da página — ativa lazy loading de alguns sites."""
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 2);")
    time.sleep(random.uniform(0.5, 1.2))

# scraper/scraper.py — adicione esta função

def _scroll_to_load_all(driver, max_scrolls: int = 5):
    """
    Scrola a página progressivamente para forçar o lazy loading
    de todos os cards de produto em páginas de busca.
    """
    last_height = driver.execute_script("return document.body.scrollHeight")

    for i in range(max_scrolls):
        # Scrola até o final
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(random.uniform(1.2, 2.0))

        new_height = driver.execute_script("return document.body.scrollHeight")
        logger.debug(f"Scroll {i+1}/{max_scrolls} — altura: {new_height}px")

        # Para se a página não cresceu mais
        if new_height == last_height:
            logger.debug("Página totalmente carregada")
            break
        last_height = new_height


def _wait_backoff(attempt: int):
    """Exponential backoff: 2s, 4s, 8s entre tentativas."""
    delay = BASE_DELAY ** attempt
    logger.info(f"Aguardando {delay}s antes da próxima tentativa...")
    time.sleep(delay)