#!/usr/bin/env python3
"""
Servidor Flask - Dashboard de Predicción Financiera
Expone mediante una API los datos de modelos y análisis.
"""

import os
import sys
import io
import json
import csv
import subprocess
from pathlib import Path

# Force UTF-8 output encoding for Windows console
if sys.stdout.encoding != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
if sys.stderr.encoding != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

# Configurar rutas ABSOLUTAS
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
STATIC_DIR = PROJECT_ROOT / "static"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
DATA_DIR = PROJECT_ROOT / "resultados"
proceso_modelos = None

print("\n" + "="*70)
print("🚀 INICIANDO SERVIDOR - Dashboard Financiero v2.0")
print("="*70)
print(f"📍 PROJECT_ROOT: {PROJECT_ROOT}")
print(f"📍 STATIC_DIR: {STATIC_DIR}")
print(f"📍 TEMPLATES_DIR: {TEMPLATES_DIR}")
print(f"📍 DATA_DIR: {DATA_DIR}")

# Verificar que existan
if not STATIC_DIR.exists():
    print(f"❌ ERROR: No existe {STATIC_DIR}")
    sys.exit(1)

if not TEMPLATES_DIR.exists():
    print(f"❌ ERROR: No existe {TEMPLATES_DIR}")
    sys.exit(1)

print("\n✅ Carpetas verificadas correctamente\n")

# Importar Flask
try:
    from flask import Flask, render_template, jsonify, send_from_directory
    from flask_cors import CORS
    print("✅ Flask importado correctamente")
except ImportError as e:
    print(f"❌ Error: {e}")
    print("   Ejecuta: pip install flask flask-cors")
    sys.exit(1)

# Crear aplicación Flask
app = Flask(
    __name__,
    static_folder=str(STATIC_DIR),
    static_url_path='/static',
    template_folder=str(TEMPLATES_DIR)
)

# Habilitar CORS
CORS(app)

print("✅ Aplicación Flask creada\n")

# ============================================
# FUNCIONES AUXILIARES
# ============================================

def cargar_csv_como_dict(ruta):
    """Carga un archivo CSV como lista de diccionarios"""
    if not Path(ruta).exists():
        return []
    datos = []
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                datos.append(row)
    except Exception as e:
        print(f"❌ Error cargando CSV {ruta}: {e}")
    return datos


def cargar_json(ruta):
    """Carga un archivo JSON"""
    if not Path(ruta).exists():
        return {}
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error cargando JSON {ruta}: {e}")
        return {}


# ============================================
# RUTAS
# ============================================

@app.route('/')
def index():
    """Página principal"""
    try:
        print("📄 GET / - Sirviendo index.html")
        return render_template('index.html')
    except Exception as e:
        print(f"❌ Error en index: {e}")
        return f"<h1>Error: {e}</h1>", 500


@app.route('/static/<path:path>')
def send_static(path):
    """Sirve archivos estáticos (CSS, JS, imágenes)"""
    print(f"📄 GET /static/{path}")
    try:
        return send_from_directory(str(STATIC_DIR), path)
    except Exception as e:
        print(f"❌ Error sirviendo {path}: {e}")
        return f"Archivo no encontrado: {path}", 404


@app.route('/resultados/<path:filename>')
def send_resultados(filename):
    """Sirve gráficos e imágenes desde la carpeta de resultados"""
    print(f"📊 GET /resultados/{filename}")
    try:
        return send_from_directory(str(DATA_DIR), filename)
    except Exception as e:
        print(f"❌ Error sirviendo resultados/{filename}: {e}")
        return f"Archivo no encontrado: {filename}", 404


@app.route('/health')
def health():
    """Health check"""
    return jsonify({'status': 'ok'})


@app.route('/api/test')
def test_api():
    """API de prueba"""
    return jsonify({
        'mensaje': 'API funcionando',
        'static_dir': str(STATIC_DIR),
        'templates_dir': str(TEMPLATES_DIR)
    })


