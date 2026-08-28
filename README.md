# FINANZAS — Sistema de Predicción Financiera

Dashboard web (Flask) que descarga precios históricos de mercado, los preprocesa, entrena
modelos de Machine Learning (Scikit-learn) y Deep Learning (TensorFlow/Keras y PyTorch),
analiza el sentimiento de noticias financieras (NLP), extrae información relevante de
reportes financieros oficiales (10-K, SEC EDGAR) y genera informes en PDF con los resultados.

## Estructura

- `src/` — lógica de descarga, preprocesamiento, modelos, NLP, reportes financieros e informes PDF.
- `web/` — servidor Flask (`app_mejorado.py`) y frontend (`templates/`, `static/`).
- `config/` — configuración centralizada (rutas, tickers, parámetros).
- `data/`, `modelos/`, `resultados/`, `informes/` — datos de entrada y artefactos generados.

## Ejecutar en local

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/Mac

pip install -r requirements.txt
python web/app_mejorado.py
```

Abre `http://127.0.0.1:5000`.

## Desplegar en Render

1. Conecta este repositorio en [Render](https://render.com) como **Web Service**.
2. Build Command: `pip install -r requirements.txt`
3. Start Command (ya incluido en el `Procfile`):
   ```
   gunicorn --chdir web -b 0.0.0.0:$PORT app_mejorado:app
   ```
4. Render define automáticamente la variable `PORT`; el servidor la detecta solo.

### Limitaciones a tener en cuenta

- **TensorFlow y PyTorch** son dependencias pesadas: en el plan gratuito de Render (RAM y
  tiempo de build limitados), la instalación o el arranque pueden fallar por falta de memoria.
- El **disco de Render es efímero** en el plan gratuito: los archivos generados en
  `modelos/`, `resultados/` e `informes/` se pierden en cada redeploy o reinicio.
- Los procesos largos (entrenar modelos, extraer y traducir reportes 10-K) pueden superar el
  timeout típico de una request HTTP; en ese caso conviene ejecutarlos como tarea en segundo
  plano en vez de esperarlos dentro del propio botón del dashboard.
- `src/reportes_financieros.py` necesita salida a internet sin restricciones (SEC EDGAR,
  Google Translate) — no funcionaría en un hosting que limite el tráfico saliente a una lista
  blanca de dominios.

## Fuentes de datos

- Precios históricos: Yahoo Finance (vía `yfinance`).
- Noticias financieras: RSS de Yahoo Finance, Reuters y MarketWatch.
- Reportes financieros: SEC EDGAR (Form 10-K).
