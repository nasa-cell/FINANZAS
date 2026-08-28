"""Carga, preprocesa y genera estadísticas para los datos financieros.

Este módulo unifica los CSV de datos, limpia registros erróneos, crea características normalizadas
y guarda estadísticas descriptivas usadas por el resto del pipeline.
"""

import os
from typing import List
import numpy as np
import pandas as pd
from scipy import stats


def cargar_datos(data_dir: str) -> pd.DataFrame:
    """Carga todos los CSV de datos de la carpeta especificada en un DataFrame unificado."""
    archivos = [f for f in os.listdir(data_dir) if f.endswith(".csv") and "noticias" not in f]
    lista = []

    for archivo in archivos:
        # Lee cada archivo CSV y agrega la columna Ticker con el nombre del archivo.
        ruta = os.path.join(data_dir, archivo)
        df = pd.read_csv(ruta)
        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce", utc=True)
            df["Date"] = df["Date"].dt.tz_convert(None)
        df["Ticker"] = os.path.splitext(archivo)[0]
        df = df.sort_values(by="Date").reset_index(drop=True)
        lista.append(df)

    if not lista:
        raise FileNotFoundError(f"No se encontraron archivos CSV en {data_dir}")

    panel = pd.concat(lista, ignore_index=True)
    return panel


def preprocesar_datos(panel: pd.DataFrame, resultados_dir: str) -> pd.DataFrame:
    df = panel.copy()
    numeric_cols = [c for c in df.columns if c not in ["Date", "Ticker"]]

    # Limpieza básica: elimina duplicados y filas incompletas.
    df.drop_duplicates(inplace=True)
    df.dropna(inplace=True)

    for columna in numeric_cols:
        # Convierte cada columna numérica a tipo numérico, forzando valores erróneos a NaN.
        df[columna] = pd.to_numeric(df[columna], errors="coerce")

    # Descarta filas que quedaron con datos faltantes tras la conversión.
    df.dropna(inplace=True)

    # Agrega características temporales básicas que pueden ser útiles en modelos.
    df["year"] = df["Date"].dt.year
    df["month"] = df["Date"].dt.month
    df["day_of_week"] = df["Date"].dt.dayofweek

    if "Close" in df.columns:
        # Calcula un z-score de los precios de cierre para eliminar outliers extremos.
        df["zscore_close"] = df.groupby("Ticker")["Close"].transform(lambda x: np.abs(stats.zscore(x.fillna(x.mean()))))
        df = df[df["zscore_close"] <= 3].copy()
    else:
        df["zscore_close"] = 0.0

    for columna in numeric_cols:
        min_val = df[columna].min()
        max_val = df[columna].max()
        if min_val == max_val:
            df[f"norm_{columna}"] = 0.0
        else:
            # Normaliza la columna entre 0 y 1 para facilitar comparaciones.
            df[f"norm_{columna}"] = (df[columna] - min_val) / (max_val - min_val)

        std = df[columna].std()
        if std == 0 or np.isnan(std):
            df[f"std_{columna}"] = 0.0
        else:
            # Calcula el puntaje z estándar para cada valor.
            df[f"std_{columna}"] = (df[columna] - df[columna].mean()) / std

    os.makedirs(resultados_dir, exist_ok=True)
    df.to_csv(os.path.join(resultados_dir, "datos_preprocesados.csv"), index=False)
    return df


def generar_estadisticas(df: pd.DataFrame, resultados_dir: str) -> pd.DataFrame:
    """Calcula y guarda estadísticas descriptivas de las variables numéricas."""
    # Calcula métricas básicas para cada variable numérica del dataset.
    numeric_cols = [col for col in df.columns if df[col].dtype.kind in "fiu" and not col.startswith(("norm_", "std_", "zscore_"))]
    estadisticas = pd.DataFrame(
        {
            "media": df[numeric_cols].mean(),
            "mediana": df[numeric_cols].median(),
            "moda": df[numeric_cols].mode().iloc[0],
            "desviacion_std": df[numeric_cols].std(),
            "minimo": df[numeric_cols].min(),
            "maximo": df[numeric_cols].max(),
        }
    )

    os.makedirs(resultados_dir, exist_ok=True)
    estadisticas.to_csv(os.path.join(resultados_dir, "estadisticas.csv"))
    with open(os.path.join(resultados_dir, "estadisticas.txt"), "w", encoding="utf-8") as f:
        f.write(estadisticas.to_string())

    return estadisticas


