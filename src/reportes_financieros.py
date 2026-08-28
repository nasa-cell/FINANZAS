"""Descarga reportes financieros oficiales (10-K) desde SEC EDGAR y extrae texto relevante.

Este módulo complementa el análisis de noticias de nlp.py con una fuente distinta: el
reporte anual (10-K) que cada empresa presenta ante la SEC. De ese documento se extraen
oraciones relacionadas con ingresos, riesgos, crecimiento y rentabilidad, agrupadas por
categoría temática mediante coincidencia de palabras clave.
"""

import json
import os
import re
import time
import urllib.request

from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator

# La SEC exige identificar quién hace las peticiones (nombre de la app + contacto) en el
# User-Agent; sin esto puede rechazar las solicitudes. Reemplazar por un contacto real.
USER_AGENT = "ProyectoFinanzasAcademico contacto@ejemplo.com"

# CIK (identificador de empresa en EDGAR) de los tickers que analiza el proyecto.
CIK_POR_TICKER = {
    "AAPL": "0000320193",
    "MSFT": "0000789019",
    "TSLA": "0001318605",
    "AMZN": "0001018724",
    "GOOGL": "0001652044",
    "NVDA": "0001045810",
    "META": "0001326801",
    "NFLX": "0001065280",
}

# Palabras clave (en inglés, idioma de los filings) que definen cada categoría temática.
PALABRAS_CLAVE = {
    "ingresos": ["revenue", "net sales", "total revenue"],
    "riesgos": ["risk", "uncertain", "adverse"],
    "crecimiento": ["growth", "increase", "expand"],
    "rentabilidad": ["margin", "profit", "income"],
}


def _peticion_json(url: str) -> dict:
    """Descarga y decodifica un endpoint JSON de SEC EDGAR."""
    solicitud = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(solicitud, timeout=20) as respuesta:
        return json.load(respuesta)


def _obtener_url_ultimo_10k(cik: str):
    """Consulta el historial de filings de la empresa y devuelve la URL de su 10-K más reciente."""
    datos = _peticion_json(f"https://data.sec.gov/submissions/CIK{cik}.json")
    formularios = datos["filings"]["recent"]
    for indice, tipo in enumerate(formularios["form"]):
        if tipo == "10-K":
            accession = formularios["accessionNumber"][indice].replace("-", "")
            documento = formularios["primaryDocument"][indice]
            return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession}/{documento}"
    return None


def _descargar_texto_filing(url: str) -> str:
    """Descarga el HTML del filing y lo convierte a texto plano, sin scripts ni estilos."""
    solicitud = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(solicitud, timeout=30) as respuesta:
        html = respuesta.read()

    sopa = BeautifulSoup(html, "html.parser")
    for etiqueta in sopa(["script", "style"]):
        etiqueta.decompose()

    texto = sopa.get_text(separator=" ")
    return re.sub(r"\s+", " ", texto).strip()


#  Frases de la portada legal del filing (casillas "Yes/No", tipo de registrante, etc.) que
# coinciden con las palabras clave por accidente pero no aportan información del negocio.
_RUIDO_PORTADA = re.compile(
    r"indicate by check mark|large accelerated filer|emerging growth company|"
    r"☒|☐|check mark whether",
    re.IGNORECASE,
)


def _traducir(oracion: str, intentos: int = 3):
    """Traduce una oración al español con Google Translate (vía deep-translator).

    El filing original está en inglés (así lo exige la SEC); esto solo produce una traducción
    de apoyo para lectura. El servicio gratuito de traducción falla de forma intermitente bajo
    ráfagas de peticiones seguidas, así que se reintenta con una pausa creciente; si aun así
    falla, se devuelve None y la interfaz muestra el texto original en inglés.
    """
    for intento in range(intentos):
        try:
            resultado = GoogleTranslator(source="en", target="es").translate(oracion)
            time.sleep(0.4)  # Espaciado cortés entre peticiones al servicio de traducción.
            return resultado
        except Exception:
            time.sleep(1.5 * (intento + 1))
    return None


def _extraer_oraciones_relevantes(texto: str, max_por_categoria: int = 3) -> dict:
    """Divide el texto en oraciones, selecciona por categoría las relevantes y las traduce.

    Se descartan oraciones muy cortas o muy largas (probablemente encabezados, índices o
    tablas mal segmentadas), con pocas palabras, o que son ruido de la portada legal (las
    casillas "Yes/No" del filing), para quedarnos con frases de negocio con sentido propio.
    Cada oración se conserva en su idioma original (inglés) junto con su traducción al español.
    """
    oraciones = re.split(r"(?<=[.!?])\s+", texto)
    oraciones = [
        oracion.strip()
        for oracion in oraciones
        if 60 <= len(oracion.strip()) <= 400
        and len(oracion.split()) >= 8
        and not _RUIDO_PORTADA.search(oracion)
    ]

    relevantes = {}
    for categoria, palabras in PALABRAS_CLAVE.items():
        patron = re.compile("|".join(palabras), re.IGNORECASE)
        encontradas = [oracion for oracion in oraciones if patron.search(oracion)]
        relevantes[categoria] = [
            {"original": oracion, "traduccion": _traducir(oracion)}
            for oracion in encontradas[:max_por_categoria]
        ]

    return relevantes


def analizar_reportes_financieros(tickers, resultados_dir: str) -> dict:
    """Descarga el 10-K más reciente de cada ticker y guarda las oraciones relevantes extraídas."""
    resumen = {}

    for ticker in tickers:
        cik = CIK_POR_TICKER.get(ticker)
        if not cik:
            resumen[ticker] = {"error": "Ticker sin CIK registrado para SEC EDGAR."}
            continue

        try:
            url_filing = _obtener_url_ultimo_10k(cik)
            if not url_filing:
                resumen[ticker] = {"error": "No se encontró un 10-K reciente."}
                continue

            time.sleep(0.3)  # Espaciado cortés entre peticiones a la API de SEC EDGAR.
            texto = _descargar_texto_filing(url_filing)

            resumen[ticker] = {
                "url_filing": url_filing,
                "oraciones_relevantes": _extraer_oraciones_relevantes(texto),
            }
        except Exception as exc:
            resumen[ticker] = {"error": str(exc)}

        time.sleep(0.3)

    os.makedirs(resultados_dir, exist_ok=True)
    with open(os.path.join(resultados_dir, "reportes_financieros.json"), "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=2, ensure_ascii=False)

    return resumen
