"""Entrena y evalúa modelos de clasificación usando Scikit-learn.

Este módulo define los clasificadores a probar, entrena cada uno sobre el dataset preparado,
compara métricas de validación cruzada y guarda el mejor modelo junto con sus resultados.
"""

import os
import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.model_selection import train_test_split, KFold, cross_validate
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, roc_curve, auc
from sklearn.preprocessing import StandardScaler

try:
    from src.preprocesamiento import dividir_train_test_temporal
except ImportError:
    from preprocesamiento import dividir_train_test_temporal


def construir_modelos_scikit():
    """Construye la colección de modelos de clasificación que debe entrenarse."""
    # Define el conjunto de clasificadores a evaluar en el pipeline con mejores hiperparámetros.
    modelos = {
        "Logistic Regression": LogisticRegression(max_iter=2000, C=0.1, class_weight='balanced', random_state=42, solver='lbfgs'),
        "Decision Tree": DecisionTreeClassifier(max_depth=10, min_samples_split=5, min_samples_leaf=2, class_weight='balanced', random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=200, max_depth=15, min_samples_split=5, min_samples_leaf=2, class_weight='balanced', random_state=42),
        "KNN": KNeighborsClassifier(n_neighbors=3, weights='distance'),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=200, learning_rate=0.05, max_depth=5, min_samples_split=5, random_state=42),
    }
    if len(modelos) < 5:
        raise ValueError("El pipeline requiere al menos 5 modelos de clasificación para el entrenamiento completo.")
    return modelos


def entrenar_modelos_scikit(X, y, resultados_dir: str, modelos_dir: str, fechas=None):
    """Entrena modelos de clasificación binaria y guarda métricas, gráficos y el mejor modelo."""
    os.makedirs(resultados_dir, exist_ok=True)
    os.makedirs(modelos_dir, exist_ok=True)

    if fechas is not None:
        # División cronológica: el test siempre son los días más recientes, nunca mezclados
        # con el entrenamiento (evita el look-ahead bias de una división aleatoria).
        X_train_raw, X_test_raw, y_train, y_test = dividir_train_test_temporal(X, y, fechas, test_size=0.2)
    else:
        X_train_raw, X_test_raw, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y,
        )

    # El escalador se ajusta solo con entrenamiento: usar todo X (incluyendo test) para fijar
    # media y desviación filtraría estadísticas del futuro hacia el pasado.
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train_raw)
    X_test = scaler.transform(X_test_raw)

    modelos = construir_modelos_scikit()

    mejor_score = -1.0
    mejor_modelo = None
    resumen = []
    cv = KFold(n_splits=5, shuffle=True, random_state=42)

    for nombre, modelo in modelos.items():
        print(f"  Entrenando {nombre}...")
        # Evalúa el modelo con validación cruzada antes de ajustarlo completamente.
        resultados_cv = cross_validate(
            modelo,
            X_train,
            y_train,
            cv=cv,
            scoring=["accuracy", "precision", "recall", "f1"],
            return_train_score=False,
        )
        modelo.fit(X_train, y_train)
        y_pred = modelo.predict(X_test)
        y_prob = modelo.predict_proba(X_test)[:, 1] if hasattr(modelo, "predict_proba") else modelo.decision_function(X_test)

        # Guarda las métricas de desempeño para el modelo actual.
        statistics = {
            "modelo": nombre,
            "accuracy": accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, zero_division=0),
            "recall": recall_score(y_test, y_pred, zero_division=0),
            "f1": f1_score(y_test, y_pred, zero_division=0),
            "roc_auc": auc(*roc_curve(y_test, y_prob)[:2]),
            "cv_accuracy": np.mean(resultados_cv["test_accuracy"]),
            "cv_precision": np.mean(resultados_cv["test_precision"]),
            "cv_recall": np.mean(resultados_cv["test_recall"]),
            "cv_f1": np.mean(resultados_cv["test_f1"]),
        }
        resumen.append(statistics)

        if statistics["f1"] > mejor_score:
            mejor_score = statistics["f1"]
            mejor_modelo = modelo
            mejor_modelo_nombre = nombre
            mejor_pred = y_pred
            mejor_y_prob = y_prob

    resumen_df = pd.DataFrame(resumen)
    resumen_df.to_csv(os.path.join(resultados_dir, "resumen_modelos_scikit.csv"), index=False)

    # Dibuja la curva ROC comparativa de todos los modelos evaluados.

    figura, ejes = plt.subplots(figsize=(8, 6))
    for entrada in resumen:
        fpr, tpr, _ = roc_curve(y_test, modelos[entrada["modelo"]].predict_proba(X_test)[:, 1] if hasattr(modelos[entrada["modelo"]], "predict_proba") else modelos[entrada["modelo"]].decision_function(X_test))
        ejes.plot(fpr, tpr, label=f"{entrada['modelo']} (AUC={entrada['roc_auc']:.2f})")
    ejes.plot([0, 1], [0, 1], color="gray", linestyle="--")
    ejes.set_title("Curvas ROC - Modelos Scikit-learn")
    ejes.set_xlabel("FPR")
    ejes.set_ylabel("TPR")
    ejes.legend(loc="lower right")
    figura.tight_layout()
    figura.savefig(os.path.join(resultados_dir, "roc_scikit.png"))
    plt.close(figura)

    matriz = confusion_matrix(y_test, mejor_modelo.predict(X_test))
    fig, ax = plt.subplots(figsize=(5, 4))
    cax = ax.matshow(matriz, cmap="Blues")
    fig.colorbar(cax)
    ax.set_title(f"Matriz de Confusión - {mejor_modelo_nombre}")
    ax.set_xlabel("Predicción")
    ax.set_ylabel("Verdadero")
    for (i, j), valor in np.ndenumerate(matriz):
        ax.text(j, i, f"{valor}", ha="center", va="center", color="white")
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "confusion_scikit.png"))
    plt.close(fig)

    ruta_modelo = os.path.join(modelos_dir, "mejor_modelo_scikit.pkl")
    joblib.dump({"modelo": mejor_modelo, "scaler": scaler, "nombre": mejor_modelo_nombre}, ruta_modelo)

    return resumen_df, {"nombre": mejor_modelo_nombre, "ruta": ruta_modelo, "metricas": resumen_df.loc[resumen_df["modelo"] == mejor_modelo_nombre].to_dict(orient="records")[0]}
