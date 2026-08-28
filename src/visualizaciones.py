"""Genera visualizaciones exploratorias a partir de los datos preprocesados.

Este módulo dibuja gráficos de tendencias, volúmenes, distribuciones y métricas comparativas para
la carpeta de resultados del proyecto.
"""

import os
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd


def generar_visualizaciones_globales(df: pd.DataFrame, resultados_dir: str):
    """Genera gráficos de análisis exploratorio y guarda las imágenes en resultados/."""
    os.makedirs(resultados_dir, exist_ok=True)

    # Asegura que la columna de fecha tenga formato datetime para graficar correctamente.
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")

    df = df.sort_values(["Ticker", "Date"]).copy()
    tickers = df["Ticker"].unique()

    # Genera gráficos individuales por empresa para explorar tendencias propias.
    for ticker in tickers:
        df_ticker = df[df["Ticker"] == ticker]
        if df_ticker.empty:
            continue

        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(df_ticker["Date"], df_ticker["Close"], label=f"{ticker} Close")
        ax.set_title(f"Tendencia histórica de {ticker}")
        ax.set_xlabel("Fecha")
        ax.set_ylabel("Precio de cierre ajustado")
        ax.legend()
        fig.tight_layout()
        fig.savefig(os.path.join(resultados_dir, f"tendencia_{ticker}.png"))
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(8, 4))
        sns.histplot(df_ticker["Close"].dropna(), kde=True, ax=ax)
        ax.set_title(f"Distribución de precios de cierre - {ticker}")
        ax.set_xlabel("Precio de cierre")
        fig.tight_layout()
        fig.savefig(os.path.join(resultados_dir, f"histograma_{ticker}.png"))
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.scatter(df_ticker["Volume"], df_ticker["Close"], alpha=0.4)
        ax.set_title(f"Relación Volumen vs Precio - {ticker}")
        ax.set_xlabel("Volumen")
        ax.set_ylabel("Precio de cierre")
        fig.tight_layout()
        fig.savefig(os.path.join(resultados_dir, f"scatter_{ticker}.png"))
        plt.close(fig)

    # Gráfico comparativo de todas las empresas en una sola escala.
    fig, ax = plt.subplots(figsize=(10, 6))
    for ticker in tickers:
        df_ticker = df[df["Ticker"] == ticker]
        ax.plot(df_ticker["Date"], df_ticker["Close"], label=ticker)
    ax.set_title("Comparación de tendencias históricas por empresa")
    ax.set_xlabel("Fecha")
    ax.set_ylabel("Precio de cierre")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "comparacion_empresas.png"))
    plt.close(fig)

    # Calcula la correlación entre series de precios de cierre de cada empresa.
    datos_correlacion = df.pivot_table(index="Date", columns="Ticker", values="Close")
    correlaciones = datos_correlacion.corr()
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(correlaciones, annot=True, cmap="coolwarm", ax=ax)
    ax.set_title("Mapa de calor de correlación de precios de cierre")
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "correlacion_empresas.png"))
    plt.close(fig)

    # Calcula el rendimiento acumulado para visualizar cómo crece cada activo en el tiempo.
    df["pct_change"] = df.groupby("Ticker")["Close"].pct_change()
    df["cum_return"] = df.groupby("Ticker")["pct_change"].transform(lambda x: (1 + x).cumprod() - 1)
    fig, ax = plt.subplots(figsize=(10, 6))
    for ticker in tickers:
        serie = df[df["Ticker"] == ticker]
        ax.plot(serie["Date"], serie["cum_return"], label=ticker)
    ax.set_title("Rendimiento acumulado por empresa")
    ax.set_xlabel("Fecha")
    ax.set_ylabel("Rendimiento acumulado")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "rendimiento_acumulado.png"))
    plt.close(fig)

    # Prepara los retornos diarios por empresa para comparar volatilidad entre activos.
    df["daily_return"] = df.groupby("Ticker")["Close"].pct_change()
    fig, ax = plt.subplots(figsize=(10, 6))
    for ticker in tickers:
        serie = df[df["Ticker"] == ticker]
        ax.plot(serie["Date"], serie["daily_return"], label=ticker)
    ax.set_title("Comparación de rendimientos diarios por empresa")
    ax.set_xlabel("Fecha")
    ax.set_ylabel("Retorno diario")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "retornos_diarios.png"))
    plt.close(fig)

    # Normaliza los precios para comparar la evolución relativa a un índice base común.
    df["precio_normalizado"] = df.groupby("Ticker")["Close"].transform(lambda s: 100 * s / s.iloc[0])
    fig, ax = plt.subplots(figsize=(10, 6))
    for ticker in tickers:
        serie = df[df["Ticker"] == ticker]
        ax.plot(serie["Date"], serie["precio_normalizado"], label=ticker)
    ax.set_title("Comparación de precios normalizados")
    ax.set_xlabel("Fecha")
    ax.set_ylabel("Precio normalizado (base 100)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "precios_normalizados.png"))
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5))
    sns.boxplot(data=df, x="Ticker", y="Close", ax=ax)
    ax.set_title("Distribución de precios de cierre por empresa")
    ax.set_xlabel("Empresa")
    ax.set_ylabel("Precio de cierre")
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "boxplot_precios.png"))
    plt.close(fig)

    # Compara el volumen negociado entre empresas en el mismo gráfico.
    fig, ax = plt.subplots(figsize=(10, 5))
    for ticker in tickers:
        serie = df[df["Ticker"] == ticker]
        ax.plot(serie["Date"], serie["Volume"], label=ticker)
    ax.set_title("Comparación de volumen operado por empresa")
    ax.set_xlabel("Fecha")
    ax.set_ylabel("Volumen")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "comparacion_volumen.png"))
    plt.close(fig)

    # Gráfico de pastel basado en el precio final de cada activo para mostrar participación relativa.
    resumen_rendimiento = df.groupby("Ticker")["Close"].last().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.pie(resumen_rendimiento.values, labels=resumen_rendimiento.index, autopct="%1.1f%%", startangle=90)
    ax.set_title("Participación relativa del precio final por empresa")
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "grafico_pastel.png"))
    plt.close(fig)

    # Calcula datos de apertura, cierre, mínimo y máximo para una vista de velas simplificada.
    resumen_candlestick = df.groupby("Ticker").agg(
        apertura=("Close", lambda s: s.iloc[0]),
        cierre=("Close", lambda s: s.iloc[-1]),
        minimo=("Close", min),
        maximo=("Close", max),
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    x = range(len(resumen_candlestick))
    for i, ticker in enumerate(resumen_candlestick.index):
        row = resumen_candlestick.loc[ticker]
        ax.vlines(i, row["minimo"], row["maximo"], color="black", linewidth=1.5)
        ax.vlines(i, row["apertura"], row["cierre"], color="green" if row["cierre"] >= row["apertura"] else "red", linewidth=6)
    ax.set_xticks(list(x))
    ax.set_xticklabels(resumen_candlestick.index)
    ax.set_title("Vista tipo vela de apertura, cierre, mínimo y máximo")
    ax.set_ylabel("Precio de cierre")
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "grafico_velas.png"))
    plt.close(fig)

    # Construye el dataset de métricas para el gráfico radar comparativo.
    metricas = []
    for ticker in tickers:
        serie = df[df["Ticker"] == ticker]
        metricas.append({
            "empresa": ticker,
            "rendimiento": float(serie["Close"].iloc[-1] / serie["Close"].iloc[0] - 1) * 100,
            "volatilidad": float(serie["Close"].pct_change().std() * 100),
            "volumen": float(serie["Volume"].mean()),
        })
    radar_df = pd.DataFrame(metricas)
    categorias = ["Rendimiento", "Volatilidad", "Volumen"]
    values = [
        radar_df["rendimiento"].values,
        radar_df["volatilidad"].values,
        radar_df["volumen"].values,
    ]
    fig = plt.figure(figsize=(7, 7))
    ax = plt.subplot(111, polar=True)
    angles = [n / float(len(categorias)) * 2 * 3.141592653589793 for n in range(len(categorias))]
    angles += angles[:1]
    for i, ticker in enumerate(radar_df["empresa"]):
        vals = [values[0][i], values[1][i], values[2][i]]
        vals += vals[:1]
        ax.plot(angles, vals, linewidth=1, label=ticker)
        ax.fill(angles, vals, alpha=0.1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categorias)
    ax.set_title("Radar comparativo de rendimiento, volatilidad y volumen")
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "grafico_radar.png"))
    plt.close(fig)
