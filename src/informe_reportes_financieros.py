"""Genera un PDF independiente con los extractos relevantes de los reportes financieros (10-K).

Este módulo construye un documento separado del informe técnico principal, dedicado
exclusivamente al contenido obtenido por reportes_financieros.py: por cada empresa, las
oraciones relevantes extraídas de su 10-K más reciente (SEC EDGAR), agrupadas por categoría
temática, con su texto original en inglés y su traducción al español.
"""

import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, PageBreak, Table, TableStyle

from src.informe import (
    COLOR_CAFE_OSCURO, COLOR_CAFE, COLOR_CAFE_CLARO, COLOR_VERDE, COLOR_VERDE_CLARO,
    COLOR_VERDE_FONDO, COLOR_AMARILLO_OSCURO, COLOR_CREMA,
    COLOR_PORTADA_FONDO, COLOR_PORTADA_CELESTE, COLOR_PORTADA_DORADO,
    COLOR_PORTADA_TEXTO, COLOR_PORTADA_TEXTO_TENUE,
    ANCHO_CONTENIDO, _nombre_empresa, _regla,
)

# Orden de lectura de las categorías temáticas (coincide con reportes_financieros.PALABRAS_CLAVE).
ORDEN_CATEGORIAS = ["ingresos", "riesgos", "crecimiento", "rentabilidad"]
ETIQUETAS_CATEGORIAS = {
    "ingresos": "Ingresos",
    "riesgos": "Riesgos",
    "crecimiento": "Crecimiento",
    "rentabilidad": "Rentabilidad",
}


def _portada_fondo(canvas_obj, doc):
    """Pinta el fondo azul marino de la portada, igual que en el informe técnico principal."""
    canvas_obj.saveState()
    ancho, alto = A4
    canvas_obj.setFillColor(COLOR_PORTADA_FONDO)
    canvas_obj.rect(0, 0, ancho, alto, stroke=0, fill=1)
    canvas_obj.setFillColor(COLOR_PORTADA_CELESTE)
    canvas_obj.rect(0, alto - 0.35 * cm, ancho, 0.35 * cm, stroke=0, fill=1)
    canvas_obj.setFillColor(COLOR_PORTADA_DORADO)
    canvas_obj.rect(0, 0, ancho, 0.35 * cm, stroke=0, fill=1)
    canvas_obj.restoreState()


def _pagina_interior(canvas_obj, doc):
    """Encabezado y pie de página de las hojas de contenido (fondo crema, igual al informe principal)."""
    canvas_obj.saveState()
    ancho, alto = A4
    canvas_obj.setFillColor(COLOR_CREMA)
    canvas_obj.rect(0, 0, ancho, alto, stroke=0, fill=1)
    canvas_obj.setFillColor(COLOR_CAFE_CLARO)
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawString(1.8 * cm, 1.0 * cm, "Reportes Financieros (10-K) — SEC EDGAR")
    canvas_obj.drawRightString(ancho - 1.8 * cm, 1.0 * cm, f"Página {doc.page}")
    canvas_obj.restoreState()


def _fuente_por_pagina(canvas_obj, doc):
    if doc.page == 1:
        _portada_fondo(canvas_obj, doc)
    else:
        _pagina_interior(canvas_obj, doc)