@app.route('/api/métricas')
def api_metricas():
    """API: Retorna métricas de los modelos"""
    try:
        print("📊 GET /api/métricas")
        
        # Cargar datos de modelos Scikit-Learn (ML)
        scikit_path = DATA_DIR / "resumen_modelos_scikit.csv"
        modelos_ml_list = cargar_csv_como_dict(scikit_path)
        
        # Procesar el mejor modelo ML
        ml_data = {}
        if modelos_ml_list:
            mejor_modelo = modelos_ml_list[0]  # Asumimos que está ordenado
            ml_data = {
                'Modelo': mejor_modelo.get('modelo', 'N/A'),
                'Accuracy': float(mejor_modelo.get('accuracy', 0)) if mejor_modelo.get('accuracy') else 0,
                'Precision': float(mejor_modelo.get('precision', 0)) if mejor_modelo.get('precision') else 0,
                'Recall': float(mejor_modelo.get('recall', 0)) if mejor_modelo.get('recall') else 0,
                'F1-Score': float(mejor_modelo.get('f1', 0)) if mejor_modelo.get('f1') else 0,
                'ROC-AUC': float(mejor_modelo.get('roc_auc', 0)) if mejor_modelo.get('roc_auc') else 0
            }
        
        # Cargar resultados de TensorFlow (DL)
        tf_path = DATA_DIR / "resultados_tensorflow.json"
        resultados_tf = cargar_json(tf_path)
        dl_data = {}
        if resultados_tf:
            dl_data = {
                'Accuracy': resultados_tf.get('accuracy', 0),
                'Loss': resultados_tf.get('loss', 0),
                'Precision': resultados_tf.get('precision', 0),
                'Recall': resultados_tf.get('recall', 0),
                'F1-Score': resultados_tf.get('f1_score', 0)
            }
        
        # Cargar análisis NLP
        nlp_path = DATA_DIR / "resumen_nlp.json"
        resumen_nlp = cargar_json(nlp_path)
        nlp_data = {}
        if resumen_nlp:
            nlp_data = {
                'Total Noticias': resumen_nlp.get('total_noticias', 0),
                'Positivas': resumen_nlp.get('positive', 0),
                'Negativas': resumen_nlp.get('negative', 0),
                'Neutras': resumen_nlp.get('neutral', 0)
            }
        
        return jsonify({
            'status': 'success',
            'ml': ml_data if ml_data else {},
            'dl': dl_data if dl_data else {},
            'nlp': nlp_data if nlp_data else {}
        })
    except Exception as e:
        print(f"❌ Error en /api/métricas: {e}")
        return jsonify({'status': 'error', 'mensaje': str(e)}), 500


@app.route('/api/gráficos')
def api_graficos():
    """API: Retorna información de gráficos disponibles"""
    try:
        print("📈 GET /api/gráficos")
        
        graficos = []
        if DATA_DIR.exists():
            for imagen in sorted(DATA_DIR.glob('*.png')):
                # La marca de tiempo de modificación evita que el navegador reutilice una
                # copia cacheada (o fallida) de una generación anterior con el mismo nombre.
                version = int(imagen.stat().st_mtime)
                graficos.append({
                    'nombre': imagen.stem.replace('_', ' ').title(),
                    'archivo': imagen.name,
                    'ruta': f'/resultados/{imagen.name}?v={version}',
                    'disponible': True
                })
        
        return jsonify({
            'status': 'success',
            'total': len(graficos),
            'gráficos': graficos
        })
    except Exception as e:
        print(f"❌ Error en /api/gráficos: {e}")
        return jsonify({'status': 'error', 'mensaje': str(e)}), 500


@app.route('/resultados')
def resultados():
    """Proceso: Generar análisis de resultados"""
    try:
        print("⚙️ GET /resultados")
        sys.path.insert(0, str(PROJECT_ROOT))
        from src.preprocesamiento import cargar_datos, preprocesar_datos, generar_estadisticas
        from src.visualizaciones import generar_visualizaciones_globales

        panel = cargar_datos(PROJECT_ROOT / 'data')
        datos = preprocesar_datos(panel, str(DATA_DIR))
        generar_estadisticas(datos, str(DATA_DIR))
        generar_visualizaciones_globales(datos, str(DATA_DIR))
        archivos = sorted(archivo.name for archivo in DATA_DIR.glob('*') if archivo.is_file())

        return jsonify({
            'status': 'success',
            'mensaje': '✅ Análisis y gráficos generados correctamente',
            'ruta': str(DATA_DIR),
            'archivos': archivos
        })
    except Exception as e:
        print(f"❌ Error en /resultados: {e}")
        return jsonify({'status': 'error', 'mensaje': str(e)}), 500