def _rsi(cierre: pd.Series, ventana: int = 14) -> pd.Series:
    """Calcula el Índice de Fuerza Relativa (RSI) de una serie de precios de cierre."""
    delta = cierre.diff()
    ganancia = delta.clip(lower=0)
    perdida = -delta.clip(upper=0)
    avg_ganancia = ganancia.rolling(window=ventana, min_periods=ventana).mean()
    avg_perdida = perdida.rolling(window=ventana, min_periods=ventana).mean()
    rs = avg_ganancia / avg_perdida.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50.0)


def crear_caracteristicas_modelo(df: pd.DataFrame, umbral_movimiento: float = 0.0):
    dataset = df.copy()
    dataset = dataset.sort_values(["Ticker", "Date"]).reset_index(drop=True)
    grupo_close = dataset.groupby("Ticker")["Close"]

    # --- Retornos a distintos horizontes ---
    dataset["return_1d"] = grupo_close.pct_change()
    dataset["return_2d"] = grupo_close.pct_change(periods=2)
    dataset["return_3d"] = grupo_close.pct_change(periods=3)
    dataset["return_5d"] = grupo_close.pct_change(periods=5)

    # --- Rango de precios y volumen ---
    dataset["range_pct"] = (dataset["High"] - dataset["Low"]) / dataset["Open"].replace(0, np.nan)
    dataset["volume_change"] = dataset.groupby("Ticker")["Volume"].pct_change()
    dataset["volume_ma5"] = dataset.groupby("Ticker")["Volume"].transform(lambda x: x.rolling(window=5, min_periods=1).mean())
    dataset["volume_ratio"] = dataset["Volume"] / dataset["volume_ma5"].replace(0, np.nan)

    # --- Medias móviles y momentum ---
    dataset["ma_5"] = grupo_close.transform(lambda x: x.rolling(window=5, min_periods=1).mean())
    dataset["ma_10"] = grupo_close.transform(lambda x: x.rolling(window=10, min_periods=1).mean())
    dataset["ma_20"] = grupo_close.transform(lambda x: x.rolling(window=20, min_periods=1).mean())
    dataset["ema_10"] = grupo_close.transform(lambda x: x.ewm(span=10, adjust=False).mean())
    dataset["ema_20"] = grupo_close.transform(lambda x: x.ewm(span=20, adjust=False).mean())
    dataset["ema_diff"] = dataset["ema_10"] - dataset["ema_20"]
    dataset["momentum"] = dataset["Close"] - dataset["ma_5"]

    # --- Volatilidad reciente ---
    dataset["volatility_5d"] = dataset.groupby("Ticker")["return_1d"].transform(lambda x: x.rolling(window=5, min_periods=2).std())
    dataset["volatility_10d"] = dataset.groupby("Ticker")["return_1d"].transform(lambda x: x.rolling(window=10, min_periods=2).std())

    # --- RSI (Índice de Fuerza Relativa) ---
    dataset["rsi_14"] = dataset.groupby("Ticker")["Close"].transform(_rsi)

    # --- MACD ---
    ema12 = grupo_close.transform(lambda x: x.ewm(span=12, adjust=False).mean())
    ema26 = grupo_close.transform(lambda x: x.ewm(span=26, adjust=False).mean())
    dataset["macd"] = ema12 - ema26
    dataset["macd_signal"] = dataset.groupby("Ticker")["macd"].transform(lambda x: x.ewm(span=9, adjust=False).mean())
    dataset["macd_hist"] = dataset["macd"] - dataset["macd_signal"]

    # --- Bandas de Bollinger ---
    std20 = grupo_close.transform(lambda x: x.rolling(window=20, min_periods=5).std())
    banda_sup = dataset["ma_20"] + 2 * std20
    banda_inf = dataset["ma_20"] - 2 * std20
    dataset["bb_percent"] = (dataset["Close"] - banda_inf) / (banda_sup - banda_inf).replace(0, np.nan)
    dataset["bb_width"] = (banda_sup - banda_inf) / dataset["ma_20"].replace(0, np.nan)

    # --- Estacionalidad (codificación cíclica) ---
    dataset["dow_sin"] = np.sin(2 * np.pi * dataset["day_of_week"] / 7)
    dataset["dow_cos"] = np.cos(2 * np.pi * dataset["day_of_week"] / 7)
    dataset["month_sin"] = np.sin(2 * np.pi * dataset["month"] / 12)
    dataset["month_cos"] = np.cos(2 * np.pi * dataset["month"] / 12)

    features = [
        "return_1d", "return_2d", "return_3d", "return_5d",
        "range_pct", "volume_change", "volume_ratio",
        "ma_5", "ma_10", "ma_20", "ema_10", "ema_20", "ema_diff", "momentum",
        "volatility_5d", "volatility_10d",
        "rsi_14", "macd", "macd_signal", "macd_hist",
        "bb_percent", "bb_width",
        "dow_sin", "dow_cos", "month_sin", "month_cos",
    ]

    # Target: predice si el precio subirá (1) o bajará (0) mañana, según el retorno del día siguiente.
    dataset["fwd_return"] = dataset.groupby("Ticker")["Close"].shift(-1) / dataset["Close"] - 1
    dataset["target"] = (dataset["fwd_return"] > 0).astype(int)

    # Elimina solo las filas donde las características tienen NaN, pero mantén las últimas filas sin target
    dataset = dataset.dropna(subset=features).copy()

    # Llena los NaN del target (últimas filas, sin retorno futuro conocido) con un valor neutral (0)
    dataset["target"] = dataset["target"].where(dataset["fwd_return"].notna(), 0).astype(int)

    # Si se define un umbral, descarta los movimientos "planos" (< umbral) que son en la práctica
    # ruido de mercado casi indistinguible del azar, y quedan solo movimientos direccionales claros.
    if umbral_movimiento > 0:
        dataset = dataset[
            dataset["fwd_return"].isna() | (dataset["fwd_return"].abs() >= umbral_movimiento)
        ].copy()

    X = dataset[features].copy()
    X = pd.concat([X, pd.get_dummies(dataset["Ticker"], prefix="ticker")], axis=1)
    y = dataset["target"].astype(int)

    # Retorna el conjunto de características, la variable objetivo y la fecha de cada fila
    # (necesaria para dividir train/test respetando el orden temporal, ver dividir_train_test_temporal).
    return X, y, dataset["Date"]


def dividir_train_test_temporal(X: pd.DataFrame, y: pd.Series, fechas: pd.Series, test_size: float = 0.2):
    """Divide en entrenamiento y prueba respetando el orden cronológico de los datos.

    El conjunto de prueba queda formado siempre por las fechas más recientes, sin mezclarse
    nunca con el de entrenamiento. Una división aleatoria reparte días consecutivos entre
    train y test; como esos días comparten casi los mismos valores de medias móviles y otros
    indicadores con ventana deslizante, el modelo terminaría "viendo" en entrenamiento
    información muy parecida a la que se evalúa, lo que infla el desempeño de forma artificial
    (look-ahead bias). Con una división temporal, el modelo se evalúa igual que se usaría en
    la práctica: prediciendo días que nunca vio.
    """
    orden = fechas.sort_values(kind="mergesort").index
    corte = int(len(orden) * (1 - test_size))
    idx_train, idx_test = orden[:corte], orden[corte:]
    return X.loc[idx_train], X.loc[idx_test], y.loc[idx_train], y.loc[idx_test]
