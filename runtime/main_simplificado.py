import os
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
    print("[1/2] Cargando y preprocesando datos...")
    from src.preprocesamiento import cargar_datos, preprocesar_datos, generar_estadisticas
    panel = cargar_datos(data_dir)
    df_preprocesado = preprocesar_datos(panel, resultados_dir=resultados_dir)
    generar_estadisticas(df_preprocesado, resultados_dir=resultados_dir)

    print("[2/2] Generando visualizaciones...")
    from src.visualizaciones import generar_visualizaciones_globales
    generar_visualizaciones_globales(df_preprocesado, resultados_dir=resultados_dir)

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
