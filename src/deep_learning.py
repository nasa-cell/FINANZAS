"""Entrena un modelo de red neuronal con TensorFlow/Keras.

Este módulo prepara los datos, define la arquitectura de la red y guarda métricas y gráficos
de entrenamiento para evaluar la calidad del modelo.
"""

import os
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf  # type: ignore[import]
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

try:
    from src.preprocesamiento import dividir_train_test_temporal
except ImportError:
    from preprocesamiento import dividir_train_test_temporal


def entrenar_modelo_tensorflow(X, y, resultados_dir: str, modelos_dir: str, fechas=None):
    """Entrena un modelo de red neuronal con TensorFlow/Keras y guarda métricas y gráficos."""
    # Prepara el entorno y los directorios donde se guardarán resultados y modelos.
    os.makedirs(resultados_dir, exist_ok=True)
    os.makedirs(modelos_dir, exist_ok=True)

    if fechas is not None:
        # División cronológica (ver dividir_train_test_temporal): evita mezclar días muy
        # cercanos entre train y test, que inflaría artificialmente el desempeño.
        X_train_raw, X_test_raw, y_train, y_test = dividir_train_test_temporal(X, y, fechas, test_size=0.2)
    else:
        X_train_raw, X_test_raw, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    # El escalador se ajusta solo con entrenamiento para no filtrar estadísticas del test.
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train_raw)
    X_test = scaler.transform(X_test_raw)
    input_dim = X_train.shape[1]
    
    # Calcular pesos de clases para balanceo automático
    from sklearn.utils.class_weight import compute_class_weight
    clases = np.unique(y_train)
    pesos = compute_class_weight('balanced', classes=clases, y=y_train)
    class_weight_dict = {i: pesos[i] for i in range(len(clases))}
    
    # Construye una arquitectura compacta: con ~30 características y una señal débil
    # (dirección diaria de precio), una red grande (256-128-64) sobre-regulariza y no
    # generaliza mejor que una más pequeña; se prioriza una red angosta y poco profunda.
    modelo = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(input_dim,)),
            tf.keras.layers.Dense(64, activation="relu", kernel_regularizer=tf.keras.regularizers.l2(0.001)),
            tf.keras.layers.BatchNormalization(),
            tf.keras.layers.Dropout(0.3),
            tf.keras.layers.Dense(32, activation="relu", kernel_regularizer=tf.keras.regularizers.l2(0.001)),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.Dense(16, activation="relu"),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ]
    )

    modelo.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.0005),
        loss="binary_crossentropy",
        metrics=["accuracy", tf.keras.metrics.Precision(), tf.keras.metrics.Recall()]
    )

    # Early stopping para evitar overfitting, monitoreando accuracy de validación
    # (con una señal tan débil, val_loss puede seguir bajando mientras accuracy no mejora).
    early_stop = tf.keras.callbacks.EarlyStopping(
        monitor='val_accuracy',
        patience=20,
        restore_best_weights=True,
        verbose=0
    )
    reduce_lr = tf.keras.callbacks.ReduceLROnPlateau(
        monitor='val_loss', factor=0.5, patience=8, min_lr=1e-5, verbose=0
    )

    # Entrena el modelo en lotes y guarda el historial de entrenamiento.
    history = modelo.fit(
        X_train,
        y_train,
        validation_split=0.2,
        epochs=150,
        batch_size=32,
        class_weight=class_weight_dict,
        callbacks=[early_stop, reduce_lr],
        verbose=0,
    )

    resultados = modelo.evaluate(X_test, y_test, verbose=0)
    loss, accuracy = resultados[0], resultados[1]

    ruta_modelo = os.path.join(modelos_dir, "modelo_tensorflow.h5")
    modelo.save(ruta_modelo)

    # Grafica la evolución de la precisión de entrenamiento y validación.
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(history.history["accuracy"], label="Train accuracy")
    ax.plot(history.history["val_accuracy"], label="Validation accuracy")
    ax.set_title("TensorFlow/Keras Accuracy")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Accuracy")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "tensorflow_accuracy.png"))
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(history.history["loss"], label="Train loss")
    ax.plot(history.history["val_loss"], label="Validation loss")
    ax.set_title("TensorFlow/Keras Loss")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Loss")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(resultados_dir, "tensorflow_loss.png"))
    plt.close(fig)

    return {
        "nombre": "TensorFlow",
        "ruta": ruta_modelo,
        "accuracy": float(accuracy),
        "loss": float(loss),
        "epochs": len(history.history["accuracy"]),
    }
