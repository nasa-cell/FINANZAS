"""
Utilidades para monitoreo de rendimiento y optimización.
Analiza tiempos de ejecución y detecta cuellos de botella.
"""

import time
import json
from functools import wraps
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Callable
import sys

# Obtener la ruta de logs desde settings
try:
    from config.settings import LOGS_DIR
except ImportError:
    LOGS_DIR = Path(__file__).parent.parent / "logs"

LOGS_DIR.mkdir(parents=True, exist_ok=True)
PERFORMANCE_LOG = LOGS_DIR / "performance.json"


class MonitorRendimiento:
    """Monitorea y registra el rendimiento de funciones."""

    def __init__(self):
        self.tiempos = {}
        self.cargar_historico()

    def cargar_historico(self):
        """Carga el historial anterior de tiempos."""
        if PERFORMANCE_LOG.exists():
            try:
                with open(PERFORMANCE_LOG, 'r', encoding='utf-8') as f:
                    self.tiempos = json.load(f)
            except Exception as e:
                print(f"⚠️ No se pudo cargar historico: {e}")
                self.tiempos = {}

    def guardar_historico(self):
        """Guarda el historial de tiempos."""
        try:
            with open(PERFORMANCE_LOG, 'w', encoding='utf-8') as f:
                json.dump(self.tiempos, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ No se pudo guardar historico: {e}")

    def registrar(self, nombre_funcion: str, tiempo_segundos: float, detalles: str = ""):
        """Registra el tiempo de ejecución de una función."""
        timestamp = datetime.now().isoformat()
        if nombre_funcion not in self.tiempos:
            self.tiempos[nombre_funcion] = []

        registro = {
            "timestamp": timestamp,
            "duracion_segundos": round(tiempo_segundos, 3),
            "detalles": detalles
        }
        self.tiempos[nombre_funcion].append(registro)
        self.guardar_historico()

        return tiempo_segundos

    def obtener_estadisticas(self, nombre_funcion: str = None) -> Dict[str, Any]:
        """Obtiene estadísticas de rendimiento."""
        if nombre_funcion:
            if nombre_funcion not in self.tiempos:
                return {}
            tiempos = [r['duracion_segundos'] for r in self.tiempos[nombre_funcion]]
        else:
            tiempos = []
            for registros in self.tiempos.values():
                tiempos.extend([r['duracion_segundos'] for r in registros])

        if not tiempos:
            return {}

        return {
            "total": sum(tiempos),
            "promedio": sum(tiempos) / len(tiempos),
            "minimo": min(tiempos),
            "maximo": max(tiempos),
            "muestras": len(tiempos)
        }

    def generar_reporte(self) -> str:
        """Genera un reporte de rendimiento."""
        reporte = "=" * 60 + "\n"
        reporte += "📊 REPORTE DE RENDIMIENTO\n"
        reporte += "=" * 60 + "\n\n"

        for nombre_funcion, registros in self.tiempos.items():
            tiempos = [r['duracion_segundos'] for r in registros]
            if tiempos:
                promedio = sum(tiempos) / len(tiempos)
                total = sum(tiempos)
                reporte += f"🔹 {nombre_funcion}\n"
                reporte += f"   ⏱️  Total: {total:.2f}s | Promedio: {promedio:.2f}s\n"
                reporte += f"   📈 Min: {min(tiempos):.2f}s | Max: {max(tiempos):.2f}s\n"
                reporte += f"   📊 Muestras: {len(tiempos)}\n\n"

        return reporte


# Instancia global
monitor = MonitorRendimiento()


def medir_tiempo(nombre_funcion: str = None):
    """Decorador que mide el tiempo de ejecución de una función."""
    def decorador(func: Callable) -> Callable:
        @wraps(func)
        def envoltura(*args, **kwargs):
            inicio = time.time()
            nombre = nombre_funcion or func.__name__

            try:
                resultado = func(*args, **kwargs)
                duracion = time.time() - inicio

                # Registrar tiempo
                detalles = f"Exitoso | Args: {len(args)} | Kwargs: {len(kwargs)}"
                monitor.registrar(nombre, duracion, detalles)

                # Mostrar en consola si es lento
                if duracion > 5:
                    print(f"⏱️  {nombre}: {duracion:.2f}s (puede optimizarse)")

                return resultado

            except Exception as e:
                duracion = time.time() - inicio
                nombre = nombre_funcion or func.__name__
                monitor.registrar(nombre, duracion, f"Error: {str(e)}")
                raise

        return envoltura
    return decorador


class MedidorContexto:
    """Context manager para medir tiempo de bloques de código."""

    def __init__(self, nombre: str, mostrar_detalles: bool = True):
        self.nombre = nombre
        self.mostrar_detalles = mostrar_detalles
        self.inicio = None
        self.duracion = 0

    def __enter__(self):
        self.inicio = time.time()
        if self.mostrar_detalles:
            print(f"⏳ Iniciando: {self.nombre}...", end=" ", flush=True)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.duracion = time.time() - self.inicio
        monitor.registrar(self.nombre, self.duracion, f"Exitoso" if exc_type is None else f"Error: {exc_type.__name__}")

        if self.mostrar_detalles:
            if exc_type is None:
                print(f"✅ {self.duracion:.2f}s")
            else:
                print(f"❌ Error después de {self.duracion:.2f}s")

        return False


def imprimir_reporte_rendimiento():
    """Imprime el reporte de rendimiento en la consola."""
    print("\n" + monitor.generar_reporte())
