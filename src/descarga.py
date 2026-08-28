"""Funciones para descargar datos históricos de mercado desde Yahoo Finance.

Este módulo gestiona la descarga de series temporales financieras y escribe los archivos CSV
correspondientes a cada ticker en la carpeta de datos.
"""

import os
import time
from datetime import datetime

import requests
import yfinance as yf


def _obtener_sesion_yahoo():
    # Crea una sesión HTTP con cabeceras simulando un navegador.
    # Esto ayuda a evitar bloqueos de sitios que comprueban el user agent.
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
        "Connection": "keep-alive",
    })
    return session


def _prime_session(ticker: str, session: requests.Session):
    # Realiza una petición inicial a la página del ticker para preparar la sesión.
    # Puede ser útil si Yahoo Finance requiere cookies o una sesión previa.
    url = f"https://finance.yahoo.com/quote/{ticker}"
    respuesta = session.get(url, timeout=20)
    respuesta.raise_for_status()
    return respuesta.text


def descargar_datos(tickers, periodo="5y", intervalo="1d", destino="data"):
    """Descarga datos históricos de Yahoo Finance y guarda un CSV por ticker."""
    # Asegura que exista la carpeta de destino antes de escribir archivos.
    os.makedirs(destino, exist_ok=True)
    fecha_final = datetime.now().strftime("%Y-%m-%d")

    for ticker in tickers:
        # Itera sobre cada ticker y descarga su historial de precios.
        ruta_csv = os.path.join(destino, f"{ticker}.csv")
        print(f"  Descargando {ticker} hasta {fecha_final}...")

        try:
            fuente = yf.Ticker(ticker)
            df = fuente.history(period=periodo, interval=intervalo, auto_adjust=True, prepost=False)
            if df.empty:
                raise ValueError(f"No se encontró data para {ticker}.")
            df.index.name = "Date"
            df.reset_index(inplace=True)
            df.to_csv(ruta_csv, index=False)
            print(f"  Guardado en {ruta_csv}")
        except Exception as exc:
            print(f"  Advertencia: no se descargaron datos para {ticker}. Error: {exc}")
            continue

    print("Descarga de datos completada.")
