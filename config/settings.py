"""
Configuración centralizada del proyecto de predicción financiera.
Define rutas, parámetros y valores por defecto.
"""

import os
from pathlib import Path

# Rutas del proyecto
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
MODELOS_DIR = PROJECT_ROOT / "modelos"
RESULTADOS_DIR = PROJECT_ROOT / "resultados"
INFORMES_DIR = PROJECT_ROOT / "informes"
LOGS_DIR = PROJECT_ROOT / "logs"
CACHE_DIR = LOGS_DIR / "cache"
STATIC_DIR = PROJECT_ROOT / "static"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
UTILS_DIR = PROJECT_ROOT / "utils"

# Asegurar que existan las carpetas
for directory in [DATA_DIR, MODELOS_DIR, RESULTADOS_DIR, INFORMES_DIR, LOGS_DIR, CACHE_DIR, STATIC_DIR, TEMPLATES_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Configuración de tickers
TICKERS_PREDETERMINADOS = ["AAPL", "MSFT", "TSLA", "AMZN", "GOOGL", "NVDA", "META", "NFLX"]
PERÍODO_DESCARGA = "5y"  # 5 años de datos históricos

# Configuración de modelos ML
TAMAÑO_TEST = 0.2
SEMILLA_RANDOM = 42
VENTANA_TIEMPO = 30  # días para características técnicas

# Configuración del servidor Flask
FLASK_HOST = "127.0.0.1"
FLASK_PORT = 5000
FLASK_DEBUG = False

# Configuración de PDF
AUTOR_PDF = "Sistema de Predicción Financiera Pro"
TITULO_PDF = "Análisis y Predicción de Tendencias del Mercado Financiero"
FONTSIZE_TITULO = 24
FONTSIZE_ENCABEZADO = 14
FONTSIZE_NORMAL = 10

# Colores del diseño web (Paleta moderna azul-violeta)
COLORES_DISEÑO = {
    "primario": "#0f172a",      # Azul profundo
    "secundario": "#1e293b",    # Azul oscuro
    "acento": "#0ea5e9",        # Cian brillante
    "éxito": "#10b981",         # Verde
    "advertencia": "#f59e0b",   # Ámbar
    "error": "#ef4444",         # Rojo
    "info": "#d946ef",          # Púrpura
}

# Configuración de visualizaciones
FIGSIZE_GRÁFICO = (14, 6)
DPI_GRÁFICO = 100
ESTILO_PLOT = "seaborn-v0_8-darkgrid"

# Configuración de logs
NIVEL_LOG = "INFO"
FORMATO_LOG = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
