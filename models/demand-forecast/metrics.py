"""
Evaluation metrics for demand forecast model.

Metrics:
- MAE (Mean Absolute Error): Average prediction error
- RMSE (Root Mean Squared Error): Penalizes large errors
- MAPE (Mean Absolute Percentage Error): Error as percentage of actual
- R² (Coefficient of Determination): How well model explains variance
"""

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    Mean Absolute Error.
    
    Average of absolute differences between predicted and actual values.
    
    Units: Same as y (e.g., units of products)
    Lower is better.
    
    Example:
        y_true = [5, 3, 8, 2]
        y_pred = [4, 4, 7, 3]
        mae = (|5-4| + |3-4| + |8-7| + |2-3|) / 4 = 1.0
    """
    return float(mean_absolute_error(y_true, y_pred))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    Root Mean Squared Error.
    
    Square root of average squared differences.
    Penalizes large errors more than MAE.
    
    Units: Same as y (e.g., units of products)
    Lower is better.
    
    Example:
        y_true = [5, 3, 8, 2]
        y_pred = [4, 4, 7, 3]
        mse = ((5-4)² + (3-4)² + (8-7)² + (2-3)²) / 4 = 1.0
        rmse = √1.0 = 1.0
    """
    mse = mean_squared_error(y_true, y_pred)
    return float(np.sqrt(mse))


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    Mean Absolute Percentage Error.
    
    Average of absolute percentage differences.
    Useful when you care about relative error (10% off is bad if actual is 5).
    
    Units: Percentage (0-100)
    Lower is better.
    
    Warning: Undefined when y_true contains 0. We add small epsilon to avoid division by zero.
    
    Example:
        y_true = [5, 3, 8, 2]
        y_pred = [4, 4, 7, 3]
        errors = [|5-4|/5, |3-4|/3, |8-7|/8, |2-3|/2]
               = [0.2, 0.33, 0.125, 0.5]
        mape = 0.289 * 100 = 28.9%
    """
    epsilon = 1e-10
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    # Avoid division by zero
    mask = y_true != 0
    if mask.sum() == 0:
        return 0.0
    
    return float(100 * np.mean(np.abs((y_true[mask] - y_pred[mask]) / (y_true[mask] + epsilon))))


def r2(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """
    R² (Coefficient of Determination).
    
    How well the model explains the variance in the data.
    
    Units: 0 to 1 (or negative if model is worse than mean baseline)
    Higher is better.
    
    - R² = 1.0: Perfect predictions
    - R² = 0.5: Explains 50% of variance
    - R² = 0.0: Predictions = mean (no better than predicting average)
    - R² < 0.0: Worse than predicting the mean
    
    Example:
        y_true = [5, 3, 8, 2]
        y_pred = [4, 4, 7, 3]
        y_mean = 4.5
        
        SS_tot = sum((y_true - y_mean)²) = 2.5 + 2.25 + 12.25 + 6.25 = 23.25
        SS_res = sum((y_true - y_pred)²) = 1 + 1 + 1 + 1 = 4
        
        R² = 1 - (SS_res / SS_tot) = 1 - (4 / 23.25) = 0.828
    """
    return float(r2_score(y_true, y_pred))


def mean_absolute_percentage_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Alias for mape()."""
    return mape(y_true, y_pred)


def evaluate_model(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    """
    Calculate all metrics at once.
    
    Returns:
        dict with keys: mae, rmse, mape, r2
    """
    return {
        'mae': mae(y_true, y_pred),
        'rmse': rmse(y_true, y_pred),
        'mape': mape(y_true, y_pred),
        'r2': r2(y_true, y_pred),
    }


def print_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> None:
    """Pretty print all metrics."""
    metrics = evaluate_model(y_true, y_pred)
    
    print("\n" + "="*50)
    print("📊 MODEL EVALUATION METRICS")
    print("="*50)
    print(f"MAE  (Mean Absolute Error):        {metrics['mae']:8.4f} units")
    print(f"RMSE (Root Mean Squared Error):    {metrics['rmse']:8.4f} units")
    print(f"MAPE (Mean Absolute % Error):      {metrics['mape']:8.2f}%")
    print(f"R²   (Coefficient of Determination): {metrics['r2']:8.4f}")
    print("="*50)
    print("Guide:")
    print("  • MAE/RMSE: Smaller is better")
    print("  • MAPE: 0-10% = excellent, 10-20% = good, >20% = poor")
    print("  • R²: 1.0 = perfect, 0.5 = explains 50%, 0 = baseline mean")
    print("="*50 + "\n")
