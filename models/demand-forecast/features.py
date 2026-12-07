"""Feature engineering para pronóstico de demanda."""

from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from .config import DemandForecastConfig


def create_features(
    transactions: pd.DataFrame,
    inventory: pd.DataFrame,
    store_traffic: pd.DataFrame,
    config: DemandForecastConfig,
    target_date: datetime = None,
) -> pd.DataFrame:
    """
    Crea features de demanda a partir de transacciones, inventario y tráfico.

    Args:
        transactions: DataFrame con columnas [event_ts, store_id, product_id, quantity, unit_price]
        inventory: DataFrame con columnas [snapshot_date, store_id, product_id, on_hand]
        store_traffic: DataFrame con columnas [sale_date, store_id, traffic_7d]
        config: Configuración del modelo
        target_date: Fecha objetivo (default: hoy)

    Returns:
        DataFrame con features [store_id, product_id, date, demand_qty, ...lags..., ...rolling...]
    """
    if target_date is None:
        target_date = datetime.now().date()

    # 1. Calcular demanda diaria por SKU/tienda
    transactions['date'] = pd.to_datetime(transactions['event_ts']).dt.date
    daily_demand = (
        transactions.groupby(['date', 'store_id', 'product_id'])
        .agg({'quantity': 'sum'})
        .reset_index()
        .rename(columns={'quantity': 'demand_qty'})
    )

    # 2. Crear índice completo (all combinations de store/product/date)
    # Esto evita NaNs causados por falta de ventas (que es información válida)
    stores = daily_demand['store_id'].unique()
    products = daily_demand['product_id'].unique()
    dates = pd.date_range(
        start=daily_demand['date'].min(),
        end=daily_demand['date'].max(),
        freq='D'
    ).date

    full_index = pd.DataFrame(
        [(date, store, product) for date in dates for store in stores for product in products],
        columns=['date', 'store_id', 'product_id']
    )

    daily_demand['date'] = pd.to_datetime(daily_demand['date'])
    full_index['date'] = pd.to_datetime(full_index['date'])

    features = full_index.merge(daily_demand, on=['date', 'store_id', 'product_id'], how='left')
    features['demand_qty'] = features['demand_qty'].fillna(0).astype(int)

    # 3. Features de lag (demand de días anteriores)
    for lag in config.lag_features:
        features[f'demand_lag_{lag}d'] = (
            features.groupby(['store_id', 'product_id'])['demand_qty']
            .shift(lag)
        )

    # 4. Features de rolling average
    for window in config.rolling_windows:
        features[f'demand_rolling_avg_{window}d'] = (
            features.groupby(['store_id', 'product_id'])['demand_qty']
            .transform(lambda x: x.rolling(window=window, min_periods=1).mean())
        )

    # 5. Features de volatilidad (desv est en ventana)
    for window in config.rolling_windows:
        features[f'demand_rolling_std_{window}d'] = (
            features.groupby(['store_id', 'product_id'])['demand_qty']
            .transform(lambda x: x.rolling(window=window, min_periods=1).std().fillna(0))
        )

    # 6. Día de semana
    features['day_of_week'] = features['date'].dt.dayofweek  # 0=Lunes, 6=Domingo

    # 7. Día del mes (para seasonality)
    features['day_of_month'] = features['date'].dt.day

    # 8. Semana del año
    features['week_of_year'] = features['date'].dt.isocalendar().week

    # 9. Features de inventario (on_hand más reciente)
    inventory['snapshot_date'] = pd.to_datetime(inventory['snapshot_date'])
    inventory_latest = (
        inventory.sort_values('snapshot_date')
        .groupby(['store_id', 'product_id'])
        .last()
        .reset_index()
        .rename(columns={'on_hand': 'inventory_on_hand', 'snapshot_date': 'inventory_date'})
        [['store_id', 'product_id', 'inventory_on_hand']]
    )

    features = features.merge(
        inventory_latest,
        on=['store_id', 'product_id'],
        how='left'
    )
    features['inventory_on_hand'] = features['inventory_on_hand'].fillna(0).astype(int)

    # 10. Features de tráfico (últimos 7 días promedio)
    store_traffic['sale_date'] = pd.to_datetime(store_traffic['sale_date'])
    traffic_avg = (
        store_traffic.groupby('store_id')['traffic_7d']
        .mean()
        .reset_index()
        .rename(columns={'traffic_7d': 'store_traffic_avg_7d'})
    )

    features = features.merge(traffic_avg, on='store_id', how='left')
    features['store_traffic_avg_7d'] = features['store_traffic_avg_7d'].fillna(0).astype(int)

    # 11. Fillna en features numéricos (lags que no existen en primeros días)
    numeric_cols = features.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        features[col] = features[col].fillna(0)

    return features


def get_training_features(
    features: pd.DataFrame,
    config: DemandForecastConfig,
) -> tuple[pd.DataFrame, pd.Series]:
    """
    Prepara features y target para entrenamiento.

    Args:
        features: DataFrame con todas las features (output de create_features)
        config: Configuración

    Returns:
        X (features), y (target = demand_qty)
    """
    # Columnas de feature (todo excepto date, demand_qty, y store/product IDs)
    feature_cols = [
        col for col in features.columns
        if col not in ['date', 'demand_qty', 'store_id', 'product_id', 'inventory_date']
    ]

    X = features[feature_cols].copy()
    y = features['demand_qty'].copy()

    # Remover rows con NaN (early days sin suficiente histórico)
    mask = X.notna().all(axis=1) & y.notna()
    X = X[mask].reset_index(drop=True)
    y = y[mask].reset_index(drop=True)

    return X, y, feature_cols


def get_inference_features(
    features: pd.DataFrame,
    config: DemandForecastConfig,
) -> pd.DataFrame:
    """
    Prepara features para inferencia (sin target).

    Args:
        features: DataFrame con todas las features
        config: Configuración

    Returns:
        X para inferencia
    """
    X, _, _ = get_training_features(features, config)
    return X
