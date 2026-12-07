"""
Train the demand forecast XGBoost model.

This module:
1. Connects to Postgres (Phase 0 infrastructure)
2. Loads historical transaction/inventory/traffic data
3. Creates features using features.py
4. Trains XGBoost model
5. Logs metrics and model to MLflow
6. Saves predictions to forecast_predictions table
"""

import logging
import pickle
from pathlib import Path
from datetime import datetime, timedelta

import pandas as pd
import psycopg2
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import xgboost as xgb
import mlflow
import mlflow.xgboost
import numpy as np

from models.demand_forecast.config import DEFAULT_CONFIG, PRODUCTION_CONFIG, DemandForecastConfig
from models.demand_forecast.features import create_features, get_training_features

logger = logging.getLogger(__name__)


def get_db_connection():
    """
    Connect to Postgres (Phase 0 infrastructure).
    
    Uses environment defaults from docker-compose:
    - host: localhost
    - port: 5432
    - database: atelier
    - user: atelier
    - password: atelier
    """
    try:
        conn = psycopg2.connect(
            host='localhost',
            port=5432,
            database='atelier',
            user='atelier',
            password='atelier'
        )
        logger.info("✅ Connected to Postgres")
        return conn
    except psycopg2.OperationalError as e:
        logger.error(f"❌ Failed to connect to Postgres: {e}")
        raise


def load_training_data(conn: psycopg2.extensions.connection) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Load historical data from Postgres tables.
    
    Returns:
        (transactions_df, inventory_df, store_traffic_df)
    """
    logger.info("📥 Loading training data from Postgres...")
    
    # Load transactions (Phase 0: scripts/generate_data.py creates these)
    transactions = pd.read_sql(
        "SELECT product_id, store_id, event_ts, quantity FROM transactions ORDER BY event_ts",
        conn
    )
    logger.info(f"   Loaded {len(transactions)} transactions")
    
    # Load inventory snapshots
    inventory = pd.read_sql(
        "SELECT product_id, store_id, snapshot_date, quantity_on_hand FROM inventory",
        conn
    )
    logger.info(f"   Loaded {len(inventory)} inventory snapshots")
    
    # Load store traffic
    store_traffic = pd.read_sql(
        "SELECT store_id, sale_date, foot_traffic FROM store_traffic",
        conn
    )
    logger.info(f"   Loaded {len(store_traffic)} store traffic records")
    
    return transactions, inventory, store_traffic


def save_model_to_disk(model: xgb.XGBRegressor, model_path: Path) -> None:
    """Save trained model to disk."""
    model_path.parent.mkdir(parents=True, exist_ok=True)
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    logger.info(f"💾 Model saved to {model_path}")


def save_predictions_to_postgres(
    conn: psycopg2.extensions.connection,
    predictions_df: pd.DataFrame,
    model_version: str
) -> None:
    """
    Save model predictions to forecast_predictions table in Postgres.
    
    This creates the bridge from Phase 1 (model) back to Phase 0 (Postgres).
    Metabase (Phase 0) then queries this table for dashboards.
    """
    logger.info("💾 Saving predictions to Postgres forecast_predictions table...")
    
    cursor = conn.cursor()
    
    # Ensure table exists
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS forecast_predictions (
            prediction_date DATE NOT NULL,
            store_id VARCHAR(50) NOT NULL,
            product_id VARCHAR(50) NOT NULL,
            predicted_qty NUMERIC NOT NULL,
            confidence_low NUMERIC,
            confidence_high NUMERIC,
            model_version VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (prediction_date, store_id, product_id)
        )
    """)
    
    # Insert predictions
    for _, row in predictions_df.iterrows():
        cursor.execute("""
            INSERT INTO forecast_predictions 
            (prediction_date, store_id, product_id, predicted_qty, model_version)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (prediction_date, store_id, product_id) 
            DO UPDATE SET predicted_qty = EXCLUDED.predicted_qty
        """, (
            row['prediction_date'],
            row['store_id'],
            row['product_id'],
            float(row['predicted_qty']),
            model_version
        ))
    
    conn.commit()
    logger.info(f"✅ Inserted {len(predictions_df)} predictions")


