"""Configuración del modelo de pronóstico de demanda."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class DemandForecastConfig:
    """Parámetros del modelo demand forecast."""

    # Feature engineering
    lookback_days: int = 7  # Histórico para features
    lag_features: list[int] = None  # Lags: [1, 7, 14]
    rolling_windows: list[int] = None  # Ventanas: [3, 7]

    # XGBoost hyperparameters
    n_estimators: int = 100
    max_depth: int = 6
    learning_rate: float = 0.1
    subsample: float = 0.8
    colsample_bytree: float = 0.8
    reg_alpha: float = 0.1  # L1 regularization
    reg_lambda: float = 1.0  # L2 regularization
    min_child_weight: int = 1

    # Training
    test_split: float = 0.2  # 80/20 train/test
    random_state: int = 42

    # Data processing
    min_samples_per_sku_store: int = 10  # Mínimo histórico para entrenar
    forecast_horizon: int = 1  # Día siguiente

    def __post_init__(self):
        """Inicializar valores por defecto para listas."""
        if self.lag_features is None:
            self.lag_features = [1, 7, 14]
        if self.rolling_windows is None:
            self.rolling_windows = [3, 7]


# Configuración por defecto (track FREE, local)
DEFAULT_CONFIG = DemandForecastConfig()

# Configuración para producción (track PAID)
PRODUCTION_CONFIG = DemandForecastConfig(
    lookback_days=30,
    n_estimators=200,
    max_depth=8,
    learning_rate=0.05,
)
