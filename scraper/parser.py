# scraper/parser.py
from bs4 import BeautifulSoup
import re
import logging

logger = logging.getLogger(__name__)


def extract_price(html: str, css_selector: str, site_name: str) -> float | None:
    """
    Recebe o HTML bruto e o seletor CSS do site_config,
    retorna o preço como float limpo ou None se falhar.
    """
    if not html:
        logger.error(f"[{site_name}] HTML vazio recebido pelo parser")
        return None

    # lxml é mais rápido que html.parser para HTMLs grandes
    soup = BeautifulSoup(html, "lxml")

    element = soup.select_one(css_selector)

    if not element:
        logger.warning(
            f"[{site_name}] Seletor '{css_selector}' não encontrou elemento. "
            f"O site pode ter mudado seu HTML."
        )
        return None

    raw_text = element.get_text(strip=True)
    logger.debug(f"[{site_name}] Texto bruto extraído: '{raw_text}'")

    price = _clean_price(raw_text, site_name)
    return price


def _clean_price(raw_text: str, site_name: str) -> float | None:
    """
    Converte texto de preço para float.

    Exemplos de entrada → saída:
        "R$ 1.299,90"   →  1299.90
        "R$1.299,90"    →  1299.90
        "1,299.90"      →  1299.90
        "1299.9"        →  1299.90
        "R$ 49"         →  49.00
        "a partir de R$ 199,00"  →  199.00
    """
    if not raw_text:
        return None

    # Remove símbolo de moeda e espaços
    text = re.sub(r"[R$\s]", "", raw_text)

    # Detecta formato brasileiro: "1.299,90"
    # Ponto como separador de milhar, vírgula como decimal
    if re.search(r"\d{1,3}\.\d{3},\d{2}", text):
        text = text.replace(".", "").replace(",", ".")

    # Detecta formato americano: "1,299.90"
    elif re.search(r"\d{1,3},\d{3}\.\d{2}", text):
        text = text.replace(",", "")

    # Apenas vírgula como decimal: "299,90"
    elif "," in text and "." not in text:
        text = text.replace(",", ".")

    # Extrai o primeiro número encontrado (ignora texto ao redor)
    match = re.search(r"\d+\.?\d*", text)
    if not match:
        logger.warning(f"[{site_name}] Não foi possível extrair número de: '{raw_text}'")
        return None

    try:
        price = float(match.group())
        logger.info(f"[{site_name}] Preço extraído: R${price:.2f} (bruto: '{raw_text}')")
        return price
    except ValueError:
        logger.error(f"[{site_name}] Conversão falhou para: '{match.group()}'")
        return None
    
# Adicione esta função no scraper/parser.py

def extract_lowest_price(html: str, css_selector: str, site_name: str) -> float | None:
    """
    Para agregadores (Buscapé, Zoom): extrai todos os preços
    visíveis na página e retorna o menor.
    """
    if not html:
        return None

    soup = BeautifulSoup(html, "lxml")
    elements = soup.select(css_selector)

    if not elements:
        logger.warning(f"[{site_name}] Seletor '{css_selector}' não encontrou elementos")
        return None

    logger.debug(f"[{site_name}] {len(elements)} preços encontrados na página")

    precos = []
    for el in elements:
        raw = el.get_text(strip=True)
        preco = _clean_price(raw, site_name)
        if preco and preco > 0:
            precos.append(preco)

    if not precos:
        logger.warning(f"[{site_name}] Nenhum preço válido extraído")
        return None

    menor = min(precos)
    logger.info(f"[{site_name}] {len(precos)} preços encontrados — menor: R${menor:.2f}")
    return menor