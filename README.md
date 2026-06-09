.ve# 📊 Monitor de Concorrência

Sistema automatizado de monitoramento de preços em múltiplos sites, com alertas via Telegram, dashboard interativo e geração de relatórios PDF.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)
![Selenium](https://img.shields.io/badge/Selenium-4.21-green?logo=selenium&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35-red?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-lightblue?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 🚀 Funcionalidades

- 🔍 **Scraping automático** com Selenium + BeautifulSoup em sites com JavaScript
- 🏪 **Suporte a lojas diretas** (Amazon, Mercado Livre, Drogasil, Pague Menos)
- 📦 **Suporte a agregadores** (Buscapé, Zoom) com detecção do menor preço
- 🗄️ **Histórico de preços** armazenado em SQLite com SQLAlchemy
- 📉 **Detecção automática** de quedas de preço e mínimos históricos
- 🔔 **Alertas via Telegram** com anti-spam configurável
- 📊 **Dashboard interativo** com Streamlit + Plotly
- 📄 **Relatórios PDF** automáticos com ReportLab
- 📝 **Logging estruturado** com rotação de arquivos
- 🔒 **Configuração segura** via `.env` — credenciais nunca vão para o Git

---

## 🗂️ Estrutura do projeto

```
monitor_concorrencia/
│
├── .env.example                  # Modelo de configuração
├── .gitignore
├── requirements.txt
├── main.py                       # Orquestrador principal
│
├── config/
│   ├── logger.py                 # Configuração de logging
│   ├── settings.py               # Carrega .env e centraliza configs
│   └── sites_config.yaml         # Sites e seletores CSS
│
├── scraper/
│   ├── driver.py                 # Gerenciador do Chrome headless
│   ├── scraper.py                # Coleta HTML com retry e backoff
│   └── parser.py                 # Extração e limpeza de preços
│
├── database/
│   ├── models.py                 # Schema SQLAlchemy
│   └── database.py               # CRUD e queries
│
├── analyzer/
│   ├── comparator.py             # Compara preço atual vs histórico
│   └── detector.py               # Classifica eventos de preço
│
├── notifier/
│   └── telegram.py               # Alertas via Telegram Bot API
│
├── reporter/
│   └── pdf_report.py             # Geração de PDFs com ReportLab
│
├── dashboard/
│   └── app.py                    # Dashboard Streamlit
│
├── logs/                         # Gerado automaticamente
└── reports/                      # PDFs gerados automaticamente
```

---

## ⚙️ Instalação

### Pré-requisitos

- Python 3.11+
- Google Chrome instalado
- Conta no Telegram (para alertas)

### 1. Clone o repositório

```bash
git clone https://github.com/Ibjunior01/Projetos_2026.git
cd Projetos_2026/Python/Automacao_MonitorPreco
```

### 2. Crie o ambiente virtual

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/Mac
source .venv/bin/activate
```

### 3. Instale as dependências

```bash
pip install --upgrade pip wheel
pip install -r requirements.txt

# por partes:
#Grupo 1 — core do projeto
pip install python-dotenv pyyaml sqlalchemy

# Grupo 2 — scraping
pip install selenium webdriver-manager beautifulsoup4 lxml requests

# Grupo 3 — dashboard e relatório
pip install streamlit plotly reportlab

# Grupo 4 — agendamento
pip install schedule
```

### 4. Configure o `.env`

```bash
cp .env.example .env
```

Edite o `.env` com suas credenciais:

```dotenv
TELEGRAM_BOT_TOKEN=seu_token_aqui
TELEGRAM_CHAT_ID=seu_chat_id_aqui
DATABASE_PATH=./database/prices.db
LOG_LEVEL=INFO
LOG_FILE=./logs/monitor.log
PRICE_DROP_THRESHOLD=5.0
CHECK_INTERVAL=60
```

> **Como obter o token:** fale com [@BotFather](https://t.me/BotFather) no Telegram → `/newbot`  
> **Como obter o chat ID:** fale com [@userinfobot](https://t.me/userinfobot) no Telegram

### 5. Configure os sites monitorados

Edite `config/sites_config.yaml` com os produtos que deseja monitorar:

```yaml
sites:
  - name: "Amazon BR - Produto X"
    url: "https://www.amazon.com.br/dp/SEU-ASIN"
    price_selector: ".a-price-whole"
    currency: "BRL"
    active: true
```

---

## ▶️ Como usar

### Rodar o monitor (coleta contínua)

```bash
python main.py
```

O sistema coleta preços automaticamente no intervalo definido em `CHECK_INTERVAL` (padrão: 60 minutos).

### Abrir o dashboard

```bash
streamlit run dashboard/app.py
```

Acesse `http://localhost:8501` no browser.

### Testar a conexão com o Telegram

```bash
python teste_telegram.py
```

---

## 📊 Dashboard

O dashboard oferece 4 páginas:

| Página | Conteúdo |
|---|---|
| 🏠 Visão Geral | Métricas, preços atuais e comparativo por produto |
| 📈 Histórico | Evolução de preços com gráfico de linha e filtros |
| 🔔 Alertas | Histórico de alertas enviados via Telegram |
| 📄 Relatórios | Geração de PDF por período com download direto |

---

## 🔔 Sistema de alertas

O alerta é disparado quando:

- Queda de preço ≥ `PRICE_DROP_THRESHOLD` (padrão: 5%)
- Menor preço histórico detectado (independente do threshold)

Anti-spam: o mesmo site não recebe mais de 1 alerta a cada 4 horas.

**Exemplo de alerta no Telegram:**

```
📉 MÍNIMO HISTÓRICO DETECTADO!

🏪 Site: Drogasil - Shampoo Doctar Plus
💰 Preço anterior: R$98.49
✅ Preço atual: R$89.99
📉 Queda: -8.6% (economia de R$8.50)

⭐ Este é o menor preço já registrado!

🔗 Ver produto
```

---

## 🏪 Sites suportados

| Site | Tipo | Produto monitorado |
|---|---|---|
| Amazon BR | Loja direta | Shampoo Doctar Plus |
| Mercado Livre | Loja direta | Shampoo Doctar Plus |
| Drogasil | Loja direta | Shampoo Doctar Plus |
| Pague Menos | Loja direta | Shampoo Doctar Plus |
| Buscapé | Agregador | JBL Reflect Aero TWS |
| Zoom | Agregador | JBL Reflect Aero TWS |

> Novos sites podem ser adicionados editando apenas o `sites_config.yaml` — sem alterar o código Python.

---

## 🛠️ Stack tecnológica

| Tecnologia | Uso |
|---|---|
| Selenium 4 | Navegação headless com suporte a JavaScript |
| BeautifulSoup 4 | Extração e parsing de HTML |
| SQLAlchemy 2 | ORM e gerenciamento do banco SQLite |
| Streamlit | Dashboard web interativo |
| Plotly | Gráficos interativos |
| ReportLab | Geração de relatórios PDF |
| python-dotenv | Gerenciamento de variáveis de ambiente |
| Requests | Integração com Telegram Bot API |

---

## 📁 Variáveis de ambiente

| Variável | Descrição | Padrão |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Token do bot Telegram | — |
| `TELEGRAM_CHAT_ID` | ID do chat para alertas | — |
| `DATABASE_PATH` | Caminho do banco SQLite | `./database/prices.db` |
| `LOG_LEVEL` | Nível de log (DEBUG/INFO/WARNING) | `INFO` |
| `LOG_FILE` | Caminho do arquivo de log | `./logs/monitor.log` |
| `PRICE_DROP_THRESHOLD` | % mínima de queda para alertar | `5.0` |
| `CHECK_INTERVAL` | Intervalo entre coletas (minutos) | `60` |

---

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 👤 Autor
**Ibermon Júnior**  
[![GitHub](https://img.shields.io/badge/GitHub-Ibjunior01-black?logo=github)](https://github.com/Ibjunior01)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue?logo=linkedin)](https://linkedin.com/in/seu-perfil)
