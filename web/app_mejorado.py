"""
Servidor Flask del Dashboard de Predicción Financiera Pro.
"""

import os
import sys
import io
import json
import csv
import subprocess
import traceback
import shutil
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Tuple

# Force UTF-8 output encoding so log messages with emoji (✅/❌) don't crash
# the server process on Windows consoles using legacy codepages (e.g. cp1252).
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

from flask import Flask, render_template, jsonify, send_from_directory, send_file
from flask_cors import CORS

# Configurar rutas
PROJECT_ROOT = Path(__file__).parent.parent

# Las rutas que importan módulos de src/ directamente (no vía subprocess, como el resto del
# pipeline) necesitan la raíz del proyecto en sys.path para poder resolver "src".
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

STATIC_DIR = PROJECT_ROOT / "static"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
LOGS_DIR = PROJECT_ROOT / "logs"
DATA_DIR = PROJECT_ROOT / "data"
MODELOS_DIR = PROJECT_ROOT / "modelos"
RESULTADOS_DIR = PROJECT_ROOT / "resultados"
INFORMES_DIR = PROJECT_ROOT / "informes"
RUNTIME_DIR = PROJECT_ROOT / "runtime"

# Crear carpetas
for carpeta in [STATIC_DIR, TEMPLATES_DIR, LOGS_DIR, DATA_DIR, MODELOS_DIR, RESULTADOS_DIR, INFORMES_DIR, RUNTIME_DIR]:
    carpeta.mkdir(parents=True, exist_ok=True)

# Crear app Flask
app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path='/static', template_folder=str(TEMPLATES_DIR))
CORS(app)

# Variable global para rastrear procesos en ejecución
proceso_actual = None

print("\n" + "="*60)
print("🚀 CONFIGURACIÓN DEL SERVIDOR v3.0")
print("="*60)
print(f"📁 PROJECT_ROOT: {PROJECT_ROOT}")
print(f"📁 DATA_DIR: {DATA_DIR}")
print(f"📁 RESULTADOS_DIR: {RESULTADOS_DIR}")
print(f"✅ Carpetas creadas/verificadas")
print("="*60 + "\n")


# ============================================
# FUNCIONES DE UTILIDAD
# ============================================

# Estado de los procesos largos (resultados, informes, modelos, reportes financieros),
# ejecutados en un hilo aparte para no mantener la conexión HTTP abierta: hostings como
# Render cortan requests que tardan demasiado y devuelven una página de error en HTML en
# vez de la respuesta JSON que espera el dashboard. El cliente consulta el avance vía
# polling en /api/estado_proceso/<nombre> en lugar de esperar la respuesta original.
_LOCK_PROCESOS = threading.Lock()
ESTADO_PROCESOS: Dict[str, Dict[str, Any]] = {}


def _iniciar_proceso_en_segundo_plano(nombre: str, trabajo):
    """Corre `trabajo` (sin argumentos, debe devolver un dict con al menos 'status')
    en un hilo aparte y guarda su resultado en ESTADO_PROCESOS[nombre].
    Devuelve False sin hacer nada si ese proceso ya está corriendo.
    """
    with _LOCK_PROCESOS:
        if ESTADO_PROCESOS.get(nombre, {}).get('status') == 'processing':
            return False
        ESTADO_PROCESOS[nombre] = {'status': 'processing'}

    def _ejecutar():
        try:
            resultado = trabajo()
        except Exception as exc:
            registrar_log(f"Excepción en {nombre} (segundo plano): {exc}", "ERROR")
            resultado = {'status': 'error', 'error': str(exc)}
        with _LOCK_PROCESOS:
            ESTADO_PROCESOS[nombre] = resultado

    threading.Thread(target=_ejecutar, daemon=True).start()
    return True


