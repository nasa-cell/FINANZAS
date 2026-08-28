"""Procesa noticias financieras para análisis de sentimiento y visualización.

Este módulo descarga RSS de noticias, limpia texto, calcula sentimientos y guarda resultados
en la carpeta de resultados.
"""

import csv
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
import pandas as pd
import matplotlib.pyplot as plt
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.sentiment import SentimentIntensityAnalyzer


def _descargar_nltk_recursos():
    """Descarga los recursos necesarios de NLTK para tokenización, lematización y análisis de sentimiento."""
    # Verifica que los recursos NLTK estén presentes y los descarga si faltan.
    recursos = {
        "punkt": "tokenizers/punkt",
        "stopwords": "corpora/stopwords",
        "wordnet": "corpora/wordnet",
        "omw-1.4": "corpora/omw-1.4",
        "vader_lexicon": "sentiment/vader_lexicon",
    }
    for recurso, ruta in recursos.items():
        try:
            nltk.data.find(ruta)
        except LookupError:
            nltk.download(recurso)


def _parsear_rss(url: str, fuente: str):
    # Descarga y parsea el feed RSS de la fuente indicada.
    noticias = []
    try:
        with urllib.request.urlopen(url, timeout=20) as respuesta:
            contenido = respuesta.read()
            raiz = ET.fromstring(contenido)
            for item in raiz.findall(".//item"):
                titulo = item.findtext("title", default="").strip()
                descripcion = item.findtext("description", default="").strip()
                enlace = item.findtext("link", default="").strip()
                publicado = item.findtext("pubDate", default="").strip()
                noticias.append({
                    "source": fuente,
                    "title": titulo,
                    "description": descripcion,
                    "link": enlace,
                    "published": publicado,
                })
    except Exception:
        pass
    return noticias


def descargar_noticias_rss(destino_csv: str):
    # Descarga noticias de múltiples fuentes y guarda un CSV único.
    fuentes = [
        ("https://finance.yahoo.com/rss/topstories", "Yahoo Finance"),
        ("https://www.reuters.com/rssFeed/businessNews", "Reuters"),
        ("https://www.marketwatch.com/rss/topstories", "MarketWatch"),
    ]

    noticias = []
    for url, origen in fuentes:
        noticias.extend(_parsear_rss(url, origen))

    os.makedirs(os.path.dirname(destino_csv), exist_ok=True)
    with open(destino_csv, "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=["source", "title", "description", "link", "published"])
        escritor.writeheader()
        escritor.writerows(noticias)

    return destino_csv


def ejecutar_analisis_nlp(csv_path: str, resultados_dir: str):
    _descargar_nltk_recursos()
    df = pd.read_csv(csv_path)
    lematizador = WordNetLemmatizer()
    stop_words = set(stopwords.words("english"))

    textos = []
    for _, fila in df.iterrows():
        texto = f"{fila.get('title', '')} {fila.get('description', '')}".strip()
        texto = re.sub(r"<[^>]+>", "", texto)
        texto = texto.lower()
        palabras = re.findall(r"[a-zA-Z']+", texto)
        palabras = [p for p in palabras if p not in stop_words]
        palabras = [lematizador.lemmatize(p) for p in palabras]
        textos.append(" ".join(palabras))

    df["clean_text"] = textos
    analyzer = SentimentIntensityAnalyzer()
    # Calcula un puntaje de sentimiento compuesto para cada noticia.
    df["sentiment_score"] = df["clean_text"].apply(lambda t: analyzer.polarity_scores(t)["compound"])
    df["sentiment_label"] = df["sentiment_score"].apply(
        lambda x: "Positive" if x > 0.05 else ("Negative" if x < -0.05 else "Neutral")
    )

    palabras_todas = " ".join(textos).split()
    frecuencias = Counter(palabras_todas)
    top_palabras = frecuencias.most_common(20)

    os.makedirs(resultados_dir, exist_ok=True)
    df.to_csv(os.path.join(resultados_dir, "noticias_procesadas.csv"), index=False)

    # Guarda los resultados del análisis de sentimiento y frecuencia de palabras.

    distribucion = df["sentiment_label"].value_counts()
    fig, ax = plt.subplots(figsize=(6, 4))
    distribucion.plot(kind="bar", color=["#2ca02c", "#d62728", "#7f7f7f"], ax=ax)
    ax.set_title("Distribución de Sentimientos de Noticias")
    ax.set_xlabel("Sentimiento")
    ax.set_ylabel("Número de artículos")
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "sentiment_distribution.png"))
    plt.close(fig)

    palabras_df = pd.DataFrame(top_palabras, columns=["word", "frequency"])
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(palabras_df["word"][::-1], palabras_df["frequency"][::-1], color="#1f77b4")
    ax.set_title("Palabras más frecuentes en noticias financieras")
    ax.set_xlabel("Frecuencia")
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "top_words.png"))
    plt.close(fig)

    resumen = {
        "total_noticias": len(df),
        "positive": int(distribucion.get("Positive", 0)),
        "negative": int(distribucion.get("Negative", 0)),
        "neutral": int(distribucion.get("Neutral", 0)),
        "top_words": top_palabras,
    }

    return resumen
