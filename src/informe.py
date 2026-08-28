"""Construye el informe técnico en PDF usando métricas y gráficos generados.

Este módulo extrae rangos de fechas, resúmenes de activos y descripciones automatizadas para
montar un documento PDF con las visualizaciones y analíticas del proyecto. El diseño del
documento utiliza una paleta de tres colores (verde claro, café y amarillo) para dar una
identidad visual coherente con el resto del sistema.
"""

import os
import csv
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Image, Table, TableStyle, PageBreak


# ============================================================
# PALETA DE COLORES DEL INFORME (verde claro / café / amarillo)
# ============================================================

HEX_CAFE_OSCURO = "#3b2a1a"
HEX_CAFE = "#5d4030"
HEX_CAFE_CLARO = "#8d6e52"
HEX_VERDE = "#7cb342"
HEX_VERDE_CLARO = "#c5e1a5"
HEX_VERDE_FONDO = "#f1f8e9"
HEX_AMARILLO = "#f2b705"
HEX_AMARILLO_OSCURO = "#a9790a"
HEX_CREMA = "#fbf3e3"

COLOR_CAFE_OSCURO = colors.HexColor(HEX_CAFE_OSCURO)
COLOR_CAFE = colors.HexColor(HEX_CAFE)
COLOR_CAFE_CLARO = colors.HexColor(HEX_CAFE_CLARO)
COLOR_VERDE = colors.HexColor(HEX_VERDE)
COLOR_VERDE_CLARO = colors.HexColor(HEX_VERDE_CLARO)
COLOR_VERDE_FONDO = colors.HexColor(HEX_VERDE_FONDO)
COLOR_AMARILLO = colors.HexColor(HEX_AMARILLO)
COLOR_AMARILLO_OSCURO = colors.HexColor(HEX_AMARILLO_OSCURO)
COLOR_CREMA = colors.HexColor(HEX_CREMA)

ANCHO_CONTENIDO = 17.4 * cm

# ============================================================
# PALETA EXCLUSIVA DE LA CARÁTULA (azul marino / celeste / dorado)
# ============================================================
# Las páginas interiores conservan la paleta café/verde/amarillo original; la carátula usa esta
# paleta aparte, con un aire más "fintech", para diferenciarse visualmente del resto del informe.

HEX_PORTADA_FONDO = "#0b1524"
HEX_PORTADA_CELESTE = "#38bdf8"
HEX_PORTADA_DORADO = "#f2b705"
HEX_PORTADA_TEXTO = "#e2e8f0"
HEX_PORTADA_TEXTO_TENUE = "#94a3b8"

COLOR_PORTADA_FONDO = colors.HexColor(HEX_PORTADA_FONDO)
COLOR_PORTADA_CELESTE = colors.HexColor(HEX_PORTADA_CELESTE)
COLOR_PORTADA_DORADO = colors.HexColor(HEX_PORTADA_DORADO)
COLOR_PORTADA_TEXTO = colors.HexColor(HEX_PORTADA_TEXTO)
COLOR_PORTADA_TEXTO_TENUE = colors.HexColor(HEX_PORTADA_TEXTO_TENUE)

# Logotipo oficial de cada empresa (descargado de Wikimedia Commons) que se muestra en la carátula.
ARCHIVOS_LOGO = {
    "AAPL": "aapl.png",
    "AMZN": "amzn.png",
    "GOOGL": "googl.png",
    "META": "meta.png",
    "MSFT": "msft.png",
    "NFLX": "nflx.png",
    "NVDA": "nvda.png",
    "TSLA": "tsla.png",
}


def _nombre_empresa(ticker: str) -> str:
    nombres = {
        "AAPL": "Apple",
        "AMZN": "Amazon",
        "GOOGL": "Alphabet",
        "MSFT": "Microsoft",
        "TSLA": "Tesla",
        "NVDA": "NVIDIA",
        "META": "Meta",
        "NFLX": "Netflix",
        "IBM": "IBM",
        "FB": "Meta",
        "BABA": "Alibaba",
    }
    return nombres.get(ticker.upper(), ticker.upper())


def _formatear_tickers(tickers):
    # Convierte una lista de tickers en una cadena legible con nombres de empresas.
    nombres = [_nombre_empresa(t) for t in tickers]
    if not nombres:
        return ""
    if len(nombres) == 1:
        return nombres[0]
    if len(nombres) == 2:
        return f"{nombres[0]} y {nombres[1]}"
    return ", ".join(nombres[:-1]) + " y " + nombres[-1]


def _obtener_activos_analizados(rangos_fechas: dict, resumen_activos: dict):
    # Une los tickers detectados por las fechas y los calculados en el resumen de activos.
    return sorted(set(rangos_fechas.keys()) | set(resumen_activos.keys()))


def _activo_por_metric(resumen_activos: dict, key: str, modo: str = "max"):
    # Devuelve el ticker con el valor máximo o mínimo según la métrica entregada.
    if not resumen_activos:
        return None
    if modo == "max":
        return max(resumen_activos, key=lambda k: resumen_activos[k].get(key, float("-inf")))
    return min(resumen_activos, key=lambda k: resumen_activos[k].get(key, float("inf")))


def _b(texto: str) -> str:
    # Envuelve un texto en negrita usando el marcado que entiende Paragraph de ReportLab.
    return f"<b>{texto}</b>"


# ============================================================
# DECORACIÓN DE PÁGINAS
# ============================================================

def _generar_imagen_portada(resultados_dir: str, destino: str):
    """Genera la imagen decorativa de la carátula: líneas de precio normalizado (base 100) de cada
    activo analizado, sin ejes ni leyenda, en tonos claros de la paleta café/verde/amarillo del
    informe para que resalten sobre el fondo oscuro de la portada."""
    ruta_datos = os.path.join(resultados_dir, "datos_preprocesados.csv")
    if not os.path.isfile(ruta_datos):
        return None

    try:
        df = pd.read_csv(ruta_datos, usecols=["Date", "Ticker", "Close"])
    except Exception:
        return None
    if df.empty:
        return None

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date", "Close"]).sort_values(["Ticker", "Date"])
    if df.empty:
        return None

    # Paleta celeste/dorado/blanco pensada para leerse bien sobre el azul marino de la carátula.
    paleta = ["#38bdf8", "#f2b705", "#e2e8f0", "#7dd3fc", "#fbbf24", "#94a3b8", "#0ea5e9", "#fde68a"]

    fig, ax = plt.subplots(figsize=(10, 4.4), dpi=200)
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")

    for indice, (_, grupo) in enumerate(df.groupby("Ticker")):
        if grupo.empty or grupo["Close"].iloc[0] == 0:
            continue
        normalizado = 100 * grupo["Close"] / grupo["Close"].iloc[0]
        ax.plot(grupo["Date"], normalizado.values, color=paleta[indice % len(paleta)], linewidth=1.7, alpha=0.92)

    ax.axis("off")
    fig.tight_layout(pad=0)

    try:
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        fig.savefig(destino, transparent=True, bbox_inches="tight", pad_inches=0.05)
    except Exception:
        destino = None
    finally:
        plt.close(fig)

    return destino


def _dibujar_logos_empresas(canvas_obj, ancho, tickers, directorio_assets):
    # Dibuja el logotipo oficial de cada empresa analizada sobre una tarjeta blanca redondeada,
    # a modo de tira "empresas analizadas" en la parte inferior de la portada. Si por algún motivo
    # el archivo del logo no está disponible, se recurre al ticker como texto de respaldo.
    if not tickers:
        return

    columnas = 4
    filas = [tickers[i:i + columnas] for i in range(0, len(tickers), columnas)]
    ancho_tarjeta = 2.7 * cm
    alto_tarjeta = 1.7 * cm
    espacio_x = 3.0 * cm
    espacio_y = 2.15 * cm
    y_inicio = 6.5 * cm
    margen_interno = 0.28 * cm

    canvas_obj.saveState()
    for fila_idx, fila in enumerate(filas):
        y = y_inicio - fila_idx * espacio_y
        ancho_total = (len(fila) - 1) * espacio_x
        x_inicio = ancho / 2 - ancho_total / 2
        for col_idx, ticker in enumerate(fila):
            x = x_inicio + col_idx * espacio_x
            archivo = ARCHIVOS_LOGO.get(ticker.upper())
            ruta_logo = os.path.join(directorio_assets, "logos", archivo) if archivo else None

            canvas_obj.setFillColor(colors.white)
            canvas_obj.roundRect(
                x - ancho_tarjeta / 2, y - alto_tarjeta / 2, ancho_tarjeta, alto_tarjeta,
                radius=0.18 * cm, fill=1, stroke=0,
            )

            dibujado = False
            if ruta_logo and os.path.isfile(ruta_logo):
                try:
                    canvas_obj.drawImage(
                        ruta_logo,
                        x - ancho_tarjeta / 2 + margen_interno, y - alto_tarjeta / 2 + margen_interno,
                        width=ancho_tarjeta - 2 * margen_interno, height=alto_tarjeta - 2 * margen_interno,
                        preserveAspectRatio=True, anchor="c", mask="auto",
                    )
                    dibujado = True
                except Exception:
                    dibujado = False

            if not dibujado:
                canvas_obj.setFillColor(colors.black)
                canvas_obj.setFont("Helvetica-Bold", 8)
                canvas_obj.drawCentredString(x, y - 3, ticker.upper())
    canvas_obj.restoreState()