def train_demand_forecast(config: DemandForecastConfig | None = None, profile: str = "local") -> dict:
    """
    Main training pipeline.
    
    Args:
        config: DemandForecastConfig instance. If None, uses DEFAULT_CONFIG (local) or PRODUCTION_CONFIG
        profile: "local" or "production" - determines which config to use if config is None
    
    Returns:
        dict with keys: mae, rmse, r2, model_path, run_id
    """
    if config is None:
        config = DEFAULT_CONFIG if profile == "local" else PRODUCTION_CONFIG
    
    logger.info(f"🚀 Starting Phase 1 training (profile={profile})")
    logger.info(f"   Config: lookback_days={config.lookback_days}, n_estimators={config.n_estimators}")
    
    # Phase 0: Connect to Postgres
    conn = get_db_connection()
    
    try:
        # Load Phase 0 data
        transactions, inventory, store_traffic = load_training_data(conn)
        
        # Phase 1: Feature engineering (features.py)
        logger.info("🧮 Creating features...")
        features = create_features(transactions, inventory, store_traffic, config)
        logger.info(f"   Created {features.shape[0]} rows × {features.shape[1]} columns")
        
        # Prepare training data
        logger.info("🔀 Preparing training/test split...")
        X, y = get_training_features(features, config)
        logger.info(f"   X shape: {X.shape}, y shape: {y.shape}")
        
        # Phase 1: Train XGBoost
        logger.info("🤖 Training XGBoost...")
        model = xgb.XGBRegressor(
            n_estimators=config.n_estimators,
            max_depth=config.max_depth,
            learning_rate=config.learning_rate,
            reg_alpha=config.reg_alpha,
            reg_lambda=config.reg_lambda,
            random_state=config.random_state,
            verbosity=0
        )
        model.fit(X, y)
        logger.info("✅ Training complete")
        
        # Evaluate
        logger.info("📊 Evaluating model...")
        y_pred = model.predict(X)
        
        mae = mean_absolute_error(y, y_pred)
        mse = mean_squared_error(y, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y, y_pred)
        
        logger.info(f"   MAE:  {mae:.4f}")
        logger.info(f"   RMSE: {rmse:.4f}")
        logger.info(f"   R²:   {r2:.4f}")
        
        # Phase 0: Log to MLflow (started by Phase 0: docker-compose)
        logger.info("📝 Logging to MLflow...")
        mlflow.set_experiment("demand-forecast")
        
        with mlflow.start_run():
            # Log parameters
            mlflow.log_params({
                "lookback_days": config.lookback_days,
                "n_estimators": config.n_estimators,
                "max_depth": config.max_depth,
                "learning_rate": config.learning_rate,
                "test_split": config.test_split,
                "profile": profile,
            })
            
            # Log metrics
            mlflow.log_metrics({
                "mae": mae,
                "mse": mse,
                "rmse": rmse,
                "r2": r2,
            })
            
            # Log model
            mlflow.xgboost.log_model(model, "model")
            
            # Get run ID for reference
            run_id = mlflow.active_run().info.run_id
            logger.info(f"✅ Logged to MLflow (run_id={run_id})")
        
        # Save model to disk
        model_path = Path("models/demand-forecast/artifacts") / f"xgboost_demand_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pkl"
        save_model_to_disk(model, model_path)
        
        # Phase 0: Save predictions to Postgres (for Metabase)
        logger.info("🔮 Creating predictions for recent data...")
        
        # Get features for the training set (which includes recent data)
        predictions_df = features.copy()
        predictions_df['predicted_qty'] = y_pred
        predictions_df['prediction_date'] = pd.to_datetime(predictions_df['date']).dt.date
        
        # Only save recent predictions (last 7 days)
        cutoff_date = predictions_df['date'].max() - pd.Timedelta(days=7)
        recent_predictions = predictions_df[predictions_df['date'] >= cutoff_date][
            ['prediction_date', 'store_id', 'product_id', 'predicted_qty']
        ].copy()
        
        if len(recent_predictions) > 0:
            save_predictions_to_postgres(conn, recent_predictions, f"xgboost-demand-v1")
        
        logger.info("✅ Training pipeline complete!")
        
        return {
            'mae': float(mae),
            'rmse': float(rmse),
            'r2': float(r2),
            'model_path': str(model_path),
            'run_id': run_id,
            'num_predictions': len(recent_predictions),
        }
    
    finally:
        conn.close()
        logger.info("🔌 Closed Postgres connection")


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run training
    results = train_demand_forecast(profile="local")
    print("\n" + "="*60)
    print("📊 TRAINING RESULTS")
    print("="*60)
    for key, value in results.items():
        print(f"{key:20s}: {value}")
    print("="*60)
