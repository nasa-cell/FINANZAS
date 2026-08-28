"""
Servidor Flask para el dashboard de predicción financiera.
Sirve gráficos, PDF, métricas y monitoreo en tiempo real.
"""

import os
import sys
import json
import csv
import subprocess
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

from flask import Flask, jsonify, send_from_directory, render_template_string, send_file
from flask_cors import CORS

# Configuración de paths
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import FLASK_DEBUG, FLASK_HOST, FLASK_PORT

# Definir rutas directamente sin depender de config
STATIC_DIR = PROJECT_ROOT / "static"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
LOGS_DIR = PROJECT_ROOT / "logs"
DATA_DIR = PROJECT_ROOT / "data"
MODELOS_DIR = PROJECT_ROOT / "modelos"
RESULTADOS_DIR = PROJECT_ROOT / "resultados"
INFORMES_DIR = PROJECT_ROOT / "informes"

# Crear carpetas si no existen
for carpeta in [STATIC_DIR, TEMPLATES_DIR, LOGS_DIR, DATA_DIR, MODELOS_DIR, RESULTADOS_DIR, INFORMES_DIR]:
    carpeta.mkdir(parents=True, exist_ok=True)

from utils.performance import monitor, MedidorContexto

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / 'servidor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Crear aplicación Flask CON RUTAS ABSOLUTAS
print(f"📁 STATIC_DIR: {STATIC_DIR}")
print(f"📁 TEMPLATES_DIR: {TEMPLATES_DIR}")

app = Flask(
    __name__,
    static_folder=str(STATIC_DIR),
    static_url_path='/static',
    template_folder=str(TEMPLATES_DIR)
)

# Habilitar CORS
CORS(app)

# Variables globales
procesos_activos = {}


# ============================================
# RUTAS DE PÁGINA
# ============================================

