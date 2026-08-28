"""
Servidor Flask del Dashboard de Predicción Financiera Pro.
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

from flask import Flask, render_template, jsonify, send_from_directory, send_file
from flask_cors import CORS

# Configurar rutas
PROJECT_ROOT = Path(__file__).parent.parent
STATIC_DIR = PROJECT_ROOT / "static"
TEMPLATES_DIR = PROJECT_ROOT / "templates"
LOGS_DIR = PROJECT_ROOT / "logs"
DATA_DIR = PROJECT_ROOT / "data"
MODELOS_DIR = PROJECT_ROOT / "modelos"
RESULTADOS_DIR = PROJECT_ROOT / "resultados"
INFORMES_DIR = PROJECT_ROOT / "informes"

# Crear carpetas
for carpeta in [STATIC_DIR, TEMPLATES_DIR, LOGS_DIR, DATA_DIR, MODELOS_DIR, RESULTADOS_DIR, INFORMES_DIR]:
    carpeta.mkdir(parents=True, exist_ok=True)

# Crear app Flask
app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path='/static', template_folder=str(TEMPLATES_DIR))
CORS(app)

print("\n" + "="*60)
print("🚀 CONFIGURACIÓN DEL SERVIDOR")
print("="*60)
print(f"📁 PROJECT_ROOT: {PROJECT_ROOT}")
print(f"📁 STATIC_DIR: {STATIC_DIR}")
print(f"📁 TEMPLATES_DIR: {TEMPLATES_DIR}")
print(f"✅ Carpetas creadas/verificadas")
print("="*60 + "\n")


# ============================================
# RUTAS PRINCIPALES
# ============================================

@app.route('/')
def index():
    """Página principal del dashboard"""
    try:
        print("📄 Sirviendo index.html...")
        return render_template('index.html')
    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({'error': f'Error: {str(e)}'}), 500


@app.route('/health')
def health():
    """Estado del servidor"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })


# ============================================
# RUTAS DE PROCESOS
# ============================================

def ejecutar_main_py():
    """Ejecuta main.py del proyecto"""
    try:
        resultado = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / 'main.py')],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=3600
        )
        return resultado.returncode == 0, resultado.stdout, resultado.stderr
    except subprocess.TimeoutExpired:
        return False, '', 'Timeout: proceso tardó demasiado'
    except Exception as e:
        return False, '', str(e)


@app.route('/resultados')
def accion_resultados():
    """Genera resultados del análisis"""
    try:
        print("⚙️  Generando resultados...")
        success, stdout, stderr = ejecutar_main_py()

        if not success:
            return jsonify({'mensaje': 'Error', 'detalle': stderr or stdout}), 500

        # Listar archivos generados
        archivos = []
        if RESULTADOS_DIR.exists():
            archivos = sorted([f.name for f in RESULTADOS_DIR.iterdir() if f.is_file()])

        return jsonify({
            'mensaje': '✅ Resultados generados',
            'ruta': str(RESULTADOS_DIR),
            'archivos': archivos
        })

    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/informes')
def accion_informes():
    """Genera informe PDF"""
    try:
        print("📄 Generando informe...")
        success, stdout, stderr = ejecutar_main_py()

        if not success:
            return jsonify({'mensaje': 'Error', 'detalle': stderr or stdout}), 500

        pdf_path = INFORMES_DIR / 'Informe_Tecnico.pdf'
        return jsonify({
            'mensaje': '✅ Informe generado',
            'ruta': str(pdf_path)
        })

    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/modelos')
def accion_modelos():
    """Entrena modelos"""
    try:
        print("🧠 Entrenando modelos...")
        success, stdout, stderr = ejecutar_main_py()

        if not success:
            return jsonify({'mensaje': 'Error', 'detalle': stderr or stdout}), 500

        archivos = []
        if MODELOS_DIR.exists():
            archivos = sorted([f.name for f in MODELOS_DIR.iterdir() if f.is_file()])

        return jsonify({
            'mensaje': '✅ Modelos entrenados',
            'ruta': str(MODELOS_DIR),
            'archivos': archivos
        })

    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/eliminar')
def accion_eliminar():
    """Limpia datos"""
    try:
        print("🗑️  Limpiando datos...")
        import shutil

        # Eliminar PDF
        pdf_path = INFORMES_DIR / 'Informe_Tecnico.pdf'
        if pdf_path.exists():
            pdf_path.unlink()

        # Limpiar resultados
        if RESULTADOS_DIR.exists():
            shutil.rmtree(RESULTADOS_DIR)
            RESULTADOS_DIR.mkdir(exist_ok=True)

        return jsonify({'mensaje': '✅ Datos eliminados'})

    except Exception as e:
        print(f"❌ Error: {e}")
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
            for archivo in RESULTADOS_DIR.iterdir():
                if archivo.suffix.lower() in ['.png', '.jpg', '.jpeg']:
                    # Copiar a static/data
                    static_data = STATIC_DIR / 'data'
                    static_data.mkdir(parents=True, exist_ok=True)

                    import shutil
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
        print(f"❌ Error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/métricas')
def api_métricas():
    """Obtiene métricas"""
    return jsonify({
        'ml': {},
        'dl': {},
        'nlp': {}
    })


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
    print("\n" + "="*60)
    print("🌐 INICIANDO SERVIDOR")
    print("="*60)
    print("📍 URL: http://127.0.0.1:5000")
    print("📍 Presiona Ctrl+C para detener")
    print("="*60 + "\n")

    app.run(
        host='127.0.0.1',
        port=5000,
        debug=True,
        use_reloader=False
    )
