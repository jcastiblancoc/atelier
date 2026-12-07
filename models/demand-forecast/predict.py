"""
Predict future demand using the trained XGBoost model.

This module:
1. Loads the latest trained model from MLflow
2. Fetches recent data from Postgres
3. Creates features for the forecast period
4. Makes predictions
5. Saves predictions to Postgres (for Metabase)
"""

import logging
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import psycopg2
import mlflow
import mlflow.xgboost
import pickle

from models.demand_forecast.config import DEFAULT_CONFIG, PRODUCTION_CONFIG, DemandForecastConfig
from models.demand_forecast.features import create_features, get_inference_features

logger = logging.getLogger(__name__)


def get_db_connection():
    """Connect to Postgres (Phase 0 infrastructure)."""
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


def load_model_from_disk(model_path: Path):
    """Load model from disk pickle file."""
    if not model_path.exists():
        raise FileNotFoundError(f"Model not found at {model_path}")
    
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    
    logger.info(f"✅ Loaded model from {model_path}")
    return model


def get_latest_model_path() -> Path:
    """
    Get the most recent model file from artifacts directory.
    
    Returns:
        Path to the most recent .pkl file
    """
    artifacts_dir = Path("models/demand-forecast/artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    
    pkl_files = list(artifacts_dir.glob("xgboost_demand_*.pkl"))
    
    if not pkl_files:
        raise FileNotFoundError(
            f"No model files found in {artifacts_dir}. "
            "Run train.py first to train a model."
        )
    
    # Get most recent
    latest_model = max(pkl_files, key=lambda p: p.stat().st_mtime)
    logger.info(f"Found latest model: {latest_model.name}")
    return latest_model


def load_recent_data(conn: psycopg2.extensions.connection, lookback_days: int = 30) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Load recent data for creating features.
    
    This includes data from the past N days + today, so we can create
    lag features for predicting tomorrow.
    
    Args:
        conn: Postgres connection
        lookback_days: How many days back to load
    
    Returns:
        (transactions_df, inventory_df, store_traffic_df)
    """
    logger.info(f"📥 Loading data from last {lookback_days} days...")
    
    cutoff_date = (datetime.now() - timedelta(days=lookback_days)).date()
    
    # Load recent transactions
    transactions = pd.read_sql(f"""
        SELECT product_id, store_id, event_ts, quantity 
        FROM transactions 
        WHERE DATE(event_ts) >= '{cutoff_date}'
        ORDER BY event_ts
    """, conn)
    logger.info(f"   Loaded {len(transactions)} recent transactions")
    
    # Load recent inventory
    inventory = pd.read_sql(f"""
        SELECT product_id, store_id, snapshot_date, quantity_on_hand 
        FROM inventory
        WHERE snapshot_date >= '{cutoff_date}'
    """, conn)
    logger.info(f"   Loaded {len(inventory)} recent inventory snapshots")
    
    # Load recent store traffic
    store_traffic = pd.read_sql(f"""
        SELECT store_id, sale_date, foot_traffic 
        FROM store_traffic
        WHERE sale_date >= '{cutoff_date}'
    """, conn)
    logger.info(f"   Loaded {len(store_traffic)} recent store traffic records")
    
    return transactions, inventory, store_traffic


def save_predictions_to_postgres(
    conn: psycopg2.extensions.connection,
    predictions_df: pd.DataFrame,
    model_version: str,
    prediction_date: datetime.date
) -> None:
    """
    Save predictions to forecast_predictions table in Postgres.
    
    This is how Metabase (Phase 0) accesses predictions.
    """
    logger.info(f"💾 Saving predictions for {prediction_date} to Postgres...")
    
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
            prediction_date,
            row['store_id'],
            row['product_id'],
            float(row['predicted_qty']),
            model_version
        ))
    
    conn.commit()
    logger.info(f"✅ Inserted {len(predictions_df)} predictions for {prediction_date}")


def predict_demand(config: DemandForecastConfig | None = None, profile: str = "local", forecast_days: int = 1) -> dict:
    """
    Main prediction pipeline.
    
    Args:
        config: DemandForecastConfig instance. If None, uses DEFAULT_CONFIG
        profile: "local" or "production"
        forecast_days: Number of days into the future to predict (default: 1 = tomorrow)
    
    Returns:
        dict with keys: num_predictions, prediction_date, model_path
    """
    if config is None:
        config = DEFAULT_CONFIG if profile == "local" else PRODUCTION_CONFIG
    
    logger.info(f"🔮 Starting demand prediction (profile={profile}, forecast_days={forecast_days})")
    
    # Phase 0: Connect to Postgres
    conn = get_db_connection()
    
    try:
        # Load latest model
        logger.info("🤖 Loading trained model...")
        model_path = get_latest_model_path()
        model = load_model_from_disk(model_path)
        
        # Load recent data
        transactions, inventory, store_traffic = load_recent_data(conn, lookback_days=30)
        
        # Create features from recent data
        logger.info("🧮 Creating features from recent data...")
        features = create_features(transactions, inventory, store_traffic, config)
        
        # Get features for inference (no target needed)
        logger.info("🔀 Preparing inference features...")
        X = get_inference_features(features, config)
        logger.info(f"   X shape for inference: {X.shape}")
        
        # Make predictions
        logger.info("🔮 Making predictions...")
        predictions = model.predict(X)
        
        # Create results dataframe
        results_df = features.copy()
        results_df['predicted_qty'] = predictions
        
        # Predict for N days into future
        # (For now, just use the last N days of training features as proxy)
        last_dates = results_df['date'].nlargest(len(results_df.drop_duplicates(['store_id', 'product_id'])))
        
        # Group by store and product to get one prediction per entity
        summary = results_df.groupby(['store_id', 'product_id']).agg({
            'predicted_qty': 'mean'  # Use mean of recent predictions
        }).reset_index()
        
        logger.info(f"📊 Generated {len(summary)} predictions")
        logger.info(f"   Prediction range: {summary['predicted_qty'].min():.1f} to {summary['predicted_qty'].max():.1f}")
        
        # Save to Postgres (for Metabase)
        prediction_date = datetime.now().date() + timedelta(days=forecast_days)
        save_predictions_to_postgres(conn, summary, "xgboost-demand-v1", prediction_date)
        
        logger.info("✅ Prediction pipeline complete!")
        
        return {
            'num_predictions': len(summary),
            'prediction_date': str(prediction_date),
            'model_path': str(model_path),
            'mean_prediction': float(summary['predicted_qty'].mean()),
            'max_prediction': float(summary['predicted_qty'].max()),
            'min_prediction': float(summary['predicted_qty'].min()),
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
    
    # Run prediction
    results = predict_demand(profile="local", forecast_days=1)
    print("\n" + "="*60)
    print("🔮 PREDICTION RESULTS")
    print("="*60)
    for key, value in results.items():
        print(f"{key:20s}: {value}")
    print("="*60)
