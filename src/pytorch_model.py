"""Define y entrena un modelo de clasificación binaria con PyTorch.

Este módulo implementa el dataset personalizado, la red neuronal y el proceso de entrenamiento
para comparar los resultados con otros modelos de la pipeline.
"""

import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.preprocessing import StandardScaler

try:
    from src.preprocesamiento import dividir_train_test_temporal
except ImportError:
    from preprocesamiento import dividir_train_test_temporal


class MercadoDataset(Dataset):
    """Dataset personalizado para datos de mercado en PyTorch."""
    # Convierte los arrays de NumPy en tensores de PyTorch para entrenamiento.
    def __init__(self, X, y):
        if hasattr(X, "values"):
            X = X.values
        if hasattr(y, "values"):
            y = y.values
        self.X = torch.tensor(X, dtype=torch.float32)
        self.y = torch.tensor(y, dtype=torch.float32).unsqueeze(1)

    def __len__(self):
        return len(self.y)

    def __getitem__(self, idx):
        return self.X[idx], self.y[idx]


class ModeloPyTorch(nn.Module):
    def __init__(self, input_dim):
        super(ModeloPyTorch, self).__init__()
        # Define una red neuronal densa simple para clasificación binaria.
        self.red = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid(),
        )

    def forward(self, x):
        return self.red(x)


def entrenar_modelo_pytorch(X, y, resultados_dir: str, modelos_dir: str, fechas=None):
    os.makedirs(resultados_dir, exist_ok=True)
    os.makedirs(modelos_dir, exist_ok=True)

    if fechas is not None:
        # División cronológica (ver dividir_train_test_temporal): evita mezclar días muy
        # cercanos entre train y test, que inflaría artificialmente el desempeño.
        X_train_raw, X_test_raw, y_train, y_test = dividir_train_test_temporal(X, y, fechas, test_size=0.2)
    else:
        X_train_raw, X_test_raw, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    # Escala los datos ajustando el escalador solo con entrenamiento.
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train_raw)
    X_test = scaler.transform(X_test_raw)
    train_dataset = MercadoDataset(X_train, y_train)
    test_dataset = MercadoDataset(X_test, y_test)

    train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=64)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = ModeloPyTorch(X.shape[1]).to(device)
    criterion = nn.BCELoss()
    optimizer = optim.Adam(model.parameters(), lr=1e-3)

    model.train()
    # Bucle de entrenamiento por épocas.
    for epoch in range(20):
        for X_batch, y_batch in train_loader:
            X_batch, y_batch = X_batch.to(device), y_batch.to(device)
            optimizer.zero_grad()
            outputs = model(X_batch)
            loss = criterion(outputs, y_batch)
            loss.backward()
            optimizer.step()

    model.eval()
    # Evaluación del modelo sin cálculo de gradientes.
    y_true = []
    y_pred = []
    with torch.no_grad():
        for X_batch, y_batch in test_loader:
            X_batch = X_batch.to(device)
            outputs = model(X_batch).cpu().flatten()
            preds = (outputs >= 0.5).int().numpy()
            y_pred.extend(preds.tolist())
            y_true.extend(y_batch.flatten().numpy().tolist())

    accuracy = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    ruta_modelo = os.path.join(modelos_dir, "modelo_pytorch.pth")
    torch.save(model.state_dict(), ruta_modelo)

    return {
        "nombre": "PyTorch",
        "ruta": ruta_modelo,
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
    }
