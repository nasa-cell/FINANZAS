#!/usr/bin/env python3
"""
Servidor Flask del dashboard de predicción financiera.
"""

import os
import sys
from pathlib import Path

# Rutas
APP_DIR = Path(__file__).parent
PROJECT_DIR = APP_DIR.parent

print("\n" + "="*60)
print("🚀 INICIANDO SERVIDOR")
print("="*60)

# Verificar Flask
try:
    from flask import Flask, render_template_string, send_from_directory
    print("✅ Flask disponible")
except ImportError:
    print("❌ Flask no instalado. Instalando...")
    os.system(f"{sys.executable} -m pip install flask flask-cors")
    from flask import Flask, render_template_string, send_from_directory

# Crear app
app = Flask(__name__, static_folder=str(PROJECT_DIR / "static"))

# HTML INLINE - Sin problemas de rutas
HTML_CONTENIDO = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sistema de Predicción Financiera Pro</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }

        body {
            font-family: 'Inter', 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #112240 100%);
            color: #f8fafc;
            min-height: 100vh;
        }

        .header {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            height: 80px;
            background: rgba(15, 23, 42, 0.95);
            border-bottom: 1px solid rgba(14, 165, 233, 0.2);
            z-index: 100;
            display: flex;
            align-items: center;
            padding: 0 30px;
        }

        .logo {
            font-size: 2.5rem;
            margin-right: 20px;
        }

        .header-text h1 {
            font-size: 1.8rem;
            background: linear-gradient(135deg, #0ea5e9, #d946ef);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
        }

        .header-text p {
            font-size: 0.9rem;
            color: #cbd5e1;
            margin: 0;
        }

        .status {
            margin-left: auto;
            display: flex;
            align-items: center;
            gap: 10px;
            background: rgba(255, 255, 255, 0.05);
            padding: 8px 15px;
            border-radius: 20px;
            border: 1px solid rgba(14, 165, 233, 0.2);
        }

        .status-dot {
            width: 10px;
            height: 10px;
            background: #10b981;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .container {
            margin-top: 100px;
            padding: 30px;
            max-width: 1200px;
            margin-left: auto;
            margin-right: auto;
        }

        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .card {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(14, 165, 233, 0.2);
            border-radius: 15px;
            padding: 20px;
            backdrop-filter: blur(10px);
            transition: all 0.3s;
        }

        .card:hover {
            background: rgba(14, 165, 233, 0.1);
            border-color: #0ea5e9;
            transform: translateY(-5px);
        }

        .card-icon {
            font-size: 2.5rem;
            margin-bottom: 15px;
        }

        .card h3 {
            font-size: 1.2rem;
            margin-bottom: 10px;
            color: #f8fafc;
        }

        .card p {
            font-size: 2rem;
            font-weight: 700;
            background: linear-gradient(135deg, #0ea5e9, #d946ef);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }

        .card-desc {
            font-size: 0.9rem;
            color: #cbd5e1;
        }

        .sidebar {
            position: fixed;
            left: 0;
            top: 100px;
            width: 250px;
            height: calc(100vh - 100px);
            background: rgba(255, 255, 255, 0.02);
            border-right: 1px solid rgba(14, 165, 233, 0.1);
            padding: 20px;
            overflow-y: auto;
        }

        .nav-section h3 {
            font-size: 0.75rem;
            text-transform: uppercase;
            color: #cbd5e1;
            margin-bottom: 15px;
            margin-top: 20px;
            letter-spacing: 0.1em;
        }

        .nav-btn {
            display: block;
            width: 100%;
            padding: 12px 15px;
            background: transparent;
            border: 1px solid transparent;
            color: #cbd5e1;
            border-radius: 8px;
            margin-bottom: 8px;
            cursor: pointer;
            font-size: 0.95rem;
            transition: all 0.2s;
            text-align: left;
        }

        .nav-btn:hover {
            background: rgba(14, 165, 233, 0.1);
            border-color: #0ea5e9;
            color: #0ea5e9;
        }

        .nav-btn.active {
            background: linear-gradient(135deg, rgba(14, 165, 233, 0.2), rgba(217, 70, 239, 0.2));
            border-color: #0ea5e9;
            color: #0ea5e9;
            font-weight: 600;
        }

        .main-content {
            margin-left: 280px;
        }

        .section {
            display: none;
        }

        .section.active {
            display: block;
        }

        .monitor {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(14, 165, 233, 0.2);
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 30px;
        }

        .monitor h3 {
            margin-bottom: 15px;
            color: #f8fafc;
        }

        .btn-group {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }

        .btn {
            padding: 15px;
            border: none;
            border-radius: 10px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            text-align: center;
        }

        .btn-primary {
            background: linear-gradient(135deg, #0ea5e9, #06b6d4);
            color: white;
        }

        .btn-primary:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 25px rgba(14, 165, 233, 0.3);
        }

        .btn-secondary {
            background: linear-gradient(135deg, #d946ef, #c2185b);
            color: white;
        }

        .btn-secondary:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 25px rgba(217, 70, 239, 0.3);
        }

        .btn-success {
            background: linear-gradient(135deg, #10b981, #059669);
            color: white;
        }

        .btn-success:hover {
            transform: translateY(-3px);
            box-shadow: 0 10px 25px rgba(16, 185, 129, 0.3);
        }

        .status-message {
            padding: 15px;
            background: rgba(16, 185, 129, 0.1);
            border-left: 3px solid #10b981;
            border-radius: 5px;
            color: #10b981;
            margin-bottom: 15px;
        }

        @media (max-width: 768px) {
            .sidebar {
                display: none;
            }

            .main-content {
                margin-left: 0;
            }
        }
    </style>
</head>
<body>
    <!-- Header -->
    <div class="header">
        <div class="logo">📊</div>
        <div class="header-text">
            <h1>Finance Prediction Pro</h1>
            <p>Sistema Inteligente de Análisis Financiero</p>
        </div>
        <div class="status">
            <div class="status-dot"></div>
            <span>Conectado</span>
        </div>
    </div>

    <!-- Sidebar -->
    <div class="sidebar">
        <div class="nav-section">
            <h3>Análisis</h3>
            <button class="nav-btn active" onclick="cambiarSeccion('dashboard', this)">📊 Dashboard</button>
            <button class="nav-btn" onclick="cambiarSeccion('graficos', this)">📈 Gráficos</button>
            <button class="nav-btn" onclick="cambiarSeccion('metricas', this)">📉 Métricas</button>
        </div>

        <div class="nav-section">
            <h3>Procesos</h3>
            <button class="nav-btn" onclick="ejecutarProceso('resultados')">⚙️ Generar Análisis</button>
            <button class="nav-btn" onclick="ejecutarProceso('informes')">📄 Generar Informe</button>
            <button class="nav-btn" onclick="ejecutarProceso('modelos')">🧠 Entrenar Modelos</button>
        </div>

        <div class="nav-section">
            <h3>Utilidades</h3>
            <button class="nav-btn" onclick="ejecutarProceso('eliminar')">🗑️ Limpiar Datos</button>
        </div>
    </div>

    <!-- Main Content -->
    <div class="main-content">
        <div class="container">
            <!-- Dashboard Section -->
            <div class="section active" id="dashboard">
                <div class="monitor">
                    <h3>📊 Dashboard Principal</h3>
                    <p style="color: #cbd5e1; margin: 10px 0;">Bienvenido al sistema de predicción financiera mejorado.</p>
                </div>

                <div class="grid">
                    <div class="card">
                        <div class="card-icon">🧠</div>
                        <h3>Modelos</h3>
                        <p>3</p>
                        <p class="card-desc">ML + DL + PyTorch</p>
                    </div>

                    <div class="card">
                        <div class="card-icon">📊</div>
                        <h3>Activos</h3>
                        <p>8</p>
                        <p class="card-desc">AAPL, MSFT, TSLA...</p>
                    </div>

                    <div class="card">
                        <div class="card-icon">⏱️</div>
                        <h3>Tiempo</h3>
                        <p id="timer">0s</p>
                        <p class="card-desc">Proceso actual</p>
                    </div>

                    <div class="card">
                        <div class="card-icon">✅</div>
                        <h3>Estado</h3>
                        <p id="status-card">Listo</p>
                        <p class="card-desc">Sistema operativo</p>
                    </div>
                </div>

                <div class="monitor">
                    <h3>⚙️ Acciones Disponibles</h3>
                    <div class="btn-group">
                        <button class="btn btn-primary" onclick="ejecutarProceso('resultados')">📊 Generar Análisis</button>
                        <button class="btn btn-secondary" onclick="ejecutarProceso('informes')">📄 Generar Informe</button>
                        <button class="btn btn-success" onclick="ejecutarProceso('modelos')">🧠 Entrenar Modelos</button>
                        <button class="btn btn-primary" onclick="ejecutarProceso('eliminar')">🗑️ Limpiar Datos</button>
                    </div>
                </div>
            </div>

            <!-- Gráficos Section -->
            <div class="section" id="graficos">
                <div class="monitor">
                    <h3>📸 Galería de Gráficos</h3>
                    <p style="color: #cbd5e1;">Ejecuta "Generar Análisis" para generar gráficos.</p>
                </div>
            </div>

            <!-- Métricas Section -->
            <div class="section" id="metricas">
                <div class="monitor">
                    <h3>📈 Métricas de Modelos</h3>
                    <p style="color: #cbd5e1;">Los resultados apareceran después de ejecutar análisis.</p>
                </div>
            </div>
        </div>
    </div>

    <script>
        let timerInterval;
        let seconds = 0;

        function cambiarSeccion(id, element) {
            // Ocultar todas las secciones
            document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));

            // Mostrar sección seleccionada
            document.getElementById(id).classList.add('active');

            // Actualizar botones
            document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
            if (element) element.classList.add('active');
        }

        function ejecutarProceso(proceso) {
            document.getElementById('status-card').textContent = 'Procesando...';
            seconds = 0;

            if (timerInterval) clearInterval(timerInterval);
            timerInterval = setInterval(() => {
                seconds++;
                document.getElementById('timer').textContent = seconds + 's';
            }, 1000);

            alert('⏳ Proceso: ' + proceso + '\\n\\nEsto ejecutaría el análisis en producción.\\n\\nDuración estimada: 1-20 minutos según el proceso.');

            clearInterval(timerInterval);
            document.getElementById('status-card').textContent = 'Completado';
        }
    </script>
</body>
</html>
"""

# Rutas
@app.route('/')
def index():
    return render_template_string(HTML_CONTENIDO)

@app.route('/static/<path:path>')
def send_static(path):
    return send_from_directory(str(PROJECT_DIR / "static"), path)

@app.route('/health')
def health():
    return {'status': 'ok'}

print("✅ Rutas configuradas")
print("="*60)
print("📍 Servidor: http://127.0.0.1:5000")
print("="*60 + "\n")

if __name__ == '__main__':
    try:
        print("🌐 INICIANDO SERVIDOR...\n")
        app.run(host='127.0.0.1', port=5000, debug=True, use_reloader=False)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