@app.route('/informes')
def informes():
    """Proceso: Generar informe PDF"""
    try:
        print("📄 GET /informes")
        sys.path.insert(0, str(PROJECT_ROOT))
        import json
        import pandas as pd
        from src.informe import generar_informe_pdf

        resultados_dir = str(DATA_DIR)

        def _cargar_json(nombre):
            ruta = DATA_DIR / nombre
            if ruta.is_file():
                with open(ruta, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return {}

        resumen_ml_path = DATA_DIR / 'resumen_modelos_scikit.csv'
        resumen_ml = pd.read_csv(resumen_ml_path) if resumen_ml_path.is_file() else {}
        resultados_tf = _cargar_json('resultados_tensorflow.json')
        resultados_pt = _cargar_json('resultados_pytorch.json')
        resumen_nlp = _cargar_json('resumen_nlp.json')

        informe_path = PROJECT_ROOT / 'informes' / 'Informe_Tecnico.pdf'
        generar_informe_pdf(
            resumen_ml=resumen_ml,
            resultados_tf=resultados_tf,
            resultados_pt=resultados_pt,
            resumen_nlp=resumen_nlp,
            resultados_dir=resultados_dir,
            informe_path=str(informe_path),
        )
        if not informe_path.exists():
            raise RuntimeError('No se pudo crear el archivo PDF')

        return jsonify({
            'status': 'success',
            'mensaje': '✅ Informe generado exitosamente',
            'ruta': str(informe_path),
            'archivos': [informe_path.name],
            'existe': True
        })
    except Exception as e:
        print(f"❌ Error en /informes: {e}")
        return jsonify({'status': 'error', 'mensaje': str(e)}), 500


@app.route('/ver_pdf')
def ver_pdf():
    """Sirve el último informe PDF generado."""
    informe_path = PROJECT_ROOT / 'informes' / 'Informe_Tecnico.pdf'
    if not informe_path.exists():
        return jsonify({'status': 'error', 'mensaje': 'El informe todavía no ha sido generado'}), 404
    return send_from_directory(str(informe_path.parent), informe_path.name, mimetype='application/pdf')


@app.route('/modelos')
def modelos():
    """Proceso: Entrenar modelos"""
    global proceso_modelos
    try:
        print("🧠 GET /modelos")
        if proceso_modelos is not None and proceso_modelos.poll() is None:
            return jsonify({'status': 'processing', 'mensaje': '⏳ El entrenamiento ya está en curso'})

        proceso_modelos = subprocess.Popen(
            [sys.executable, str(PROJECT_ROOT / 'runtime' / 'main_simplificado.py')],
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        return jsonify({'status': 'processing', 'mensaje': '⏳ Entrenamiento iniciado', 'pid': proceso_modelos.pid}), 202
    except Exception as e:
        print(f"❌ Error en /modelos: {e}")
        return jsonify({'status': 'error', 'mensaje': 'No se pudo iniciar el entrenamiento', 'detalle': str(e)}), 500


@app.route('/api/estado-modelos')
def estado_modelos():
    """Devuelve el estado del entrenamiento sin bloquear la página."""
    global proceso_modelos
    if proceso_modelos is None:
        return jsonify({'status': 'idle'})

    codigo = proceso_modelos.poll()
    if codigo is None:
        return jsonify({'status': 'processing', 'mensaje': '⏳ Entrenamiento en curso'})

    stdout, stderr = proceso_modelos.communicate()
    proceso_modelos = None
    if codigo != 0:
        detalle = stderr.strip() or stdout.strip() or 'El entrenamiento terminó con error'
        return jsonify({'status': 'error', 'mensaje': 'No se pudieron entrenar los modelos', 'detalle': detalle}), 500

    archivos = sorted(archivo.name for archivo in DATA_DIR.glob('*') if archivo.is_file())
    return jsonify({
        'status': 'success',
        'mensaje': '✅ Modelos entrenados exitosamente',
        'ruta': str(PROJECT_ROOT / 'modelos'),
        'archivos': archivos
    })


@app.route('/eliminar')
def eliminar():
    """Elimina los gráficos generados y el informe PDF."""
    try:
        pdf_path = PROJECT_ROOT / 'informes' / 'Informe_Tecnico.pdf'
        if pdf_path.exists():
            pdf_path.unlink()

        for grafico in DATA_DIR.glob('*.png'):
            grafico.unlink()

        return jsonify({
            'status': 'success',
            'mensaje': '✅ Datos eliminados correctamente'
        })
    except Exception as e:
        print(f"❌ Error en /eliminar: {e}")
        return jsonify({'status': 'error', 'detalle': str(e)}), 500


@app.route('/test')
def test_page():
    """Página de prueba para verificar que funciona"""
    try:
        print("📄 GET /test - Sirviendo test.html")
        return render_template('test.html')
    except Exception as e:
        print(f"❌ Error en test: {e}")
        return f"<h1>Error: {e}</h1>", 500


# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def not_found(error):
    """Manejador 404"""
    return jsonify({'error': 'No encontrado'}), 404


@app.errorhandler(500)
def server_error(error):
    """Manejador 500"""
    return jsonify({'error': f'Error del servidor: {error}'}), 500


# ============================================
# MAIN
# ============================================

if __name__ == '__main__':
    print("="*70)
    print("🌐 SERVIDOR ESCUCHANDO:")
    print("="*70)
    print("📍 URL: http://127.0.0.1:5000")
    print("📍 Presiona Ctrl+C para detener")
    print("="*70 + "\n")

    # Mostrar archivos estáticos disponibles
    print("📁 Archivos estáticos disponibles:")
    for css in STATIC_DIR.glob("css/*.css"):
        print(f"   ✓ /static/css/{css.name}")
    for js in STATIC_DIR.glob("js/*.js"):
        print(f"   ✓ /static/js/{js.name}")
    
    print("\n📊 Endpoints API disponibles:")
    print("   ✓ GET /api/métricas - Métricas de modelos")
    print("   ✓ GET /api/gráficos - Gráficos disponibles")
    print("   ✓ GET /resultados - Generar análisis")
    print("   ✓ GET /informes - Generar informe")
    print("   ✓ GET /modelos - Entrenar modelos")
    print("   ✓ GET /health - Health check")
    print()

    try:
        app.run(
            host='127.0.0.1',
            port=5000,
            debug=True,
            use_reloader=False
        )
    except KeyboardInterrupt:
        print("\n\n✅ Servidor detenido correctamente")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