def registrar_log(mensaje: str, tipo: str = "INFO"):
    """Registra mensajes en consola y archivo"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] [{tipo}] {mensaje}"
    print(log_msg)

    try:
        log_file = LOGS_DIR / "server.log"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(log_msg + "\n")
    except:
        pass


def verificar_datos():
    """Verifica si hay datos disponibles"""
    if not DATA_DIR.exists():
        return False, []

    csv_files = list(DATA_DIR.glob("*.csv"))
    csv_files = [f for f in csv_files if "noticias" not in f.name.lower()]

    return len(csv_files) > 0, [f.name for f in csv_files]


def ejecutar_python_script(script_path: str, timeout: int = 3600) -> Tuple[bool, str, str]:
    """Ejecuta un script Python y captura salida"""
    try:
        registrar_log(f"Ejecutando: {script_path}")

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"

        resultado = subprocess.run(
            [sys.executable, script_path],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout,
            env=env
        )

        exito = resultado.returncode == 0
        stdout = resultado.stdout or ""
        stderr = resultado.stderr or ""

        if exito:
            registrar_log(f"✅ Script ejecutado exitosamente")
        else:
            registrar_log(f"❌ Script falló con código {resultado.returncode}", "ERROR")
            if stderr:
                registrar_log(f"Error: {stderr}", "ERROR")

        return exito, stdout, stderr

    except subprocess.TimeoutExpired:
        msg = f"Timeout: proceso tardó más de {timeout}s"
        registrar_log(msg, "ERROR")
        return False, "", msg
    except Exception as e:
        registrar_log(f"Excepción: {str(e)}", "ERROR")
        return False, "", str(e)


_ENCABEZADO_SCRIPT = '''import os
import sys
import io
import json

# Force UTF-8 output encoding for Windows console
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

os.environ.setdefault("PYTHONSAFEPATH", "1")
os.environ.setdefault("NLTK_DISABLE_IMPORT_SECURITY", "1")

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if "" in sys.path:
    sys.path.remove("")

SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

proyecto_raiz = ROOT_DIR
resultados_dir = os.path.join(proyecto_raiz, "resultados")
modelos_dir = os.path.join(proyecto_raiz, "modelos")
data_dir = os.path.join(proyecto_raiz, "data")

try:
'''

_PIE_SCRIPT = '''
    print("✅ Proceso completado exitosamente")
    sys.exit(0)

except ImportError as e:
    print(f"❌ Error de importación: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
'''

# Cuerpo específico de cada paso del pipeline. Cada bloque asume la sangría de un "try:".
_CUERPO_RESULTADOS = '''    print("[1/2] Cargando y preprocesando datos...")
    from src.preprocesamiento import cargar_datos, preprocesar_datos, generar_estadisticas
    panel = cargar_datos(data_dir)
    df_preprocesado = preprocesar_datos(panel, resultados_dir=resultados_dir)
    generar_estadisticas(df_preprocesado, resultados_dir=resultados_dir)

    print("[2/2] Generando visualizaciones...")
    from src.visualizaciones import generar_visualizaciones_globales
    generar_visualizaciones_globales(df_preprocesado, resultados_dir=resultados_dir)
'''

_CUERPO_MODELOS = '''    print("[1/6] Cargando y preprocesando datos...")
    from src.preprocesamiento import cargar_datos, preprocesar_datos, generar_estadisticas, crear_caracteristicas_modelo
    panel = cargar_datos(data_dir)
    df_preprocesado = preprocesar_datos(panel, resultados_dir=resultados_dir)
    generar_estadisticas(df_preprocesado, resultados_dir=resultados_dir)

    print("[2/6] Preparando características para los modelos...")
    # umbral_movimiento descarta movimientos de precio casi planos (<0.3%), que son en la
    # práctica ruido de mercado indistinguible del azar y solo confunden la etiqueta subida/bajada.
    X, y, fechas = crear_caracteristicas_modelo(df_preprocesado, umbral_movimiento=0.003)

    print("[3/6] Entrenando modelos de Scikit-Learn...")
    from src.machine_learning import entrenar_modelos_scikit
    resumen_ml, mejor_modelo = entrenar_modelos_scikit(X, y, resultados_dir=resultados_dir, modelos_dir=modelos_dir, fechas=fechas)

    print("[4/6] Entrenando modelo de TensorFlow/Keras...")
    from src.deep_learning import entrenar_modelo_tensorflow
    resultados_tf = entrenar_modelo_tensorflow(X, y, resultados_dir=resultados_dir, modelos_dir=modelos_dir, fechas=fechas)
    with open(os.path.join(resultados_dir, "resultados_tensorflow.json"), "w", encoding="utf-8") as f:
        json.dump(resultados_tf, f, ensure_ascii=False, indent=2)

    print("[5/6] Entrenando modelo de PyTorch y analizando noticias financieras...")
    from src.pytorch_model import entrenar_modelo_pytorch
    resultados_pt = entrenar_modelo_pytorch(X, y, resultados_dir=resultados_dir, modelos_dir=modelos_dir, fechas=fechas)
    with open(os.path.join(resultados_dir, "resultados_pytorch.json"), "w", encoding="utf-8") as f:
        json.dump(resultados_pt, f, ensure_ascii=False, indent=2)

    from src.nlp import descargar_noticias_rss, ejecutar_analisis_nlp
    noticias_csv = os.path.join(data_dir, "noticias_financieras.csv")
    descargar_noticias_rss(noticias_csv)
    resumen_nlp = ejecutar_analisis_nlp(noticias_csv, resultados_dir=resultados_dir)
    resumen_nlp_json = {k: v for k, v in resumen_nlp.items() if k != "top_words"}
    resumen_nlp_json["top_words"] = [list(par) for par in resumen_nlp.get("top_words", [])]
    with open(os.path.join(resultados_dir, "resumen_nlp.json"), "w", encoding="utf-8") as f:
        json.dump(resumen_nlp_json, f, ensure_ascii=False, indent=2)

    print("[6/6] Extrayendo información relevante de reportes financieros (10-K, SEC EDGAR)...")
    from config.settings import TICKERS_PREDETERMINADOS
    from src.reportes_financieros import analizar_reportes_financieros
    analizar_reportes_financieros(TICKERS_PREDETERMINADOS, resultados_dir=resultados_dir)

    print("Modelos entrenados: Scikit-Learn, TensorFlow/Keras, PyTorch, análisis NLP y reportes financieros (10-K).")
'''

_CUERPO_INFORMES = '''    print("[1/3] Cargando y preprocesando datos...")
    from src.preprocesamiento import cargar_datos, preprocesar_datos, generar_estadisticas
    panel = cargar_datos(data_dir)
    df_preprocesado = preprocesar_datos(panel, resultados_dir=resultados_dir)
    generar_estadisticas(df_preprocesado, resultados_dir=resultados_dir)

    print("[2/3] Generando visualizaciones...")
    from src.visualizaciones import generar_visualizaciones_globales
    generar_visualizaciones_globales(df_preprocesado, resultados_dir=resultados_dir)

    print("[3/3] Generando informe PDF...")
    import pandas as pd

    def _cargar_json(nombre):
        ruta = os.path.join(resultados_dir, nombre)
        if os.path.isfile(ruta):
            with open(ruta, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    resumen_ml_path = os.path.join(resultados_dir, "resumen_modelos_scikit.csv")
    resumen_ml = pd.read_csv(resumen_ml_path) if os.path.isfile(resumen_ml_path) else {}
    resultados_tf = _cargar_json("resultados_tensorflow.json")
    resultados_pt = _cargar_json("resultados_pytorch.json")
    resumen_nlp = _cargar_json("resumen_nlp.json")

    from src.informe import generar_informe_pdf
    generar_informe_pdf(
        resumen_ml=resumen_ml,
        resultados_tf=resultados_tf,
        resultados_pt=resultados_pt,
        resumen_nlp=resumen_nlp,
        resultados_dir=resultados_dir,
        informe_path=os.path.join(proyecto_raiz, "informes", "Informe_Tecnico.pdf")
    )
'''

_CUERPOS_POR_PASO = {
    "resultados": _CUERPO_RESULTADOS,
    "modelos": _CUERPO_MODELOS,
    "informes": _CUERPO_INFORMES,
}


def crear_main_simplificado(paso: str = "informes"):
    """Genera el script del pipeline a ejecutar para el paso indicado.

    - "resultados": preprocesa los datos y genera las visualizaciones.
    - "modelos": además entrena Scikit-Learn, TensorFlow/Keras, PyTorch y ejecuta el análisis NLP,
      guardando sus métricas en resultados/ para que el informe pueda reutilizarlas.
    - "informes": preprocesa, genera visualizaciones y arma el PDF con las métricas ya entrenadas
      (si existen); si aún no se entrenaron modelos, el informe lo indica explícitamente.
    """
    cuerpo = _CUERPOS_POR_PASO.get(paso, _CUERPO_INFORMES)
    codigo = _ENCABEZADO_SCRIPT + cuerpo + _PIE_SCRIPT

    main_file = RUNTIME_DIR / "main_simplificado.py"
    with open(main_file, "w", encoding="utf-8") as f:
        f.write(codigo)

    return str(main_file)


# ============================================
# RUTAS PRINCIPALES
# ============================================

@app.route('/')
def index():
    """Página principal del dashboard"""
    try:
        registrar_log("📄 Sirviendo index.html...")
        return render_template('index.html')
    except Exception as e:
        registrar_log(f"Error al servir index: {e}", "ERROR")
        return jsonify({'error': f'Error: {str(e)}'}), 500


@app.route('/health')
def health():
    """Estado del servidor"""
    hay_datos, archivos = verificar_datos()
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'tiene_datos': hay_datos,
        'archivos_data': archivos[:5] if archivos else []
    })


# ============================================
# RUTAS DE PROCESOS
# ============================================

@app.route('/resultados')
def accion_resultados():
    """Genera resultados del análisis (en segundo plano; ver /api/estado_proceso/resultados)"""
    registrar_log("⚙️  Generando resultados...")

    hay_datos, archivos = verificar_datos()
    if not hay_datos:
        return jsonify({
            'status': 'error',
            'mensaje': 'Error',
            'detalle': 'No hay datos en la carpeta data/. Cargue archivos CSV primero.'
        }), 400

    def _trabajo():
        # Crear y ejecutar el pipeline de preprocesamiento + visualizaciones
        main_path = crear_main_simplificado("resultados")
        success, stdout, stderr = ejecutar_python_script(main_path)

        if not success:
            error_msg = stderr or stdout or "Error desconocido"
            registrar_log(f"Error en resultados: {error_msg}", "ERROR")
            return {
                'status': 'error',
                'mensaje': 'Error',
                'detalle': error_msg[-500:] if len(error_msg) > 500 else error_msg
            }

        archivos_resultado = []
        if RESULTADOS_DIR.exists():
            archivos_resultado = sorted([f.name for f in RESULTADOS_DIR.iterdir() if f.is_file()])

        return {
            'status': 'completado',
            'mensaje': '✅ Resultados generados correctamente',
            'ruta': str(RESULTADOS_DIR),
            'archivos': archivos_resultado
        }

    if not _iniciar_proceso_en_segundo_plano('resultados', _trabajo):
        return jsonify({'status': 'processing', 'mensaje': 'Ya hay un proceso "resultados" en curso.'})
    return jsonify({'status': 'processing', 'mensaje': '⚙️ Generando resultados...'})


@app.route('/informes')
def accion_informes():
    """Genera informe PDF (en segundo plano; ver /api/estado_proceso/informes)"""
    registrar_log("📄 Generando informe...")

    hay_datos, archivos = verificar_datos()
    if not hay_datos:
        return jsonify({
            'status': 'error',
            'mensaje': 'Error',
            'detalle': 'No hay datos. Ejecute "Resultados" primero.'
        }), 400

    def _trabajo():
        main_path = crear_main_simplificado("informes")
        success, stdout, stderr = ejecutar_python_script(main_path)

        if not success:
            error_msg = stderr or stdout or "Error desconocido"
            registrar_log(f"Error en informe: {error_msg}", "ERROR")
            return {
                'status': 'error',
                'mensaje': 'Error',
                'detalle': error_msg[-500:] if len(error_msg) > 500 else error_msg
            }

        pdf_path = INFORMES_DIR / 'Informe_Tecnico.pdf'
        return {
            'status': 'completado',
            'mensaje': '✅ Informe generado correctamente',
            'ruta': str(pdf_path),
            'existe': pdf_path.exists()
        }

    if not _iniciar_proceso_en_segundo_plano('informes', _trabajo):
        return jsonify({'status': 'processing', 'mensaje': 'Ya hay un proceso "informes" en curso.'})
    return jsonify({'status': 'processing', 'mensaje': '📄 Generando informe...'})


@app.route('/generar_reportes_pdf')
def accion_generar_reportes_pdf():
    """Genera un PDF aparte con los extractos de reportes financieros (10-K) ya descargados
    (en segundo plano; ver /api/estado_proceso/generar_reportes_pdf)"""
    registrar_log("📄 Generando PDF de reportes financieros...")

    ruta_json = RESULTADOS_DIR / 'reportes_financieros.json'
    if not ruta_json.exists():
        return jsonify({
            'status': 'error',
            'mensaje': 'Error',
            'detalle': 'No hay datos de reportes financieros. Ejecute "Entrenar Modelos" primero.'
        }), 400

    def _trabajo():
        with open(ruta_json, encoding='utf-8') as f:
            resumen_reportes = json.load(f)

        from src.informe_reportes_financieros import generar_informe_reportes_financieros
        pdf_path = INFORMES_DIR / 'Reportes_Financieros.pdf'
        generar_informe_reportes_financieros(resumen_reportes, str(pdf_path))

        return {
            'status': 'completado',
            'mensaje': '✅ PDF de reportes financieros generado correctamente',
            'ruta': str(pdf_path),
            'existe': pdf_path.exists()
        }

    if not _iniciar_proceso_en_segundo_plano('generar_reportes_pdf', _trabajo):
        return jsonify({'status': 'processing', 'mensaje': 'Ya hay un proceso "generar_reportes_pdf" en curso.'})
    return jsonify({'status': 'processing', 'mensaje': '📄 Generando PDF de reportes financieros...'})


@app.route('/modelos')
def accion_modelos():
    """Entrena modelos (en segundo plano; ver /api/estado_proceso/modelos)"""
    registrar_log("🧠 Entrenando modelos...")

    hay_datos, archivos = verificar_datos()
    if not hay_datos:
        return jsonify({
            'status': 'error',
            'mensaje': 'Error',
            'detalle': 'No hay datos. Ejecute "Resultados" primero.'
        }), 400

    def _trabajo():
        # Crear y ejecutar el pipeline de entrenamiento de modelos (ML + DL + PyTorch + NLP)
        main_path = crear_main_simplificado("modelos")
        success, stdout, stderr = ejecutar_python_script(main_path, timeout=7200)

        if not success:
            error_msg = stderr or stdout or "Error desconocido"
            registrar_log(f"Error en modelos: {error_msg}", "ERROR")
            return {
                'status': 'error',
                'mensaje': 'Error',
                'detalle': error_msg[-500:] if len(error_msg) > 500 else error_msg
            }

        archivos_modelos = []
        if MODELOS_DIR.exists():
            archivos_modelos = sorted([f.name for f in MODELOS_DIR.iterdir() if f.is_file()])

        return {
            'status': 'completado',
            'mensaje': '✅ Modelos entrenados correctamente',
            'ruta': str(MODELOS_DIR),
            'archivos': archivos_modelos
        }

    if not _iniciar_proceso_en_segundo_plano('modelos', _trabajo):
        return jsonify({'status': 'processing', 'mensaje': 'Ya hay un proceso "modelos" en curso.'})
    return jsonify({'status': 'processing', 'mensaje': '🧠 Entrenando modelos...'})


@app.route('/eliminar')
def accion_eliminar():
    """Elimina los PDFs y gráficos generados. No toca las métricas (csv/json en
    resultados/) ni los modelos entrenados (modelos/): esos se conservan para poder
    regenerar el informe o ver las métricas sin tener que reentrenar todo de nuevo."""
    try:
        registrar_log("🗑️  Limpiando PDFs y gráficos...")

        for nombre_pdf in ('Informe_Tecnico.pdf', 'Reportes_Financieros.pdf'):
            pdf_path = INFORMES_DIR / nombre_pdf
            if pdf_path.exists():
                pdf_path.unlink()
                registrar_log(f"{nombre_pdf} eliminado")

        extensiones_grafico = ('.png', '.jpg', '.jpeg')

        if RESULTADOS_DIR.exists():
            for archivo in RESULTADOS_DIR.glob("*"):
                if archivo.is_file() and archivo.suffix.lower() in extensiones_grafico:
                    archivo.unlink()
            registrar_log("Gráficos de resultados/ eliminados")

        # Copias de los gráficos servidas por /api/gráficos: se borran también para que
        # no quede una versión vieja disponible después de la limpieza.
        static_data = STATIC_DIR / 'data'
        if static_data.exists():
            for archivo in static_data.glob("*"):
                if archivo.is_file() and archivo.suffix.lower() in extensiones_grafico:
                    archivo.unlink()
            registrar_log("Copias de gráficos en static/data/ eliminadas")

        return jsonify({'mensaje': '✅ PDFs y gráficos eliminados (métricas y modelos se conservan)'})

    except Exception as e:
        registrar_log(f"Excepción en eliminación: {str(e)}", "ERROR")
        return jsonify({'error': str(e)}), 500


# ============================================
# RUTAS API
# ============================================

@app.route('/api/gráficos')
def api_gráficos():
    """Obtiene lista de gráficos"""
    try:
        gráficos = []

        if RESULTADOS_DIR.exists():
            for archivo in sorted(RESULTADOS_DIR.iterdir()):
                if archivo.suffix.lower() in ['.png', '.jpg', '.jpeg']:
                    # Copiar a static/data
                    static_data = STATIC_DIR / 'data'
                    static_data.mkdir(parents=True, exist_ok=True)

                    dest = static_data / archivo.name
                    if not dest.exists():
                        shutil.copy2(archivo, dest)

                    nombre = archivo.stem.replace('_', ' ').title()
                    gráficos.append({
                        'nombre': nombre,
                        'archivo': archivo.name,
                        'url': f'/static/data/{archivo.name}'
                    })

        return jsonify({'gráficos': gráficos, 'total': len(gráficos)})

    except Exception as e:
        registrar_log(f"Error en API gráficos: {str(e)}", "ERROR")
        return jsonify({'error': str(e)}), 500


@app.route('/api/estado_proceso/<nombre>')
def api_estado_proceso(nombre):
    """Consulta el avance de un proceso largo (resultados, informes, modelos,
    generar_reportes_pdf) que se lanzó en segundo plano. El dashboard hace polling aquí
    en vez de esperar la respuesta original de /<proceso>."""
    with _LOCK_PROCESOS:
        estado = ESTADO_PROCESOS.get(nombre, {'status': 'sin_iniciar'})
    return jsonify(estado)


@app.route('/api/estado')
def api_estado():
    """Obtiene estado actual del proyecto"""
    try:
        hay_datos, archivos = verificar_datos()

        resultados_archivos = []
        if RESULTADOS_DIR.exists():
            resultados_archivos = list(RESULTADOS_DIR.glob("*"))

        modelos_archivos = []
        if MODELOS_DIR.exists():
            modelos_archivos = list(MODELOS_DIR.glob("*"))

        pdf_existe = (INFORMES_DIR / 'Informe_Tecnico.pdf').exists()

        return jsonify({
            'tiene_datos': hay_datos,
            'num_datos': len(archivos),
            'num_resultados': len(resultados_archivos),
            'num_modelos': len(modelos_archivos),
            'pdf_generado': pdf_existe
        })

    except Exception as e:
        registrar_log(f"Error en API estado: {str(e)}", "ERROR")
        return jsonify({'error': str(e)}), 500


@app.route('/api/métricas')
def api_métricas():
    """Obtiene las métricas más recientes de los modelos entrenados (ML, DL, NLP y reportes financieros)"""
    try:
        ml = {}
        resumen_ml_path = RESULTADOS_DIR / 'resumen_modelos_scikit.csv'
        if resumen_ml_path.exists():
            with open(resumen_ml_path, newline='', encoding='utf-8') as f:
                filas = list(csv.DictReader(f))
            if filas:
                # Usa el modelo con mejor F1 como representante del bloque ML
                mejor = max(filas, key=lambda fila: float(fila.get('f1') or 0))
                for clave in ('modelo', 'accuracy', 'precision', 'recall', 'f1', 'roc_auc'):
                    valor = mejor.get(clave)
                    if valor is None:
                        continue
                    try:
                        ml[clave] = round(float(valor), 4)
                    except ValueError:
                        ml[clave] = valor

        dl = {}
        tf_path = RESULTADOS_DIR / 'resultados_tensorflow.json'
        if tf_path.exists():
            with open(tf_path, encoding='utf-8') as f:
                tf = json.load(f)
            if isinstance(tf.get('accuracy'), (int, float)):
                dl['tensorflow_accuracy'] = round(tf['accuracy'], 4)
            if isinstance(tf.get('loss'), (int, float)):
                dl['tensorflow_loss'] = round(tf['loss'], 4)

        pt_path = RESULTADOS_DIR / 'resultados_pytorch.json'
        if pt_path.exists():
            with open(pt_path, encoding='utf-8') as f:
                pt = json.load(f)
            for clave in ('accuracy', 'precision', 'recall', 'f1'):
                if isinstance(pt.get(clave), (int, float)):
                    dl[f'pytorch_{clave}'] = round(pt[clave], 4)

        nlp = {}
        nlp_path = RESULTADOS_DIR / 'resumen_nlp.json'
        if nlp_path.exists():
            with open(nlp_path, encoding='utf-8') as f:
                datos_nlp = json.load(f)
            nlp = {
                'total_noticias': datos_nlp.get('total_noticias', 0),
                'positivas': datos_nlp.get('positive', 0),
                'negativas': datos_nlp.get('negative', 0),
                'neutrales': datos_nlp.get('neutral', 0),
            }

        reportes = {}
        reportes_path = RESULTADOS_DIR / 'reportes_financieros.json'
        if reportes_path.exists():
            with open(reportes_path, encoding='utf-8') as f:
                reportes = json.load(f)

        return jsonify({'ml': ml, 'dl': dl, 'nlp': nlp, 'reportes': reportes})

    except Exception as e:
        registrar_log(f"Error en API métricas: {str(e)}", "ERROR")
        return jsonify({'error': str(e)}), 500


# ============================================
# DESCARGAS
# ============================================

@app.route('/download_result/<filename>')
def download_result(filename):
    """Descarga un archivo de resultados"""
    try:
        return send_from_directory(str(RESULTADOS_DIR), filename)
    except Exception as e:
        registrar_log(f"Error descargando resultado: {e}", "ERROR")
        return jsonify({'error': 'Archivo no encontrado'}), 404


@app.route('/download_model/<filename>')
def download_model(filename):
    """Descarga un archivo de modelo"""
    try:
        return send_from_directory(str(MODELOS_DIR), filename)
    except Exception as e:
        registrar_log(f"Error descargando modelo: {e}", "ERROR")
        return jsonify({'error': 'Archivo no encontrado'}), 404


@app.route('/download_pdf')
def download_pdf():
    """Descarga el PDF del informe"""
    try:
        pdf_path = INFORMES_DIR / 'Informe_Tecnico.pdf'
        if pdf_path.exists():
            return send_file(str(pdf_path), as_attachment=True, download_name='Informe_Tecnico.pdf')
        else:
            return jsonify({'error': 'PDF no existe'}), 404
    except Exception as e:
        registrar_log(f"Error descargando PDF: {e}", "ERROR")
        return jsonify({'error': 'Error al descargar'}), 500


@app.route('/ver_pdf')
def ver_pdf():
    """Sirve el PDF del informe para visualizarlo embebido (iframe), no como descarga"""
    try:
        pdf_path = INFORMES_DIR / 'Informe_Tecnico.pdf'
        if not pdf_path.exists():
            return jsonify({'error': 'PDF no existe'}), 404

        respuesta = send_file(str(pdf_path), as_attachment=False, mimetype='application/pdf')
        # Evita que el navegador use una versión cacheada de un informe anterior
        respuesta.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate'
        return respuesta
    except Exception as e:
        registrar_log(f"Error mostrando PDF: {e}", "ERROR")
        return jsonify({'error': 'Error al mostrar el PDF'}), 500


@app.route('/download_reportes_pdf')
def download_reportes_pdf():
    """Descarga el PDF de reportes financieros (10-K)"""
    try:
        pdf_path = INFORMES_DIR / 'Reportes_Financieros.pdf'
        if pdf_path.exists():
            return send_file(str(pdf_path), as_attachment=True, download_name='Reportes_Financieros.pdf')
        else:
            return jsonify({'error': 'PDF no existe'}), 404
    except Exception as e:
        registrar_log(f"Error descargando PDF de reportes: {e}", "ERROR")
        return jsonify({'error': 'Error al descargar'}), 500


@app.route('/ver_reportes_pdf')
def ver_reportes_pdf():
    """Sirve el PDF de reportes financieros para visualizarlo embebido (iframe), no como descarga"""
    try:
        pdf_path = INFORMES_DIR / 'Reportes_Financieros.pdf'
        if not pdf_path.exists():
            return jsonify({'error': 'PDF no existe'}), 404

        respuesta = send_file(str(pdf_path), as_attachment=False, mimetype='application/pdf')
        respuesta.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate'
        return respuesta
    except Exception as e:
        registrar_log(f"Error mostrando PDF de reportes: {e}", "ERROR")
        return jsonify({'error': 'Error al mostrar el PDF'}), 500


# ============================================
# ARCHIVOS ESTÁTICOS
# ============================================

@app.route('/static/<path:path>')
def send_static(path):
    """Sirve archivos estáticos"""
    return send_from_directory(str(STATIC_DIR), path)


# ============================================
# MANEJO DE ERRORES
# ============================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'No encontrado'}), 404


@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Error del servidor'}), 500


# ============================================
# INICIALIZACIÓN
# ============================================

if __name__ == '__main__':
    # En local se usa 127.0.0.1:5000 por defecto; en un hosting como Render, la plataforma
    # define PORT y exige escuchar en 0.0.0.0 para poder enrutar el tráfico externo.
    host = os.environ.get('HOST', '127.0.0.1' if 'PORT' not in os.environ else '0.0.0.0')
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '1' if 'PORT' not in os.environ else '0') == '1'

    print("\n" + "="*60)
    print("🌐 INICIANDO SERVIDOR v3.0")
    print("="*60)
    print(f"📍 URL: http://{host}:{port}")
    print("📍 Presiona Ctrl+C para detener")
    print("="*60 + "\n")

    registrar_log("🚀 Servidor iniciado")

    app.run(
        host=host,
        port=port,
        debug=debug,
        use_reloader=False
    )
