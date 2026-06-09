# reporter/pdf_report.py
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, HRFlowable
)

from datetime import timezone, timedelta
BRT = timezone(timedelta(hours=-3))

from datetime import datetime
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent))

from database.database import db
from database.models import PriceRecord
import logging

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path("./reports")


def generate_report(start_date: datetime, end_date: datetime) -> str:
    """
    Gera um relatório PDF com o histórico de preços no período.
    Retorna o caminho do arquivo gerado.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = OUTPUT_DIR / f"relatorio_{timestamp}.pdf"

    doc = SimpleDocTemplate(
        str(filename),
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Cabeçalho ──────────────────────────────────────
    titulo_style = ParagraphStyle(
        "titulo",
        parent=styles["Title"],
        fontSize=18,
        textColor=colors.HexColor("#1a1a2e"),
        spaceAfter=6
    )
    sub_style = ParagraphStyle(
        "sub",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#6c757d"),
        spaceAfter=20
    )

    story.append(Paragraph("Monitor de Concorrência", titulo_style))
    story.append(Paragraph(
        f"Relatório de preços — "
        f"{start_date.strftime('%d/%m/%Y')} a {end_date.strftime('%d/%m/%Y')}  |  "
        f"Gerado em {datetime.now(BRT).strftime('%d/%m/%Y %H:%M')}",
        sub_style
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#dee2e6")))
    story.append(Spacer(1, 0.4*cm))

    # ── Dados do banco ─────────────────────────────────
    with db.get_session() as session:
        records = (
            session.query(PriceRecord)
            .filter(
                PriceRecord.collected_at >= start_date,
                PriceRecord.collected_at <= end_date
            )
            .order_by(PriceRecord.site_name, PriceRecord.collected_at)
            .all()
        )

    if not records:
        story.append(Paragraph("Nenhum dado encontrado no período.", styles["Normal"]))
        doc.build(story)
        return str(filename)

    # ── Resumo por site ────────────────────────────────
    story.append(Paragraph("Resumo por site", styles["Heading2"]))
    story.append(Spacer(1, 0.2*cm))

    # Agrupa por site
    sites = {}
    for r in records:
        if r.site_name not in sites:
            sites[r.site_name] = []
        sites[r.site_name].append(r)

    resumo_data = [["Site", "Coletas", "Preço mínimo", "Preço máximo", "Último preço"]]
    for site_name, recs in sites.items():
        precos = [r.price for r in recs]
        resumo_data.append([
            site_name,
            str(len(recs)),
            f"R$ {min(precos):,.2f}",
            f"R$ {max(precos):,.2f}",
            f"R$ {recs[-1].price:,.2f}"
        ])

    tabela_resumo = Table(resumo_data, colWidths=[5.5*cm, 2*cm, 3*cm, 3*cm, 3*cm])
    tabela_resumo.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#378ADD")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))

    story.append(tabela_resumo)
    story.append(Spacer(1, 0.6*cm))

    # ── Histórico detalhado ────────────────────────────
    story.append(Paragraph("Histórico detalhado", styles["Heading2"]))
    story.append(Spacer(1, 0.2*cm))

    detalhe_data = [["Data/Hora", "Site", "Preço", "Variação", "Promoção"]]
    for r in records[-100:]:  # Últimas 100 coletas para não estourar o PDF
        detalhe_data.append([
            r.collected_at.replace(tzinfo=timezone.utc).astimezone(BRT).strftime("%d/%m %H:%M"),
            r.site_name[:30],
            f"R$ {r.price:,.2f}",
            f"-{r.price_drop_pct:.1f}%" if r.price_drop_pct > 0 else "—",
            "🔥 Sim" if r.is_promotion else "—"
        ])

    tabela_detalhe = Table(detalhe_data, colWidths=[2.5*cm, 5.5*cm, 2.5*cm, 2*cm, 2*cm])
    tabela_detalhe.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#495057")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))

    story.append(tabela_detalhe)

    doc.build(story)
    logger.info(f"Relatório gerado: {filename}")
    return str(filename)