def _dibujar_portada(canvas_obj, doc, imagen_portada=None, tickers=None, directorio_assets=None):
    # Pinta el fondo azul marino de la portada con franjas de acento celeste y dorado.
    ancho, alto = A4
    canvas_obj.saveState()
    canvas_obj.setFillColor(COLOR_PORTADA_FONDO)
    canvas_obj.rect(0, 0, ancho, alto, fill=1, stroke=0)
    canvas_obj.setFillColor(COLOR_PORTADA_CELESTE)
    canvas_obj.rect(0, alto - 0.5 * cm, ancho, 0.5 * cm, fill=1, stroke=0)
    canvas_obj.setFillColor(COLOR_PORTADA_DORADO)
    canvas_obj.rect(0, 0, ancho, 0.5 * cm, fill=1, stroke=0)

    if imagen_portada and os.path.isfile(imagen_portada):
        margen = 1.3 * cm
        alto_img = 6.6 * cm
        y_img = alto - 1.3 * cm - alto_img
        try:
            canvas_obj.drawImage(
                imagen_portada, margen, y_img, width=ancho - 2 * margen, height=alto_img,
                preserveAspectRatio=True, anchor="c", mask="auto",
            )
        except Exception:
            pass

    _dibujar_logos_empresas(canvas_obj, ancho, tickers or [], directorio_assets or "")

    canvas_obj.restoreState()


def _dibujar_pagina(canvas_obj, doc):
    # Encabezado y pie de página de las hojas interiores del informe.
    ancho, alto = A4
    canvas_obj.saveState()

    canvas_obj.setFillColor(COLOR_VERDE_CLARO)
    canvas_obj.rect(0, alto - 0.3 * cm, ancho, 0.3 * cm, fill=1, stroke=0)
    canvas_obj.setFillColor(COLOR_CAFE)
    canvas_obj.setFont("Helvetica-Bold", 8.5)
    canvas_obj.drawString(1.8 * cm, alto - 1.05 * cm, "FINANCE PREDICTION PRO")
    canvas_obj.setFont("Helvetica", 8.5)
    canvas_obj.setFillColor(COLOR_CAFE_CLARO)
    canvas_obj.drawRightString(ancho - 1.8 * cm, alto - 1.05 * cm, "Informe Técnico de Análisis Financiero")

    canvas_obj.setFillColor(COLOR_AMARILLO)
    canvas_obj.rect(0, 1.2 * cm, ancho, 0.07 * cm, fill=1, stroke=0)
    canvas_obj.setFillColor(COLOR_CAFE_CLARO)
    canvas_obj.setFont("Helvetica", 8)
    canvas_obj.drawString(1.8 * cm, 0.75 * cm, "Generado automáticamente con Python, ReportLab y modelos de Machine Learning")
    canvas_obj.setFillColor(COLOR_CAFE)
    canvas_obj.setFont("Helvetica-Bold", 9)
    canvas_obj.drawRightString(ancho - 1.8 * cm, 0.75 * cm, f"Página {doc.page}")

    canvas_obj.restoreState()


# ============================================================
# BLOQUES VISUALES REUTILIZABLES
# ============================================================

def _regla(color_fondo, alto=0.09 * cm, ancho=ANCHO_CONTENIDO):
    tabla = Table([[""]], colWidths=[ancho], rowHeights=[alto])
    tabla.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color_fondo)]))
    return tabla


def _banda_titulo(texto, estilo):
    # Título de gráfico presentado sobre una banda café oscuro con texto crema.
    tabla = Table([[Paragraph(texto, estilo)]], colWidths=[ANCHO_CONTENIDO])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_CAFE_OSCURO),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return tabla


def _cita_destacada(texto, estilo):
    # Bloque de cita con una barra verde a la izquierda y fondo verde muy claro.
    tabla = Table([["", Paragraph(texto, estilo)]], colWidths=[0.3 * cm, ANCHO_CONTENIDO - 0.3 * cm])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), COLOR_VERDE),
        ("BACKGROUND", (1, 0), (1, -1), COLOR_VERDE_FONDO),
        ("LEFTPADDING", (1, 0), (1, -1), 14),
        ("RIGHTPADDING", (1, 0), (1, -1), 14),
        ("TOPPADDING", (1, 0), (1, -1), 10),
        ("BOTTOMPADDING", (1, 0), (1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return tabla


def _tabla_ranking(ranking, estilo_pos, estilo_empresa, estilo_valor):
    # Tabla compacta de ranking (1º a 4º lugar) usada bajo los gráficos comparativos.
    medallas = ["1º", "2º", "3º", "4º"]
    filas = []
    for indice, (ticker, texto_valor) in enumerate(ranking):
        posicion = medallas[indice] if indice < len(medallas) else f"{indice + 1}º"
        filas.append([
            Paragraph(posicion, estilo_pos),
            Paragraph(_nombre_empresa(ticker), estilo_empresa),
            Paragraph(texto_valor, estilo_valor),
        ])
    tabla = Table(filas, colWidths=[1.8 * cm, ANCHO_CONTENIDO - 1.8 * cm - 4.2 * cm, 4.2 * cm])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_CREMA),
        ("BOX", (0, 0), (-1, -1), 0.8, COLOR_VERDE),
        ("LINEBELOW", (0, 0), (-1, -2), 0.35, COLOR_VERDE_CLARO),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
    ]))
    return tabla


def _panel_resumen(filas, estilo_label, estilo_valor):
    # Panel amarillo con datos clave del análisis (activos, periodo, modelos).
    celdas = []
    for etiqueta, valor in filas:
        celdas.append([Paragraph(etiqueta, estilo_label), Paragraph(valor, estilo_valor)])
    tabla = Table(celdas, colWidths=[5.2 * cm, ANCHO_CONTENIDO - 5.2 * cm])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), COLOR_CREMA),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, COLOR_VERDE_CLARO),
        ("BOX", (0, 0), (-1, -1), 0.8, COLOR_AMARILLO),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return tabla


# ============================================================
# LECTURA Y CÁLCULO DE DATOS
# ============================================================