def generar_informe_reportes_financieros(resumen_reportes: dict, informe_path: str):
    """Ensambla el PDF de reportes financieros: portada, metodología y una sección por empresa."""
    os.makedirs(os.path.dirname(informe_path), exist_ok=True)

    doc = SimpleDocTemplate(
        informe_path,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="Reportes Financieros — Extractos de 10-K (SEC EDGAR)",
        author="Sistema de análisis financiero automatizado",
        subject="Información relevante extraída de reportes financieros oficiales (10-K)",
    )
    base = getSampleStyleSheet()

    estilo_titulo_portada = ParagraphStyle(
        "TituloPortadaRF", parent=base["Title"], fontName="Helvetica-Bold",
        fontSize=27, leading=31, textColor=COLOR_PORTADA_TEXTO, alignment=TA_CENTER,
    )
    estilo_subtitulo_portada = ParagraphStyle(
        "SubtituloPortadaRF", parent=base["Heading2"], fontName="Helvetica-Bold",
        fontSize=14, leading=18, textColor=COLOR_PORTADA_DORADO, alignment=TA_CENTER,
    )
    estilo_meta_portada = ParagraphStyle(
        "MetaPortadaRF", parent=base["BodyText"], fontName="Helvetica",
        fontSize=11, leading=16, textColor=COLOR_PORTADA_TEXTO_TENUE, alignment=TA_CENTER,
    )
    estilo_h1 = ParagraphStyle(
        "Heading1RF", parent=base["Heading1"], fontName="Helvetica-Bold",
        fontSize=18, leading=21, textColor=COLOR_CAFE_OSCURO, spaceAfter=4,
    )
    estilo_empresa = ParagraphStyle(
        "EmpresaRF", parent=base["Heading2"], fontName="Helvetica-Bold",
        fontSize=14, leading=17, textColor=COLOR_CAFE_OSCURO, spaceBefore=6, spaceAfter=2,
    )
    estilo_categoria = ParagraphStyle(
        "CategoriaRF", fontName="Helvetica-Bold", fontSize=11, leading=14,
        textColor=COLOR_VERDE, spaceBefore=8, spaceAfter=2,
    )
    estilo_traduccion = ParagraphStyle(
        "TraduccionRF", fontName="Helvetica", fontSize=10, leading=14.5,
        textColor=COLOR_CAFE_OSCURO, spaceAfter=1, bulletIndent=0, leftIndent=8,
    )
    estilo_original = ParagraphStyle(
        "OriginalRF", fontName="Helvetica-Oblique", fontSize=8.5, leading=12,
        textColor=COLOR_CAFE_CLARO, leftIndent=16, spaceAfter=7,
    )
    estilo_body = ParagraphStyle(
        "BodyRF", parent=base["BodyText"], fontName="Helvetica",
        fontSize=10.5, leading=15.5, textColor=COLOR_CAFE_OSCURO,
    )
    estilo_fuente = ParagraphStyle(
        "FuenteRF", fontName="Helvetica", fontSize=8.5, leading=12,
        textColor=COLOR_CAFE, spaceBefore=4, spaceAfter=10,
    )

    tickers_validos = [t for t, d in resumen_reportes.items() if "error" not in d]
    empresas_texto = ", ".join(_nombre_empresa(t) for t in tickers_validos) or "las empresas analizadas"

    story = []

    # --- Portada ---
    story.append(Spacer(1, 6.5 * cm))
    story.append(Paragraph("REPORTES FINANCIEROS", estilo_titulo_portada))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("Extractos relevantes de reportes 10-K (SEC EDGAR)", estilo_subtitulo_portada))
    story.append(Spacer(1, 1.3 * cm))
    story.append(_regla(COLOR_PORTADA_DORADO, alto=0.06 * cm, ancho=8 * cm))
    story.append(Spacer(1, 1.3 * cm))
    story.append(Paragraph(f"Empresas: {empresas_texto}", estilo_meta_portada))
    story.append(Spacer(1, 0.25 * cm))
    story.append(Paragraph("Fuente: SEC EDGAR (sec.gov), reporte anual Form 10-K", estilo_meta_portada))
    story.append(Spacer(1, 0.25 * cm))
    story.append(Paragraph(f"Fecha de generación: {datetime.now().strftime('%d/%m/%Y')}", estilo_meta_portada))
    story.append(PageBreak())

    # --- Metodología ---
    story.append(Paragraph("Metodología", estilo_h1))
    story.append(_regla(COLOR_VERDE_CLARO))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "Para cada empresa se descargó el reporte anual (Form 10-K) más reciente presentado ante "
        "la SEC (Securities and Exchange Commission de Estados Unidos), disponible públicamente en "
        "SEC EDGAR. Del texto completo del documento se extrajeron, mediante coincidencia de "
        "palabras clave, las oraciones relacionadas con cuatro categorías temáticas: ingresos, "
        "riesgos, crecimiento y rentabilidad.", estilo_body,
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "El Form 10-K es un documento legal que las empresas están obligadas a presentar en inglés. "
        "Para facilitar la lectura, cada oración extraída se muestra junto con una traducción "
        "automática al español; el texto original en inglés se conserva debajo, en cursiva, como "
        "referencia y para preservar la fidelidad de la cita respecto del documento fuente.", estilo_body,
    ))
    story.append(Spacer(1, 0.5 * cm))

    # --- Una sección por empresa ---
    for ticker in tickers_validos:
        datos = resumen_reportes[ticker]
        categorias = datos.get("oraciones_relevantes", {})

        story.append(Paragraph(f"{_nombre_empresa(ticker)} ({ticker})", estilo_empresa))
        story.append(_regla(COLOR_VERDE_CLARO, alto=0.05 * cm))

        for categoria in ORDEN_CATEGORIAS:
            oraciones = categorias.get(categoria, [])
            if not oraciones:
                continue
            story.append(Paragraph(ETIQUETAS_CATEGORIAS.get(categoria, categoria.title()), estilo_categoria))
            for item in oraciones:
                original = item.get("original") if isinstance(item, dict) else item
                traduccion = item.get("traduccion") if isinstance(item, dict) else None
                texto_principal = traduccion or original
                story.append(Paragraph(f"• {texto_principal}", estilo_traduccion))
                if traduccion:
                    story.append(Paragraph(f'"{original}"', estilo_original))

        if datos.get("url_filing"):
            story.append(Paragraph(f'Fuente: <link href="{datos["url_filing"]}">{datos["url_filing"]}</link>', estilo_fuente))

        story.append(Spacer(1, 0.3 * cm))
        story.append(PageBreak())

    # Quita el salto de página sobrante al final del documento.
    if story and isinstance(story[-1], PageBreak):
        story.pop()

    doc.build(story, onFirstPage=_fuente_por_pagina, onLaterPages=_fuente_por_pagina)
    return informe_path