@app.route('/')
def index():
    """Sirve la página principal del dashboard."""
    try:
        template_path = TEMPLATES_DIR / 'index.html'
        print(f"📄 Buscando index.html en: {template_path}")
        print(f"📄 ¿Existe?: {template_path.exists()}")

        if template_path.exists():
            with open(template_path, 'r', encoding='utf-8') as f:
                contenido = f.read()
            logger.info("✅ index.html cargado correctamente")
            return contenido
        else:
            logger.error(f"❌ index.html no encontrado en {template_path}")
            return render_template_string("<h1>❌ Error: index.html no encontrado</h1><p>Ruta buscada: {}</p>".format(template_path)), 404
    except Exception as e:
        logger.error(f"❌ Error sirviendo index: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================
# RUTAS DE ESTADO Y SALUD
# ============================================

@app.route('/health')
def health():
    """Verifica la salud del servidor."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'procesos_activos': len(procesos_activos)
    })


@app.route('/api/status')
def api_status():
    """Retorna el estado actual del sistema."""
    return jsonify({
        'servidor': 'activo',
        'carpetas': {
            'data': DATA_DIR.exists(),
            'modelos': MODELOS_DIR.exists(),
            'resultados': RESULTADOS_DIR.exists(),
            'informes': INFORMES_DIR.exists()
        },
        'procesos_activos': procesos_activos,
        'timestamp': datetime.now().isoformat()
    })


# ============================================
# RUTAS DE PROCESOS PRINCIPALES
# ============================================

def ejecutar_main_py():
    """Ejecuta main.py de forma segura y retorna información."""
    with MedidorContexto('main.py_execution'):
        try:
            resultado = subprocess.run(
                [sys.executable, str(PROJECT_ROOT / 'main.py')],
                cwd=str(PROJECT_ROOT),
                capture_output=True,
                text=True,
                timeout=3600  # 1 hora máximo
            )
            return resultado.returncode == 0, resultado.stdout, resultado.stderr
        except subprocess.TimeoutExpired:
            return False, '', 'Timeout: El proceso tardó demasiado'
        except Exception as e:
            return False, '', str(e)


@app.route('/resultados')
def accion_resultados():
    """Genera resultados del análisis financiero."""
    try:
        logger.info("Iniciando generación de resultados...")

        success, stdout, stderr = ejecutar_main_py()

        if not success:
            logger.error(f"Error en main.py: {stderr}")
            return jsonify({
                'mensaje': 'Error al generar resultados',
                'detalle': stderr or stdout
            }), 500

        # Listar archivos generados
        archivos = []
        if RESULTADOS_DIR.exists():
            archivos = sorted([
                f.name for f in RESULTADOS_DIR.iterdir()
                if f.is_file()
            ])

        logger.info(f"Resultados generados: {len(archivos)} archivos")

        return jsonify({
            'mensaje': 'Resultados generados exitosamente',
            'ruta': str(RESULTADOS_DIR),
            'archivos': archivos,
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Error en accion_resultados: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/informes')
def accion_informes():
    """Genera el informe técnico en PDF."""
    try:
        logger.info("Iniciando generación de informe...")

        success, stdout, stderr = ejecutar_main_py()

        if not success:
            logger.error(f"Error en main.py: {stderr}")
            return jsonify({
                'mensaje': 'Error al generar informe',
                'detalle': stderr or stdout
            }), 500

        pdf_path = INFORMES_DIR / 'Informe_Tecnico.pdf'
        if not pdf_path.exists():
            logger.warning("PDF no encontrado después de la ejecución")
            return jsonify({
                'mensaje': 'Informe generado pero PDF no encontrado',
                'ruta': str(pdf_path)
            }), 404

        logger.info("Informe PDF generado correctamente")

        return jsonify({
            'mensaje': 'Informe PDF generado exitosamente',
            'ruta': str(pdf_path),
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Error en accion_informes: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/modelos')
def accion_modelos():
    """Entrena y lista los modelos generados."""
    try:
        logger.info("Iniciando entrenamiento de modelos...")

        success, stdout, stderr = ejecutar_main_py()

        if not success:
            logger.error(f"Error en main.py: {stderr}")
            return jsonify({
                'mensaje': 'Error al entrenar modelos',
                'detalle': stderr or stdout
            }), 500

        # Listar modelos
        archivos = []
        if MODELOS_DIR.exists():
            archivos = sorted([
                f.name for f in MODELOS_DIR.iterdir()
                if f.is_file()
            ])

        logger.info(f"Modelos entrenados: {len(archivos)}")

        return jsonify({
            'mensaje': 'Modelos entrenados exitosamente',
            'ruta': str(MODELOS_DIR),
            'archivos': archivos,
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Error en accion_modelos: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/eliminar')
def accion_eliminar():
    """Limpia resultados e informes generados."""
    try:
        logger.info("Iniciando limpieza de datos...")

        errores = []

        # Eliminar PDF
        pdf_path = INFORMES_DIR / 'Informe_Tecnico.pdf'
        if pdf_path.exists():
            try:
                pdf_path.unlink()
                logger.info("PDF eliminado")
            except Exception as e:
                errores.append(f"Error al eliminar PDF: {e}")

        # Eliminar resultados
        if RESULTADOS_DIR.exists():
            try:
                import shutil
                shutil.rmtree(RESULTADOS_DIR)
                RESULTADOS_DIR.mkdir(exist_ok=True)
                logger.info("Carpeta de resultados limpiada")
            except Exception as e:
                errores.append(f"Error al limpiar resultados: {e}")

        if errores:
            return jsonify({
                'mensaje': 'Limpieza parcial completada',
                'detalles': errores,
                'timestamp': datetime.now().isoformat()
            })

        return jsonify({
            'mensaje': 'Datos eliminados exitosamente',
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Error en accion_eliminar: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================
# RUTAS DE API DE DATOS
# ============================================

@app.route('/api/gráficos')
def api_gráficos():
    """Retorna lista de gráficos disponibles."""
    try:
        gráficos = []

        if RESULTADOS_DIR.exists():
            for archivo in RESULTADOS_DIR.iterdir():
                if archivo.suffix.lower() in ['.png', '.jpg', '.jpeg']:
                    # Copiar a static/data
                    static_data = STATIC_DIR / 'data'
                    static_data.mkdir(parents=True, exist_ok=True)

                    import shutil
                    dest = static_data / archivo.name
                    shutil.copy2(archivo, dest)

                    nombre = archivo.stem.replace('_', ' ').title()
                    gráficos.append({
                        'nombre': nombre,
                        'archivo': archivo.name,
                        'descripción': f'Gráfico del análisis {nombre.lower()}',
                        'timestamp': datetime.fromtimestamp(archivo.stat().st_mtime).isoformat()
                    })

        return jsonify({
            'gráficos': gráficos,
            'total': len(gráficos)
        })

    except Exception as e:
        logger.error(f"Error en api_gráficos: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/métricas')
def api_métricas():
    """Retorna métricas del análisis."""
    try:
        ml = {}
        resumen_ml_path = RESULTADOS_DIR / 'resumen_modelos_scikit.csv'
        if resumen_ml_path.exists():
            with open(resumen_ml_path, newline='', encoding='utf-8') as archivo:
                filas = list(csv.DictReader(archivo))
            if filas:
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
        tf = obtener_métricas_archivo('resultados_tensorflow.json')
        if isinstance(tf.get('accuracy'), (int, float)):
            dl['tensorflow_accuracy'] = round(tf['accuracy'], 4)
        if isinstance(tf.get('loss'), (int, float)):
            dl['tensorflow_loss'] = round(tf['loss'], 4)

        pt = obtener_métricas_archivo('resultados_pytorch.json')
        for clave in ('accuracy', 'precision', 'recall', 'f1'):
            if isinstance(pt.get(clave), (int, float)):
                dl[f'pytorch_{clave}'] = round(pt[clave], 4)

        datos_nlp = obtener_métricas_archivo('resumen_nlp.json')
        nlp = {
            'total_noticias': datos_nlp.get('total_noticias', 0),
            'positivas': datos_nlp.get('positive', 0),
            'negativas': datos_nlp.get('negative', 0),
            'neutrales': datos_nlp.get('neutral', 0),
        } if datos_nlp else {}

        return jsonify({'ml': ml, 'dl': dl, 'nlp': nlp})

    except Exception as e:
        logger.error(f"Error en api_métricas: {e}")
        return jsonify({'error': str(e)}), 500


def obtener_métricas_archivo(nombre_archivo: str) -> Dict[str, Any]:
    """Obtiene métricas de un archivo JSON si existe."""
    try:
        archivo = RESULTADOS_DIR / nombre_archivo
        if archivo.exists():
            with open(archivo, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        logger.warning(f"Error al leer {nombre_archivo}: {e}")

    return {}


# ============================================
# RUTAS DE DESCARGA
# ============================================

@app.route('/download_result/<filename>')
def download_result(filename):
    """Descarga un archivo de resultados."""
    try:
        archivo = RESULTADOS_DIR / filename
        if not archivo.exists():
            return jsonify({'error': 'Archivo no encontrado'}), 404

        return send_file(
            archivo,
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        logger.error(f"Error descargando resultado: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/download_model/<filename>')
def download_model(filename):
    """Descarga un archivo de modelo."""
    try:
        archivo = MODELOS_DIR / filename
        if not archivo.exists():
            return jsonify({'error': 'Archivo no encontrado'}), 404

        return send_file(
            archivo,
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        logger.error(f"Error descargando modelo: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/view_pdf/<filename>')
def view_pdf(filename):
    """Visualiza un PDF en el navegador."""
    try:
        archivo = INFORMES_DIR / filename
        if not archivo.exists():
            return jsonify({'error': 'PDF no encontrado'}), 404

        return send_file(
            archivo,
            mimetype='application/pdf'
        )
    except Exception as e:
        logger.error(f"Error visualizando PDF: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================
# RUTAS DE ARCHIVOS ESTÁTICOS
# ============================================

@app.route('/static/<path:path>')
def send_static(path):
    """Sirve archivos estáticos."""
    return send_from_directory(str(STATIC_DIR), path)


# ============================================
# MANEJO DE ERRORES
# ============================================

@app.errorhandler(404)
def not_found(error):
    """Manejador de error 404."""
    return jsonify({'error': 'Recurso no encontrado'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Manejador de error 500."""
    logger.error(f"Error interno del servidor: {error}")
    return jsonify({'error': 'Error interno del servidor'}), 500


# ============================================
# INICIALIZACIÓN
# ============================================

if __name__ == '__main__':
    logger.info(f"Iniciando servidor en {FLASK_HOST}:{FLASK_PORT}")
    logger.info(f"ROOT: {PROJECT_ROOT}")

    # Verificar carpetas
    for carpeta in [STATIC_DIR, TEMPLATES_DIR, DATA_DIR, RESULTADOS_DIR]:
        carpeta.mkdir(parents=True, exist_ok=True)

    app.run(
        host=FLASK_HOST,
        port=FLASK_PORT,
        debug=FLASK_DEBUG,
        use_reloader=False
    )