def _obtener_rango_fechas(data_dir: str):
    # Escanea los archivos CSV de datos y extrae los rangos de fechas de cada ticker.
    rangos = {}
    if not os.path.isdir(data_dir):
        return rangos

    for nombre_archivo in sorted(os.listdir(data_dir)):
        if not nombre_archivo.lower().endswith(".csv") or "noticias" in nombre_archivo.lower():
            continue

        ruta = os.path.join(data_dir, nombre_archivo)
        try:
            with open(ruta, newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                fechas = []
                for fila in reader:
                    valor = fila.get("Date") or fila.get("date")
                    if not valor:
                        continue
                    try:
                        fechas.append(datetime.strptime(valor, "%Y-%m-%d"))
                    except ValueError:
                        try:
                            fechas.append(datetime.fromisoformat(valor))
                        except ValueError:
                            continue
            if fechas:
                ticker = os.path.splitext(nombre_archivo)[0]
                rangos[ticker] = (
                    min(fechas).strftime("%d/%m/%Y"),
                    max(fechas).strftime("%d/%m/%Y"),
                )
        except Exception:
            continue

    return rangos


def _obtener_resumen_activos(data_dir: str, resultados_dir: str):
    # Construye un resumen de métricas clave por activo usando los datos preprocesados si están disponibles.
    resumen = {}
    datos_preprocesados = os.path.join(resultados_dir, "datos_preprocesados.csv")

    if os.path.isfile(datos_preprocesados):
        try:
            df = pd.read_csv(datos_preprocesados)
        except Exception:
            df = pd.DataFrame()

        if not df.empty and "Ticker" in df.columns and "Close" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
            for ticker in sorted(df["Ticker"].dropna().unique()):
                df_ticker = df[df["Ticker"] == ticker].dropna(subset=["Date", "Close"]).sort_values("Date")
                if df_ticker.empty:
                    continue

                close_inicial = float(df_ticker["Close"].iloc[0])
                close_final = float(df_ticker["Close"].iloc[-1])
                if close_inicial == 0:
                    continue
                rendimiento_general = ((close_final / close_inicial) - 1) * 100
                rendimientos_diarios = df_ticker["Close"].pct_change().dropna()
                volatilidad = float(rendimientos_diarios.std() * 100) if not rendimientos_diarios.empty else 0.0

                # Calcula rendimiento anual y métricas de precio para el resumen del activo.
                df_ticker["year"] = df_ticker["Date"].dt.year
                rendimiento_anual = df_ticker.groupby("year")["Close"].agg(
                    lambda s: ((s.iloc[-1] / s.iloc[0]) - 1) * 100 if s.iloc[0] else 0.0
                )
                if rendimiento_anual.empty:
                    continue

                mejor_anio = int(rendimiento_anual.idxmax())
                mejor_valor = float(rendimiento_anual.max())
                peor_anio = int(rendimiento_anual.idxmin())
                peor_valor = float(rendimiento_anual.min())
                precio_maximo = float(df_ticker["Close"].max())
                volumen_promedio = float(df_ticker["Volume"].dropna().mean()) if "Volume" in df_ticker.columns else 0.0

                resumen[ticker] = {
                    "rendimiento_general": rendimiento_general,
                    "volatilidad": volatilidad,
                    "mejor_anio": mejor_anio,
                    "mejor_valor": mejor_valor,
                    "peor_anio": peor_anio,
                    "peor_valor": peor_valor,
                    "rendimiento_por_anio": {int(a): float(v) for a, v in rendimiento_anual.items()},
                    "precio_maximo": precio_maximo,
                    "close_final": close_final,
                    "volumen_promedio": volumen_promedio,
                    "anio_inicio": int(df_ticker["Date"].dt.year.min()),
                    "anio_fin": int(df_ticker["Date"].dt.year.max()),
                }

            return resumen

    if not os.path.isdir(data_dir):
        return resumen

    # Si no hay datos preprocesados accesibles, vuelve a calcular el resumen desde los CSV originales.
    for nombre_archivo in sorted(os.listdir(data_dir)):
        if not nombre_archivo.lower().endswith(".csv") or "noticias" in nombre_archivo.lower():
            continue

        ruta = os.path.join(data_dir, nombre_archivo)
        try:
            df = pd.read_csv(ruta)
            if "Close" not in df.columns:
                continue

            df["Date"] = pd.to_datetime(df["Date"], utc=True, errors="coerce")
            df = df.dropna(subset=["Date", "Close"]).sort_values("Date")
            if df.empty:
                continue

            close_inicial = float(df["Close"].iloc[0])
            close_final = float(df["Close"].iloc[-1])
            if close_inicial == 0:
                continue
            rendimiento_general = ((close_final / close_inicial) - 1) * 100
            rendimientos_diarios = df["Close"].pct_change().dropna()
            volatilidad = float(rendimientos_diarios.std() * 100) if not rendimientos_diarios.empty else 0.0

            df["year"] = df["Date"].dt.year
            rendimiento_anual = df.groupby("year")["Close"].agg(lambda s: ((s.iloc[-1] / s.iloc[0]) - 1) * 100 if s.iloc[0] else 0.0)
            if rendimiento_anual.empty:
                continue

            mejor_anio = int(rendimiento_anual.idxmax())
            mejor_valor = float(rendimiento_anual.max())
            peor_anio = int(rendimiento_anual.idxmin())
            peor_valor = float(rendimiento_anual.min())
            precio_maximo = float(df["Close"].max())
            volumen_promedio = float(df["Volume"].dropna().mean()) if "Volume" in df.columns else 0.0

            resumen[os.path.splitext(nombre_archivo)[0]] = {
                "rendimiento_general": rendimiento_general,
                "volatilidad": volatilidad,
                "mejor_anio": mejor_anio,
                "mejor_valor": mejor_valor,
                "peor_anio": peor_anio,
                "peor_valor": peor_valor,
                "rendimiento_por_anio": {int(a): float(v) for a, v in rendimiento_anual.items()},
                "precio_maximo": precio_maximo,
                "close_final": close_final,
                "volumen_promedio": volumen_promedio,
                "anio_inicio": int(df["Date"].dt.year.min()),
                "anio_fin": int(df["Date"].dt.year.max()),
            }
        except Exception:
            continue

    return resumen


def _calcular_matriz_correlacion(resultados_dir: str):
    # Calcula la correlación real de precios de cierre entre activos a partir de los datos
    # preprocesados, para que la descripción del gráfico de correlación cite coeficientes reales
    # en lugar de una frase genérica.
    ruta_datos = os.path.join(resultados_dir, "datos_preprocesados.csv")
    if not os.path.isfile(ruta_datos):
        return None
    try:
        df = pd.read_csv(ruta_datos, usecols=["Date", "Ticker", "Close"])
    except Exception:
        return None
    if df.empty:
        return None

    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df = df.dropna(subset=["Date", "Close"])
    pivote = df.pivot_table(index="Date", columns="Ticker", values="Close")
    if pivote.shape[1] < 2:
        return None
    return pivote.corr()


def _obtener_tickers_desde_data(data_dir: str):
    tickers = []
    if not os.path.isdir(data_dir):
        return tickers
    for nombre_archivo in sorted(os.listdir(data_dir)):
        if not nombre_archivo.lower().endswith(".csv") or "noticias" in nombre_archivo.lower():
            continue
        tickers.append(os.path.splitext(nombre_archivo)[0].upper())
    return sorted(set(tickers))


def _periodo_favorable(rendimiento_por_anio: dict):
    # Determina el tramo de años consecutivos con mejor desempeño, expandiendo desde el año
    # de mayor rendimiento mientras los años vecinos también hayan sido positivos.
    if not rendimiento_por_anio:
        return None

    anios_ordenados = sorted(rendimiento_por_anio.keys())
    mejor_anio = max(rendimiento_por_anio, key=lambda a: rendimiento_por_anio[a])
    inicio = fin = mejor_anio
    indice = anios_ordenados.index(mejor_anio)

    i = indice - 1
    while i >= 0 and anios_ordenados[i] == inicio - 1 and rendimiento_por_anio[anios_ordenados[i]] > 0:
        inicio = anios_ordenados[i]
        i -= 1

    i = indice + 1
    while i < len(anios_ordenados) and anios_ordenados[i] == fin + 1 and rendimiento_por_anio[anios_ordenados[i]] > 0:
        fin = anios_ordenados[i]
        i += 1

    return inicio, fin


def _texto_trayectoria_anual(nombre_empresa_b: str, resumen: dict) -> str:
    # Construye una narrativa año a año: el mejor tramo, los siguientes años más favorables
    # (2º, 3º y 4º) y el año más débil, siempre a partir de los rendimientos anuales reales.
    rendimiento_por_anio = resumen.get("rendimiento_por_anio") or {}
    if len(rendimiento_por_anio) < 2:
        return ""

    periodo = _periodo_favorable(rendimiento_por_anio)
    ranking_anios = sorted(rendimiento_por_anio.items(), key=lambda kv: kv[1], reverse=True)
    anios_del_periodo = set(range(periodo[0], periodo[1] + 1)) if periodo else set()

    frases = []
    if periodo:
        inicio, fin = periodo
        if inicio == fin:
            frases.append(
                f"Año a año, {nombre_empresa_b} tuvo su mejor desempeño en {inicio}, "
                f"con una variación aproximada del {rendimiento_por_anio[inicio]:+.2f}%."
            )
        else:
            frases.append(
                f"Año a año, {nombre_empresa_b} estuvo bien desde {inicio} hasta {fin}, encadenando "
                f"crecimiento en cada uno de esos ejercicios."
            )

    # Solo se listan como "mejores años" adicionales los que tuvieron rendimiento positivo,
    # para no etiquetar erróneamente un año negativo como un buen año.
    siguientes = [(a, v) for a, v in ranking_anios if a not in anios_del_periodo and v > 0][:3]
    if siguientes:
        posiciones = ["segundo", "tercer", "cuarto"]
        detalle = ", ".join(
            f"el {posiciones[i]} mejor año fue {a} ({v:+.2f}%)" for i, (a, v) in enumerate(siguientes)
        )
        frases.append(f"Completando el orden, {detalle}.")

    peor_anio = min(rendimiento_por_anio, key=lambda a: rendimiento_por_anio[a])
    if peor_anio not in anios_del_periodo and peor_anio not in {a for a, _ in siguientes}:
        frases.append(
            f"En contraste, {peor_anio} fue el ejercicio más débil de {nombre_empresa_b}, "
            f"con una variación del {rendimiento_por_anio[peor_anio]:+.2f}%."
        )

    return " ".join(frases)


def _formatear_valor_ranking(valor: float, tipo: str) -> str:
    if tipo == "%":
        return f"{valor:+.2f}%"
    if tipo == "$":
        return f"${valor:,.2f}"
    return f"{valor / 1_000_000:,.1f} M"


# Métrica, tipo de formato y título usados para construir el ranking bajo cada gráfico comparativo.
_METRICA_RANKING_POR_GRAFICO = {
    "comparacion_empresas": ("rendimiento_general", "%", "Ranking por rendimiento total del periodo"),
    "rendimiento_acumulado": ("rendimiento_general", "%", "Ranking por rendimiento acumulado"),
    "precios_normalizados": ("rendimiento_general", "%", "Ranking por rendimiento relativo"),
    "boxplot_precios": ("volatilidad", "%", "Ranking por volatilidad diaria (mayor a menor)"),
    "retornos_diarios": ("volatilidad", "%", "Ranking por volatilidad diaria (mayor a menor)"),
    "comparacion_volumen": ("volumen_promedio", "vol", "Ranking por volumen promedio negociado"),
    "grafico_pastel": ("close_final", "$", "Ranking por precio de cierre más reciente"),
    "grafico_velas": ("precio_maximo", "$", "Ranking por precio máximo alcanzado"),
    "grafico_radar": ("rendimiento_general", "%", "Ranking por rendimiento general"),
}


def _ranking_para_grafico(nombre_archivo: str, resumen_activos: dict):
    # Devuelve (titulo_ranking, lista_de_filas) con el 1º al 4º lugar para los gráficos
    # que comparan varias empresas a la vez, o None si el gráfico no aplica.
    nombre_base = os.path.splitext(nombre_archivo)[0]
    config = _METRICA_RANKING_POR_GRAFICO.get(nombre_base)
    if not config or not resumen_activos:
        return None

    clave, tipo, titulo = config
    activos_validos = {t: d for t, d in resumen_activos.items() if clave in d}
    if len(activos_validos) < 2:
        return None

    ordenados = sorted(activos_validos.items(), key=lambda kv: kv[1][clave], reverse=True)[:4]
    filas = [(ticker, _formatear_valor_ranking(datos[clave], tipo)) for ticker, datos in ordenados]
    return titulo, filas


# ============================================================
# TÍTULOS Y DESCRIPCIONES DE LOS GRÁFICOS
# ============================================================

def _titulo_grafico(nombre_archivo: str) -> str:
    # Genera un título legible y profesional para cada gráfico según su nombre de archivo.
    nombre_base = os.path.splitext(nombre_archivo)[0]

    if nombre_base.startswith("tendencia_"):
        ticker = nombre_base.replace("tendencia_", "").upper()
        return f"Tendencia de precio — {_nombre_empresa(ticker)} ({ticker})"
    if nombre_base.startswith("histograma_"):
        ticker = nombre_base.replace("histograma_", "").upper()
        return f"Distribución de precios — {_nombre_empresa(ticker)} ({ticker})"
    if nombre_base.startswith("scatter_"):
        ticker = nombre_base.replace("scatter_", "").upper()
        return f"Volumen frente a precio — {_nombre_empresa(ticker)} ({ticker})"

    titulos_fijos = {
        "comparacion_empresas": "Comparación histórica entre empresas",
        "correlacion_empresas": "Correlación de precios entre empresas",
        "rendimiento_acumulado": "Rendimiento acumulado por empresa",
        "retornos_diarios": "Retornos diarios",
        "precios_normalizados": "Precios normalizados",
        "boxplot_precios": "Distribución comparada de precios de cierre",
        "comparacion_volumen": "Volumen negociado por empresa",
        "grafico_pastel": "Participación relativa por precio de cierre",
        "grafico_velas": "Apertura, cierre, máximos y mínimos",
        "grafico_radar": "Rendimiento, volatilidad y volumen combinados",
        "confusion_scikit": "Matriz de confusión — modelos de Scikit-Learn",
        "roc_scikit": "Curva ROC — modelos de Scikit-Learn",
        "tensorflow_accuracy": "Exactitud del modelo — TensorFlow/Keras",
        "tensorflow_loss": "Pérdida del modelo — TensorFlow/Keras",
        "sentiment_distribution": "Distribución del sentimiento en las noticias financieras",
        "top_words": "Palabras más frecuentes en las noticias analizadas",
    }
    if nombre_base in titulos_fijos:
        return titulos_fijos[nombre_base]

    return nombre_base.replace("_", " ").capitalize()


def _crear_descripcion_grafico(nombre_archivo: str, rangos_fechas: dict, resumen_activos: dict,
                                resultados_tf: dict = None, resultados_pt: dict = None, resumen_nlp: dict = None,
                                matriz_correlacion=None):
    # Genera una descripción textual apropiada para cada gráfico según su nombre.
    nombre_base = os.path.splitext(nombre_archivo)[0]
    activos = _obtener_activos_analizados(rangos_fechas, resumen_activos)
    empresas_texto = _formatear_tickers(activos)

    def _descripcion_general(titulo, ejemplo_1, ejemplo_2):
        if activos:
            nombre_ejemplo1 = _nombre_empresa(activos[0])
            nombre_ejemplo2 = _nombre_empresa(activos[1]) if len(activos) > 1 else "otra empresa"
            return (
                f"Este gráfico muestra {titulo} para los activos analizados: {empresas_texto}. "
                f"En concreto, se incluyen datos reales de {_b(nombre_ejemplo1)} y {_b(nombre_ejemplo2)}, "
                f"lo que permite comparar su comportamiento relativo dentro de la visualización."
            )
        return (
            f"Este gráfico muestra {titulo} para los activos analizados. "
            f"Ayuda a interpretar cómo varían los datos entre los activos y cuál es el peso relativo de cada uno en el conjunto."
        )

    if nombre_base.startswith("tendencia_"):
        ticker = nombre_base.replace("tendencia_", "")
        nombre_empresa = _b(_nombre_empresa(ticker))
        rango = ""
        if ticker in rangos_fechas:
            rango = f" entre {rangos_fechas[ticker][0]} y {rangos_fechas[ticker][1]}"
        if ticker in resumen_activos:
            resumen = resumen_activos[ticker]
            texto = (
                f"Este gráfico de tendencia muestra la evolución del precio de cierre ajustado de {nombre_empresa} ({ticker}) entre {resumen['anio_inicio']} y {resumen['anio_fin']}. "
                f"Representa, en una sola línea, cómo se movió realmente la acción día a día: los tramos con pendiente más pronunciada señalan los periodos de mayor actividad del mercado sobre el título. "
            )
            trayectoria = _texto_trayectoria_anual(nombre_empresa, resumen)
            if trayectoria:
                texto += trayectoria
            else:
                texto += (
                    f"En {resumen['mejor_anio']}, {nombre_empresa} alcanzó su mejor rendimiento anual, con un incremento aproximado del {resumen['mejor_valor']:.2f}%, "
                    "lo que refleja su momento de mayor fortaleza dentro del periodo analizado."
                )
            return texto
        return (
            f"Este gráfico de tendencia muestra la evolución del precio de cierre ajustado de {nombre_empresa} ({ticker}){rango}. "
            f"Permite observar si la empresa atravesó fases alcistas, bajistas o de consolidación, y en qué momentos tuvo mayor influencia sobre el comportamiento del activo."
        )

    if nombre_base.startswith("histograma_"):
        ticker = nombre_base.replace("histograma_", "")
        nombre_empresa = _b(_nombre_empresa(ticker))
        if ticker in resumen_activos:
            resumen = resumen_activos[ticker]
            texto = (
                f"Este histograma refleja la distribución de los precios de cierre de {nombre_empresa} ({ticker}) entre {resumen['anio_inicio']} y {resumen['anio_fin']}. "
                f"Representa con qué frecuencia el precio se ubicó dentro de cada rango: una concentración en un tramo estrecho indica un comportamiento más estable, "
                f"mientras que una distribución más dispersa señala mayor volatilidad y, por lo tanto, mayor incertidumbre en el precio, con una volatilidad diaria medida del {resumen['volatilidad']:.2f}%. "
            )
            trayectoria = _texto_trayectoria_anual(nombre_empresa, resumen)
            if trayectoria:
                texto += trayectoria
            return texto
        return (
            f"Este histograma refleja la distribución de los precios de cierre de {nombre_empresa} ({ticker}). "
            f"Permite identificar con qué frecuencia el precio se mantuvo dentro de ciertos rangos y estimar su volatilidad relativa en el contexto general del análisis."
        )

    if nombre_base.startswith("scatter_"):
        ticker = nombre_base.replace("scatter_", "")
        nombre_empresa = _b(_nombre_empresa(ticker))
        if ticker in resumen_activos:
            resumen = resumen_activos[ticker]
            texto = (
                f"Este diagrama de dispersión muestra la relación entre el volumen negociado y el precio de cierre de {nombre_empresa} ({ticker}). "
                f"Representa si los movimientos de precio vienen acompañados de cambios relevantes en el volumen: cuando ambas variables suben juntas suele indicar mayor "
                f"interés inversor, una señal de que {nombre_empresa} ganó protagonismo en el mercado durante ese periodo. "
            )
            trayectoria = _texto_trayectoria_anual(nombre_empresa, resumen)
            if trayectoria:
                texto += trayectoria
            return texto
        return (
            f"Este diagrama relaciona el volumen negociado con el precio de cierre para {nombre_empresa} ({ticker}). "
            f"Muestra si los movimientos de precio vienen acompañados de cambios relevantes en el volumen, lo que ayuda a interpretar el interés real del mercado."
        )

    if nombre_base == "comparacion_empresas":
        tickers_texto = empresas_texto or "las empresas analizadas"
        if resumen_activos:
            activo_mas_impulso = max(resumen_activos, key=lambda k: resumen_activos[k]["rendimiento_general"])
            activo_mas_regular = min(resumen_activos, key=lambda k: resumen_activos[k]["volatilidad"])
            activo_mas_volatil = max(resumen_activos, key=lambda k: resumen_activos[k]["volatilidad"])
            mejor_anio_activo = max(resumen_activos, key=lambda k: resumen_activos[k]["mejor_valor"])
            activo_mayor_precio = max(resumen_activos, key=lambda k: resumen_activos[k]["precio_maximo"])
            mejor_anio = resumen_activos[mejor_anio_activo]["mejor_anio"]
            mejor_valor = resumen_activos[mejor_anio_activo]["mejor_valor"]

            nombre_impulso = _b(_nombre_empresa(activo_mas_impulso))
            nombre_regular = _b(_nombre_empresa(activo_mas_regular))
            nombre_volatil = _b(_nombre_empresa(activo_mas_volatil))
            nombre_mejor = _b(_nombre_empresa(mejor_anio_activo))
            nombre_precio = _b(_nombre_empresa(activo_mayor_precio))

            if activo_mas_impulso == activo_mas_regular and activo_mas_impulso != activo_mas_volatil:
                descripcion = (
                    f"{nombre_impulso} destacó tanto por su impulso como por su regularidad, "
                    f"mientras que {nombre_volatil} fue el activo con mayor volatilidad. "
                )
            elif activo_mas_impulso == activo_mas_volatil and activo_mas_impulso != activo_mas_regular:
                descripcion = (
                    f"{nombre_impulso} mostró el mayor impulso y, a la vez, la mayor volatilidad, "
                    f"mientras que {nombre_regular} mantuvo el comportamiento más regular. "
                )
            elif activo_mas_regular == activo_mas_volatil and activo_mas_regular != activo_mas_impulso:
                descripcion = (
                    f"{nombre_regular} destacó tanto por su regularidad como por su volatilidad, "
                    f"mientras que {nombre_impulso} fue el activo con mayor impulso. "
                )
            elif activo_mas_impulso == activo_mas_regular == activo_mas_volatil:
                descripcion = (
                    f"{nombre_impulso} fue, a la vez, el activo más destacado en impulso, regularidad y volatilidad. "
                )
            else:
                descripcion = (
                    f"{nombre_impulso} fue la empresa con mayor impulso, "
                    f"{nombre_regular} mantuvo el patrón más regular y {nombre_volatil} presentó la mayor volatilidad. "
                )

            descripcion += (
                f"En términos de precio absoluto, {nombre_precio} se ubica en el nivel más alto del gráfico, "
                f"aunque {nombre_impulso} continúa siendo el activo con mayor crecimiento porcentual relativo en el periodo. "
            )

            return (
                f"Este gráfico compara el comportamiento histórico de {tickers_texto} sobre una misma escala temporal. "
                f"{descripcion}Adicionalmente, {nombre_mejor} sobresalió en {mejor_anio} con un rendimiento anual cercano al {mejor_valor:.2f}% respecto de su punto de partida."
            )
        return _descripcion_general("el comportamiento histórico comparado", "una empresa puede liderar la tendencia", "otra puede ser más estable")

    if nombre_base == "correlacion_empresas":
        if matriz_correlacion is not None and matriz_correlacion.shape[0] >= 2:
            columnas = matriz_correlacion.columns.tolist()
            pares = []
            for i in range(len(columnas)):
                for j in range(i + 1, len(columnas)):
                    valor = matriz_correlacion.iloc[i, j]
                    if pd.notna(valor):
                        pares.append((columnas[i], columnas[j], float(valor)))
            if pares:
                par_max = max(pares, key=lambda p: p[2])
                par_min = min(pares, key=lambda p: p[2])
                nombre_max_1, nombre_max_2 = _b(_nombre_empresa(par_max[0])), _b(_nombre_empresa(par_max[1]))
                nombre_min_1, nombre_min_2 = _b(_nombre_empresa(par_min[0])), _b(_nombre_empresa(par_min[1]))
                return (
                    f"Este mapa de calor muestra la correlación de precios de cierre entre {empresas_texto}, calculada sobre la serie diaria completa del periodo analizado. "
                    f"El par con mayor correlación es {nombre_max_1} y {nombre_max_2}, con un coeficiente de {par_max[2]:.2f}, lo que indica que ambas acciones tienden a moverse "
                    f"en la misma dirección; el par menos correlacionado es {nombre_min_1} y {nombre_min_2}, con un coeficiente de {par_min[2]:.2f}, lo que refleja trayectorias "
                    "más independientes entre sí dentro del conjunto analizado."
                )
        return _descripcion_general("la relación de precios entre empresas", "dos compañías reaccionan de forma similar", "otra se comporta de manera diferente")

    if nombre_base == "rendimiento_acumulado":
        if resumen_activos:
            activo_mas_impulso = max(resumen_activos, key=lambda k: resumen_activos[k]["rendimiento_general"])
            activo_menos_impulso = min(resumen_activos, key=lambda k: resumen_activos[k]["rendimiento_general"])
            nombre_impulso = _b(_nombre_empresa(activo_mas_impulso))
            nombre_menos = _b(_nombre_empresa(activo_menos_impulso))
            if activo_mas_impulso == activo_menos_impulso:
                return (
                    f"Este gráfico de rendimiento acumulado representa la ganancia o pérdida acumulada de cada empresa durante el periodo analizado. "
                    f"En este caso, {nombre_impulso} concentra tanto el valor más alto como el más bajo relativo, lo que indica que el análisis se apoya principalmente en su trayectoria dentro de la muestra disponible."
                )
            return (
                f"Este gráfico de rendimiento acumulado representa la ganancia o pérdida acumulada de cada empresa durante el periodo analizado. "
                f"{nombre_impulso} fue la empresa con mayor crecimiento acumulado, mientras que {nombre_menos} registró el rendimiento más bajo, lo que ofrece una lectura clara del peso relativo de cada activo."
            )
        return _descripcion_general("el rendimiento acumulado", "algunas empresas acumulan ganancias más fuertes", "otras mantienen un crecimiento más modesto")

    if nombre_base == "retornos_diarios":
        if resumen_activos:
            activo_mas_volatil = _activo_por_metric(resumen_activos, "volatilidad", "max")
            activo_menos_volatil = _activo_por_metric(resumen_activos, "volatilidad", "min")
            nombre_mas_volatil = _b(_nombre_empresa(activo_mas_volatil))
            nombre_menos_volatil = _b(_nombre_empresa(activo_menos_volatil))
            vol_mas = resumen_activos[activo_mas_volatil]["volatilidad"]
            vol_menos = resumen_activos[activo_menos_volatil]["volatilidad"]
            return (
                f"Este gráfico muestra los retornos diarios —la variación porcentual del precio de un día para otro— de los activos analizados: {empresas_texto}. "
                f"{nombre_mas_volatil} registra los cambios más bruscos de un día a otro, con una volatilidad diaria del {vol_mas:.2f}%, mientras que {nombre_menos_volatil} "
                f"se mueve de forma más contenida, con una volatilidad diaria del {vol_menos:.2f}%."
            )
        return _descripcion_general("los retornos diarios", "un activo muestra cambios más bruscos", "otro permanece más estable")

    if nombre_base == "precios_normalizados":
        if resumen_activos:
            activo_mas_impulso = _activo_por_metric(resumen_activos, "rendimiento_general", "max")
            activo_menos_impulso = _activo_por_metric(resumen_activos, "rendimiento_general", "min")
            nombre_mas_impulso = _b(_nombre_empresa(activo_mas_impulso))
            nombre_menos_impulso = _b(_nombre_empresa(activo_menos_impulso))
            rend_mas = resumen_activos[activo_mas_impulso]["rendimiento_general"]
            rend_menos = resumen_activos[activo_menos_impulso]["rendimiento_general"]
            return (
                f"Este gráfico presenta el precio de cada activo normalizado a una base común (100 al inicio del periodo), para los activos analizados: {empresas_texto}. "
                f"Sobre esta escala comparable, {nombre_mas_impulso} muestra el mayor crecimiento relativo, con un {rend_mas:+.2f}%, mientras que {nombre_menos_impulso} "
                f"registra el desempeño relativo más bajo del grupo, con un {rend_menos:+.2f}%."
            )
        return _descripcion_general("los precios normalizados a una base comparable", "una empresa supera a las demás", "otra sigue un patrón más conservador")

    if nombre_base == "boxplot_precios":
        if resumen_activos:
            activo_mas_volatil = _activo_por_metric(resumen_activos, "volatilidad", "max")
            activo_menos_volatil = _activo_por_metric(resumen_activos, "volatilidad", "min")
            nombre_mas_volatil = _b(_nombre_empresa(activo_mas_volatil))
            nombre_menos_volatil = _b(_nombre_empresa(activo_menos_volatil))
            vol_mas = resumen_activos[activo_mas_volatil]["volatilidad"]
            vol_menos = resumen_activos[activo_menos_volatil]["volatilidad"]
            return (
                f"Este diagrama de cajas compara la distribución de precios de cierre de los activos analizados: {empresas_texto}. "
                f"El tamaño de cada caja refleja qué tan dispersos estuvieron los precios: {nombre_mas_volatil} presenta la mayor volatilidad diaria del grupo, con un {vol_mas:.2f}%, "
                f"mientras que {nombre_menos_volatil} se mantiene como el activo más estable, con una volatilidad diaria del {vol_menos:.2f}%."
            )
        return _descripcion_general("la distribución de precios de cierre", "una empresa presenta mayor dispersión", "otra mantiene precios más estables")

    if nombre_base == "comparacion_volumen":
        if resumen_activos:
            activo_mayor_volumen = max(resumen_activos, key=lambda k: resumen_activos[k].get("volumen_promedio", 0.0))
            activo_menor_volumen = min(resumen_activos, key=lambda k: resumen_activos[k].get("volumen_promedio", 0.0))
            nombre_mayor_vol = _b(_nombre_empresa(activo_mayor_volumen))
            nombre_menor_vol = _b(_nombre_empresa(activo_menor_volumen))
            return (
                f"Este gráfico muestra el volumen operado por empresa para los activos analizados: {empresas_texto}. "
                f"{nombre_mayor_vol} registró la mayor actividad negociada, mientras que {nombre_menor_vol} presentó una liquidez relativa menor. "
                f"Esta comparación ayuda a identificar qué activos concentraron mayor atención del mercado durante el periodo analizado."
            )
        return _descripcion_general("el volumen operado por empresa", "una empresa tiene mayor actividad", "otra muestra menor liquidez relativa")

    if nombre_base == "grafico_pastel":
        if resumen_activos:
            activo_mayor_participacion = max(resumen_activos, key=lambda k: resumen_activos[k].get("close_final", 0.0))
            activo_menor_participacion = min(resumen_activos, key=lambda k: resumen_activos[k].get("close_final", 0.0))
            nombre_mayor = _b(_nombre_empresa(activo_mayor_participacion))
            nombre_menor = _b(_nombre_empresa(activo_menor_participacion))
            return (
                f"Este gráfico muestra la participación relativa del precio final para los activos analizados: {empresas_texto}. "
                f"{nombre_mayor} aporta la porción más grande, mientras que {nombre_menor} representa la más pequeña. "
                f"De esta forma se aprecia el peso de cada empresa según su precio de cierre más reciente."
            )
        return _descripcion_general("la participación relativa del precio final", "una porción es más grande", "otra es más pequeña en comparación")

    if nombre_base == "grafico_velas":
        if resumen_activos:
            activo_mayor_precio = _activo_por_metric(resumen_activos, "precio_maximo", "max")
            activo_menor_precio = _activo_por_metric(resumen_activos, "precio_maximo", "min")
            nombre_mayor_precio = _b(_nombre_empresa(activo_mayor_precio))
            nombre_menor_precio = _b(_nombre_empresa(activo_menor_precio))
            return (
                f"Este gráfico de velas compara apertura, cierre, mínimo y máximo para los activos analizados: {empresas_texto}. "
                f"Según los datos reales, {nombre_mayor_precio} presenta el precio de cierre más alto, mientras que {nombre_menor_precio} muestra el más bajo, lo que facilita visualizar la diferencia de rangos entre compañías."
            )
        return _descripcion_general("la comparación de apertura, cierre, mínimo y máximo", "una empresa muestra rangos amplios", "otra presenta movimientos más cerrados")

    if nombre_base == "grafico_radar":
        if resumen_activos:
            activo_mejor_rend = _activo_por_metric(resumen_activos, "rendimiento_general", "max")
            activo_mayor_vol = _activo_por_metric(resumen_activos, "volumen_promedio", "max")
            nombre_mejor_rend = _b(_nombre_empresa(activo_mejor_rend))
            if activo_mejor_rend == activo_mayor_vol:
                comparativo = f"{nombre_mejor_rend} destaca a la vez por el mayor rendimiento relativo y el mayor volumen promedio negociado, "
            else:
                nombre_mayor_vol = _b(_nombre_empresa(activo_mayor_vol))
                comparativo = f"{nombre_mejor_rend} presenta el mayor rendimiento relativo y {nombre_mayor_vol} el mayor volumen promedio, "
            return (
                f"Este gráfico radar compara rendimiento, volatilidad y volumen para cada empresa analizada en un mismo plano. "
                f"{comparativo}lo que permite contrastar en una sola visualización el desempeño y la liquidez de cada activo."
            )
        return _descripcion_general("el rendimiento, la volatilidad y el volumen en un mismo gráfico", "una empresa destaca en varias métricas", "otra es más equilibrada")

    if nombre_base == "confusion_scikit":
        return (
            "Este gráfico presenta la matriz de confusión de los modelos de clasificación entrenados con Scikit-Learn sobre el conjunto de prueba. "
            "Representa, celda a celda, cuántas predicciones de subida o bajada del precio acertó el modelo y cuántas confundió: la diagonal principal concentra los aciertos, "
            "mientras que las celdas fuera de la diagonal muestran los errores (falsos positivos y falsos negativos). Cuanto más concentrados estén los valores en la diagonal, "
            "más fiable es el modelo para anticipar la dirección del movimiento del precio."
        )

    if nombre_base == "roc_scikit":
        return (
            "Esta curva ROC (Receiver Operating Characteristic) evalúa la capacidad de los modelos de Scikit-Learn para distinguir entre subidas y bajadas del precio en distintos "
            "umbrales de decisión. Representa la relación entre la tasa de verdaderos positivos y la tasa de falsos positivos: una curva más cercana a la esquina superior izquierda, "
            "y por lo tanto un área bajo la curva (AUC) más próxima a 1, indica un modelo con mejor capacidad de discriminación que el simple azar (representado por la diagonal)."
        )

    if nombre_base == "tensorflow_accuracy":
        if resultados_tf and isinstance(resultados_tf, dict) and isinstance(resultados_tf.get("accuracy"), (int, float)):
            return (
                f"Este gráfico muestra la evolución de la exactitud (accuracy) de la red neuronal de TensorFlow/Keras a lo largo de las épocas de entrenamiento. "
                f"Representa qué tan seguido el modelo predice correctamente la dirección del precio a medida que aprende de los datos. "
                f"Al finalizar el entrenamiento, la red alcanzó una exactitud de {resultados_tf['accuracy']:.4f} sobre el conjunto de evaluación, "
                "una cifra que conviene leer junto con la curva de pérdida para descartar sobreajuste."
            )
        return (
            "Este gráfico muestra la evolución de la exactitud (accuracy) de la red neuronal de TensorFlow/Keras a lo largo de las épocas de entrenamiento, "
            "reflejando qué tan seguido el modelo predice correctamente la dirección del precio a medida que aprende de los datos."
        )

    if nombre_base == "tensorflow_loss":
        if resultados_tf and isinstance(resultados_tf, dict) and isinstance(resultados_tf.get("loss"), (int, float)):
            return (
                f"Este gráfico muestra la evolución de la pérdida (loss) de la red neuronal de TensorFlow/Keras durante el entrenamiento. "
                f"Representa el error que comete el modelo en cada época: una curva descendente indica que la red está aprendiendo correctamente, mientras que un repunte "
                f"o una brecha creciente entre entrenamiento y validación señala sobreajuste. La pérdida final registrada fue de {resultados_tf['loss']:.4f}."
            )
        return (
            "Este gráfico muestra la evolución de la pérdida (loss) de la red neuronal de TensorFlow/Keras durante el entrenamiento: una curva descendente indica que el "
            "modelo aprende correctamente, mientras que un repunte sostenido señala sobreajuste."
        )

    if nombre_base == "sentiment_distribution":
        if resumen_nlp and isinstance(resumen_nlp, dict) and resumen_nlp.get("total_noticias"):
            total = resumen_nlp.get("total_noticias", 0)
            positivas = resumen_nlp.get("positive", 0)
            negativas = resumen_nlp.get("negative", 0)
            neutrales = resumen_nlp.get("neutral", 0)
            return (
                f"Este gráfico muestra la distribución del sentimiento detectado por el análisis de NLP sobre {total} noticias financieras relacionadas con {empresas_texto}. "
                f"Representa qué proporción del flujo informativo fue positiva ({positivas}), negativa ({negativas}) o neutral ({neutrales}), lo que ayuda a contextualizar "
                "los movimientos de precio con el tono real de las noticias del periodo."
            )
        return (
            f"Este gráfico muestra la distribución del sentimiento (positivo, negativo o neutral) detectado por el análisis de NLP sobre las noticias financieras relacionadas "
            f"con {empresas_texto}, ayudando a contextualizar los movimientos de precio con el tono de las noticias del periodo."
        )

    if nombre_base == "top_words":
        if resumen_nlp and isinstance(resumen_nlp, dict) and resumen_nlp.get("top_words"):
            palabras = [str(par[0]) for par in resumen_nlp["top_words"][:6]]
            palabras_texto = ", ".join(_b(p) for p in palabras)
            return (
                f"Este gráfico muestra las palabras más frecuentes en las noticias financieras analizadas, entre ellas {palabras_texto}. "
                "Representa los temas que más protagonismo tuvieron en la cobertura informativa del periodo y complementa el análisis de sentimiento con el contexto "
                "temático detrás de esas noticias."
            )
        return (
            "Este gráfico muestra las palabras más frecuentes en las noticias financieras analizadas, representando los temas que más protagonismo tuvieron en la "
            "cobertura informativa del periodo."
        )

    return (
        f"Gráfico generado automáticamente para resumir el comportamiento de los datos financieros analizados de {empresas_texto}. "
        "También ilustra cómo las métricas de los modelos, como la exactitud (accuracy) de TensorFlow/Keras, aportan una medida objetiva de la calidad de la predicción."
    )


# ============================================================
# CONSTRUCCIÓN DEL DOCUMENTO
# ============================================================

def generar_informe_pdf(resumen_ml, resultados_tf, resultados_pt, resumen_nlp, resultados_dir: str, informe_path: str):
    # Ensambla el documento PDF con la portada, la introducción, los gráficos y los resultados técnicos.
    os.makedirs(os.path.dirname(informe_path), exist_ok=True)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(informe_path)))
    data_dir = os.path.join(project_root, "data")
    rangos_fechas = _obtener_rango_fechas(data_dir)
    resumen_activos = _obtener_resumen_activos(data_dir, resultados_dir)

    fechas_analizadas = []
    for ticker, (inicio, fin) in rangos_fechas.items():
        fechas_analizadas.append(f"{ticker}: {inicio} a {fin}")

    activos_analizados = _obtener_activos_analizados(rangos_fechas, resumen_activos)
    empresas_analizadas = _formatear_tickers(activos_analizados)
    matriz_correlacion = _calcular_matriz_correlacion(resultados_dir)

    directorio_assets = os.path.join(os.path.dirname(os.path.abspath(informe_path)), "assets")
    imagen_portada = _generar_imagen_portada(resultados_dir, os.path.join(directorio_assets, "caratula_hero.png"))

    if fechas_analizadas:
        rango_global_inicio = min(rangos_fechas.values(), key=lambda x: datetime.strptime(x[0], "%d/%m/%Y"))[0]
        rango_global_fin = max(rangos_fechas.values(), key=lambda x: datetime.strptime(x[1], "%d/%m/%Y"))[1]
        rango_texto = f"{rango_global_inicio} a {rango_global_fin}"
    else:
        rango_texto = "el periodo disponible en los archivos de datos"

    doc = SimpleDocTemplate(
        informe_path,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm,
        title="Informe Técnico — Análisis de Tendencias Financieras con IA",
        author="Sistema de análisis financiero automatizado",
        subject="Predicción de tendencias del mercado financiero con Machine Learning y Deep Learning",
    )
    base = getSampleStyleSheet()

    # --- Estilos de la carátula (paleta azul marino / celeste / dorado, propia de la portada) ---
    estilo_titulo_portada = ParagraphStyle(
        "TituloPortada", parent=base["Title"], fontName="Helvetica-Bold",
        fontSize=30, leading=34, textColor=COLOR_PORTADA_TEXTO, alignment=TA_CENTER,
    )
    estilo_subtitulo_portada = ParagraphStyle(
        "SubtituloPortada", parent=base["Heading2"], fontName="Helvetica-Bold",
        fontSize=15, leading=19, textColor=COLOR_PORTADA_DORADO, alignment=TA_CENTER,
    )
    estilo_meta_portada = ParagraphStyle(
        "MetaPortada", parent=base["BodyText"], fontName="Helvetica",
        fontSize=11.5, leading=17, textColor=COLOR_PORTADA_TEXTO_TENUE, alignment=TA_CENTER,
    )
    estilo_h1 = ParagraphStyle(
        "Heading1Cafe", parent=base["Heading1"], fontName="Helvetica-Bold",
        fontSize=19, leading=22, textColor=COLOR_CAFE_OSCURO, spaceAfter=4,
    )
    estilo_banda_grafico = ParagraphStyle(
        "BandaGrafico", fontName="Helvetica-Bold", fontSize=13.5, leading=16, textColor=COLOR_CREMA,
    )
    estilo_body = ParagraphStyle(
        "BodyCafe", parent=base["BodyText"], fontName="Helvetica",
        fontSize=10.5, leading=15.5, textColor=COLOR_CAFE_OSCURO,
    )
    estilo_cita = ParagraphStyle(
        "Cita", fontName="Helvetica-Oblique", fontSize=11.5, leading=16, textColor=COLOR_CAFE_OSCURO,
    )
    estilo_panel_label = ParagraphStyle(
        "PanelLabel", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=COLOR_CAFE,
    )
    estilo_panel_valor = ParagraphStyle(
        "PanelValor", fontName="Helvetica", fontSize=10, leading=13, textColor=COLOR_CAFE_OSCURO,
    )
    estilo_ranking_titulo = ParagraphStyle(
        "RankingTitulo", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=COLOR_AMARILLO_OSCURO, spaceAfter=3,
    )
    estilo_ranking_pos = ParagraphStyle(
        "RankingPos", fontName="Helvetica-Bold", fontSize=9.5, leading=12, textColor=COLOR_VERDE,
    )
    estilo_ranking_empresa = ParagraphStyle(
        "RankingEmpresa", fontName="Helvetica-Bold", fontSize=9.5, leading=12, textColor=COLOR_CAFE_OSCURO,
    )
    estilo_ranking_valor = ParagraphStyle(
        "RankingValor", fontName="Helvetica", fontSize=9.5, leading=12, textColor=COLOR_CAFE,
    )
    estilo_subseccion = ParagraphStyle(
        "Subseccion", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=COLOR_VERDE,
    )

    story = []

    # --- Portada ---
    story.append(Spacer(1, 6.5 * cm))
    story.append(Paragraph("INFORME TÉCNICO", estilo_titulo_portada))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("Análisis de Tendencias Financieras con Inteligencia Artificial", estilo_subtitulo_portada))
    story.append(Spacer(1, 1.3 * cm))
    story.append(_regla(COLOR_PORTADA_DORADO, alto=0.06 * cm, ancho=8 * cm))
    story.append(Spacer(1, 1.3 * cm))
    story.append(Paragraph("Tema: Predicción de tendencias del mercado financiero", estilo_meta_portada))
    story.append(Spacer(1, 0.25 * cm))
    story.append(Paragraph("Autor: Sistema de análisis financiero automatizado", estilo_meta_portada))
    story.append(Spacer(1, 0.25 * cm))
    story.append(Paragraph(f"Fecha de generación: {datetime.now().strftime('%d/%m/%Y')}", estilo_meta_portada))
    story.append(PageBreak())

    # --- Introducción ---
    activos_para_introduccion = empresas_analizadas or "las empresas analizadas"
    if activos_para_introduccion and activos_para_introduccion != "las empresas analizadas":
        activos_para_introduccion = f"las siguientes empresas: {activos_para_introduccion}"

    story.append(Paragraph("1. Introducción", estilo_h1))
    story.append(_regla(COLOR_VERDE_CLARO))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        f"Este informe analiza el comportamiento histórico de {activos_para_introduccion} entre {rango_texto}, "
        f"a partir de las series de precios de cierre, volúmenes y métricas de rendimiento disponibles para cada activo. "
        f"Esta información permite reconstruir la evolución del mercado y comparar el comportamiento de las empresas con mayor precisión.",
        estilo_body,
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "Los gráficos presentados a continuación muestran distintas perspectivas del mismo conjunto de datos: la tendencia de precios, "
        "la relación entre volumen y precio, la comparación entre empresas, la correlación entre series y el rendimiento acumulado. "
        "Esta combinación facilita identificar qué empresa tuvo mayor impacto en el periodo y complementa la lectura con métricas de los modelos "
        "entrenados, como la exactitud (accuracy) de TensorFlow/Keras, que reflejan la calidad de la predicción.",
        estilo_body,
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "El informe incorpora de forma automática las empresas detectadas en la carpeta de datos: si se agregan nuevas compañías en formato CSV, "
        "estas se incluirán también en el análisis y en los gráficos generados.",
        estilo_body,
    ))
    story.append(Spacer(1, 0.5 * cm))

    story.append(_panel_resumen(
        [
            ("Empresas analizadas", empresas_analizadas or "No especificado"),
            ("Periodo cubierto", rango_texto),
            ("Modelos aplicados", "Scikit-Learn, TensorFlow/Keras, PyTorch y análisis NLP de noticias"),
        ],
        estilo_panel_label,
        estilo_panel_valor,
    ))
    story.append(PageBreak())

    # --- Metodología ---
    story.append(Paragraph("2. Metodología del Análisis", estilo_h1))
    story.append(_regla(COLOR_VERDE_CLARO))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        "El desarrollo del análisis siguió cinco etapas secuenciales, cada una implementada como un módulo "
        "independiente del sistema para poder reproducir o actualizar el informe cuando se agregan nuevos datos.",
        estilo_body,
    ))
    story.append(Spacer(1, 0.4 * cm))

    etapas_metodologia = [
        (
            "Recolección y preprocesamiento de datos",
            "Se descargó el historial de precios de cada activo (apertura, cierre, máximo, mínimo y volumen) "
            "con la librería yfinance, una herramienta que se conecta automáticamente a Yahoo Finance y trae "
            "estos datos día por día. Toda la información se unificó en una única tabla con Pandas —el "
            "equivalente a una hoja de cálculo gigante manejada por código— y se limpió: se eliminaron filas "
            "duplicadas o incompletas, se convirtieron los precios a formato numérico y se calcularon columnas "
            "adicionales a partir de la fecha (año, mes, día de la semana). Por último se descartaron valores "
            "atípicos de precio mediante el puntaje Z (z-score) calculado con SciPy, una medida que detecta "
            "datos que se alejan demasiado de lo normal; por ejemplo, si casi todas las personas de un grupo "
            "miden entre 1.50 y 1.90 metros, un registro de \"15 metros\" salta a la vista como un error y se "
            "descarta para no distorsionar el análisis.",
        ),
        (
            "Ingeniería de características",
            "A partir de la serie de precios se calcularon indicadores técnicos con NumPy y Pandas: señales "
            "adicionales que describen mejor el comportamiento de cada acción, de forma parecida a como un "
            "médico no solo mira si el paciente está vivo, sino que también toma su temperatura y su presión. "
            "Entre ellos: los retornos a 1, 2, 3 y 5 días (cuánto subió o bajó el precio frente a esos días "
            "anteriores); las medias móviles y exponenciales de 5/10/20 periodos (un promedio reciente que "
            "suaviza los saltos diarios y deja ver mejor la tendencia de fondo); el Índice de Fuerza Relativa "
            "(RSI), que funciona como un velocímetro que avisa si el precio subió o bajó demasiado rápido; el "
            "MACD, que compara el impulso de corto y de largo plazo; las Bandas de Bollinger, un rango \"normal\" "
            "de movimiento alrededor del precio; la volatilidad reciente; y variables cíclicas de estacionalidad, "
            "que capturan patrones ligados al día de la semana o al mes. La variable objetivo —lo que el sistema "
            "aprende a predecir— se definió como 1 si el precio de cierre sube al día siguiente y 0 si baja.",
        ),
        (
            "Modelado predictivo (clasificación)",
            "Con Scikit-learn se entrenaron y compararon cinco clasificadores —sistemas que aprenden de "
            "ejemplos pasados para conjeturar si el precio subirá o bajará, de forma similar a un meteorólogo "
            "que, tras años de observar el clima, se vuelve bueno prediciendo si lloverá mañana—: Regresión "
            "Logística, Árbol de Decisión, Random Forest, K-Vecinos Cercanos y Gradient Boosting. Se evaluaron "
            "con validación cruzada de 5 particiones, es decir, se puso a prueba cada modelo cinco veces con "
            "distintos tramos de datos para confirmar que los buenos resultados no fueran obra del azar. En "
            "paralelo se entrenó una red neuronal densa con TensorFlow/Keras —una técnica de aprendizaje "
            "profundo inspirada de forma muy libre en el funcionamiento de las neuronas— con regularización L2, "
            "BatchNormalization, Dropout, ponderación de clases y detención temprana: mecanismos que evitan que "
            "la red \"memorice\" los datos pasados en vez de aprender un patrón real, algo así como la diferencia "
            "entre un estudiante que memoriza respuestas de exámenes anteriores y otro que realmente entiende "
            "la materia. También se entrenó otra red neuronal densa implementada manualmente con PyTorch. En "
            "todos los casos la partición entrenamiento/prueba respeta el orden cronológico de las fechas "
            "—el conjunto de prueba es siempre el tramo más reciente, como estudiar con el libro y rendir el "
            "examen con preguntas nuevas— para evitar que el modelo se evalúe con información que se filtró "
            "del futuro.",
        ),
        (
            "Análisis de lenguaje natural (NLP)",
            "Se recopilaron titulares y descripciones de noticias financieras vía RSS —una especie de "
            "suscripción automática a las noticias apenas se publican— desde Yahoo Finance, Reuters y "
            "MarketWatch. El texto se limpió, se tokenizó (se dividió en palabras individuales) y se lematizó "
            "con NLTK, es decir, se redujo cada palabra a su forma base (por ejemplo, \"subiendo\", \"subió\" y "
            "\"sube\" se tratan como una sola idea: \"subir\"), eliminando además palabras vacías (stop words) "
            "como \"el\" o \"de\" que no aportan información. Luego se calculó el sentimiento de cada noticia "
            "(positivo, negativo o neutral) con el analizador léxico VADER, que funciona como un lector "
            "automático capaz de juzgar en segundos si miles de titulares suenan optimistas o pesimistas, algo "
            "que a una persona le tomaría muchísimo tiempo hacer a mano, además de calcular la frecuencia de "
            "las palabras más mencionadas.",
        ),
        (
            "Evaluación y visualización",
            "Cada modelo se evaluó con cuatro medidas: exactitud (qué porcentaje de predicciones acertó en "
            "total), precisión (de las veces que el modelo dijo \"va a subir\", cuántas acertó realmente), "
            "sensibilidad o recall (de todas las subidas reales que ocurrieron, cuántas logró detectar) y F1 "
            "(un balance entre precisión y sensibilidad). Los modelos de Scikit-learn se compararon además con "
            "curvas ROC y matriz de confusión, herramientas que muestran de forma ordenada los aciertos y el "
            "tipo de error cometido cuando el modelo falló. Con Matplotlib y Seaborn se generaron las "
            "visualizaciones exploratorias y comparativas —tendencias, histogramas, dispersión, correlación, "
            "rendimiento acumulado, volatilidad y volumen— que se presentan en la siguiente sección.",
        ),
    ]

    for indice, (titulo_etapa, texto_etapa) in enumerate(etapas_metodologia, start=1):
        story.append(Paragraph(f"2.{indice} {titulo_etapa}", estilo_subseccion))
        story.append(Spacer(1, 0.12 * cm))
        story.append(Paragraph(texto_etapa, estilo_body))
        story.append(Spacer(1, 0.35 * cm))

    story.append(PageBreak())

    # --- Gráficos ---
    graficos = []
    for nombre_archivo in sorted(os.listdir(resultados_dir)):
        if not nombre_archivo.lower().endswith(".png"):
            continue
        ruta = os.path.join(resultados_dir, nombre_archivo)
        titulo = _titulo_grafico(nombre_archivo)
        descripcion = _crear_descripcion_grafico(
            nombre_archivo, rangos_fechas, resumen_activos,
            resultados_tf=resultados_tf, resultados_pt=resultados_pt, resumen_nlp=resumen_nlp,
            matriz_correlacion=matriz_correlacion,
        )
        graficos.append((titulo, descripcion, ruta, nombre_archivo))

    if graficos:
        story.append(Paragraph("3. Gráficos Generados", estilo_h1))
        story.append(_regla(COLOR_VERDE_CLARO))
        story.append(Spacer(1, 0.4 * cm))
        story.append(Paragraph(
            f"Se incluyen a continuación los {len(graficos)} gráficos generados durante el análisis. Cada uno se presenta con su título, "
            "la visualización correspondiente y una interpretación redactada a partir de los datos reales que la originan; en los gráficos que "
            "comparan varias empresas se agrega además un ranking con el 1º, 2º, 3º y 4º lugar según la métrica del gráfico.",
            estilo_body,
        ))
        story.append(PageBreak())

        for index, (titulo, descripcion, ruta, nombre_archivo) in enumerate(graficos, start=1):
            story.append(_banda_titulo(titulo, estilo_banda_grafico))
            story.append(Spacer(1, 0.3 * cm))
            story.append(Image(ruta, width=ANCHO_CONTENIDO, height=14.6 * cm))
            story.append(Spacer(1, 0.3 * cm))
            story.append(Paragraph(descripcion, estilo_body))

            ranking = _ranking_para_grafico(nombre_archivo, resumen_activos)
            if ranking:
                titulo_ranking, filas_ranking = ranking
                story.append(Spacer(1, 0.3 * cm))
                story.append(Paragraph(titulo_ranking, estilo_ranking_titulo))
                story.append(_tabla_ranking(filas_ranking, estilo_ranking_pos, estilo_ranking_empresa, estilo_ranking_valor))

            if index < len(graficos):
                story.append(PageBreak())
    else:
        story.append(Paragraph("No se encontraron gráficos disponibles para mostrar en este informe.", estilo_body))

    story.append(PageBreak())

    # --- Resultados técnicos ---
    story.append(Paragraph("4. Resultados Técnicos y Métricas de los Modelos", estilo_h1))
    story.append(_regla(COLOR_VERDE_CLARO))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("Resumen de las métricas obtenidas por los modelos entrenados y por el análisis de noticias financieras.", estilo_body))
    story.append(Spacer(1, 0.4 * cm))

    # resumen_ml puede llegar como DataFrame vacío si no se entrenaron modelos.
    if isinstance(resumen_ml, pd.DataFrame) and not resumen_ml.empty:
        tabla_datos = [resumen_ml.columns.tolist()] + resumen_ml.round(4).values.tolist()
        tabla = Table(tabla_datos, hAlign="LEFT", colWidths=None)
        tabla.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), COLOR_CAFE_OSCURO),
            ("TEXTCOLOR", (0, 0), (-1, 0), COLOR_CREMA),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_VERDE_FONDO]),
            ("GRID", (0, 0), (-1, -1), 0.4, COLOR_CAFE_CLARO),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(tabla)
    else:
        story.append(Paragraph("No hay resultados de machine learning disponibles para mostrar.", estilo_body))

    story.append(Spacer(1, 0.4 * cm))

    # resultados_tf puede llegar vacío si el entrenamiento de TensorFlow no se ejecutó.
    if resultados_tf and isinstance(resultados_tf, dict):
        tf_accuracy = resultados_tf.get('accuracy', 'N/A')
        tf_loss = resultados_tf.get('loss', 'N/A')
        tf_text = f"TensorFlow — exactitud (accuracy) = {tf_accuracy:.4f}, pérdida (loss) = {tf_loss:.4f}" if isinstance(tf_accuracy, (int, float)) else "TensorFlow: datos no disponibles"
    else:
        tf_text = "TensorFlow: datos no disponibles"

    if resultados_pt and isinstance(resultados_pt, dict):
        pt_accuracy = resultados_pt.get('accuracy', 'N/A')
        pt_precision = resultados_pt.get('precision', 'N/A')
        pt_recall = resultados_pt.get('recall', 'N/A')
        pt_f1 = resultados_pt.get('f1', 'N/A')
        if isinstance(pt_accuracy, (int, float)):
            pt_text = f"PyTorch — exactitud = {pt_accuracy:.4f}, precisión = {pt_precision:.4f}, sensibilidad (recall) = {pt_recall:.4f}, F1 = {pt_f1:.4f}"
        else:
            pt_text = "PyTorch: datos no disponibles"
    else:
        pt_text = "PyTorch: datos no disponibles"

    if resumen_nlp and isinstance(resumen_nlp, dict):
        total_noticias = resumen_nlp.get('total_noticias', 0)
        positive = resumen_nlp.get('positive', 0)
        negative = resumen_nlp.get('negative', 0)
        neutral = resumen_nlp.get('neutral', 0)
        nlp_text = f"Análisis NLP — se procesaron {total_noticias} noticias financieras: {positive} positivas, {negative} negativas y {neutral} neutrales."
    else:
        nlp_text = "Análisis NLP: datos no disponibles."

    for texto in (f"Deep Learning — {tf_text}; {pt_text}.", nlp_text):
        story.append(Paragraph(f'<font color="{HEX_VERDE}">●</font>&nbsp;&nbsp;{texto}', estilo_body))
        story.append(Spacer(1, 0.15 * cm))

    story.append(Spacer(1, 0.4 * cm))
    story.append(_cita_destacada(
        f"<b>Nota metodológica:</b> estas métricas se obtuvieron sobre un conjunto de datos estático, descargado una sola vez y sin "
        f"actualizarse en tiempo real: cubre exclusivamente el periodo {rango_texto}. Los modelos se entrenaron y evaluaron únicamente "
        "sobre esa ventana histórica fija, por lo que valores cercanos al 50% de exactitud reflejan el comportamiento del mercado durante "
        "ese periodo concreto, no una medición en vivo. Para mantener el informe vigente es necesario volver a descargar datos más "
        "recientes y reentrenar los modelos; hasta entonces, estos resultados no se actualizan por sí solos.",
        estilo_cita,
    ))

    story.append(PageBreak())

    # --- Conclusión ---
    story.append(Paragraph("5. Conclusión y Recomendaciones", estilo_h1))
    story.append(_regla(COLOR_VERDE_CLARO))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(
        "La combinación de datos históricos, análisis de noticias y modelos de predicción ofrece una visión integral del comportamiento del "
        "mercado financiero durante el periodo analizado. En conjunto, estos resultados permiten detectar patrones relevantes y respaldar "
        "decisiones de inversión con mayor fundamento técnico.",
        estilo_body,
    ))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "Se recomienda invertir con criterio, validar siempre los datos disponibles y complementar el análisis automático con el juicio de un "
        "profesional, ya que ningún modelo sustituye por completo la evaluación humana ante escenarios de mercado inciertos.",
        estilo_body,
    ))
    story.append(Spacer(1, 0.5 * cm))
    story.append(_cita_destacada("“La información clara es el primer paso para tomar decisiones inteligentes.”", estilo_cita))

    def _onFirstPage(canvas_obj, doc_obj):
        _dibujar_portada(
            canvas_obj, doc_obj, imagen_portada=imagen_portada,
            tickers=activos_analizados, directorio_assets=directorio_assets,
        )

    doc.build(story, onFirstPage=_onFirstPage, onLaterPages=_dibujar_pagina)
