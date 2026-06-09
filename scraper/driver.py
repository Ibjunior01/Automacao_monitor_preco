# scraper/driver.py
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import logging
import random

logger = logging.getLogger(__name__)

# Lista de user-agents reais para rotacionar
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
]


def build_chrome_options() -> Options:
    """
    Configura o Chrome para parecer um navegador humano real.
    Cada opção aqui tem um motivo técnico — não é cargo cult.
    """
    options = Options()

    # Headless: roda sem abrir janela (essencial em servidores)
    options.add_argument("--headless=new")  # "new" é a versão moderna, mais estável

    # Tamanho real de janela — sites detectam janelas 0x0
    options.add_argument("--window-size=1920,1080")

    # Remove a flag que identifica o Selenium para o site
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    # User-agent aleatório a cada sessão
    ua = random.choice(USER_AGENTS)
    options.add_argument(f"--user-agent={ua}")

    # Otimizações de performance e estabilidade
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-extensions")
    options.add_argument("--disable-infobars")

    # Bloqueia imagens — carrega mais rápido, preço é texto
    prefs = {"profile.managed_default_content_settings.images": 2}
    options.add_experimental_option("prefs", prefs)

    logger.debug(f"Chrome configurado com user-agent: {ua[:50]}...")
    return options


class DriverManager:
    """
    Gerencia o ciclo de vida do driver Selenium.
    Uso como context manager garante que o browser sempre fecha,
    mesmo se ocorrer uma exceção no meio da coleta.
    """

    def __init__(self):
        self._driver = None

    def __enter__(self):
        logger.info("Iniciando Chrome headless...")
        service = Service(ChromeDriverManager().install())
        options = build_chrome_options()
        self._driver = webdriver.Chrome(service=service, options=options)

        # Remove o navigator.webdriver=true que Selenium injeta
        # Sites modernos verificam isso via JavaScript
        self._driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        return self._driver

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._driver:
            self._driver.quit()
            logger.info("Chrome encerrado.")
        # Retorna False: não suprime exceções, apenas garante o quit()
        return False