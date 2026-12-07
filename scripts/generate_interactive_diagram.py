#!/usr/bin/env python3
"""
Generates an interactive HTML diagram of the Atelier MLOps platform.
Shows Fase 0 (infrastructure) and Fase 1 (ML pipeline) with clickable components.
"""

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Atelier MLOps Platform - Interactive Architecture</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
            color: #333;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        .header {
            text-align: center;
            color: white;
            margin-bottom: 40px;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .header p {
            font-size: 1.1em;
            opacity: 0.9;
        }
        
        .diagram-wrapper {
            background: white;
            border-radius: 10px;
            padding: 40px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
            margin-bottom: 30px;
        }
        
        .phase-section {
            margin-bottom: 50px;
        }
        
        .phase-title {
            font-size: 1.8em;
            color: #667eea;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 3px solid #667eea;
        }
        
        .components-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .component {
            background: white;
            border: 2px solid #ddd;
            border-radius: 8px;
            padding: 20px;
            cursor: pointer;
            transition: all 0.3s ease;
            position: relative;
        }
        
        .component.fase0 {
            border-left: 5px solid #3498db;
        }
        
        .component.fase0:hover {
            border-color: #3498db;
            box-shadow: 0 8px 20px rgba(52, 152, 219, 0.3);
            transform: translateY(-5px);
        }
        
        .component.fase1 {
            border-left: 5px solid #e74c3c;
        }
        
        .component.fase1:hover {
            border-color: #e74c3c;
            box-shadow: 0 8px 20px rgba(231, 76, 60, 0.3);
            transform: translateY(-5px);
        }
        
        .component-name {
            font-weight: bold;
            font-size: 1.1em;
            margin-bottom: 8px;
            color: #333;
        }
        
        .component-tech {
            font-size: 0.85em;
            color: #666;
            font-style: italic;
        }
        
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }
        
        .modal-content {
            background-color: white;
            margin: auto;
            padding: 30px;
            border-radius: 10px;
            width: 90%;
            max-width: 600px;
            max-height: 80vh;
            overflow-y: auto;
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
        }
        
        .modal-header {
            font-size: 1.5em;
            font-weight: bold;
            margin-bottom: 15px;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 10px;
        }
        
        .modal-tech {
            background: #f5f5f5;
            padding: 8px 12px;
            border-radius: 4px;
            margin-bottom: 15px;
            font-size: 0.9em;
            color: #666;
        }
        
        .modal-section {
            margin-bottom: 15px;
        }
        
        .modal-section-title {
            font-weight: bold;
            color: #667eea;
            margin-bottom: 8px;
            font-size: 1.1em;
        }
        
        .modal-section-text {
            color: #555;
            line-height: 1.6;
            font-size: 0.95em;
        }
        
        .close {
            color: #999;
            float: right;
            font-size: 1.8em;
            font-weight: bold;
            cursor: pointer;
            line-height: 1;
        }
        
        .close:hover,
        .close:focus {
            color: #333;
        }
        
        .legend {
            display: flex;
            gap: 30px;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 2px solid #ddd;
        }
        
        .legend-item {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .legend-box {
            width: 20px;
            height: 20px;
            border-radius: 4px;
            border-left: 5px solid;
        }
        
        .legend-box.fase0 {
            border-left-color: #3498db;
            background: #ecf0f1;
        }
        
        .legend-box.fase1 {
            border-left-color: #e74c3c;
            background: #ecf0f1;
        }
        
        .footer {
            text-align: center;
            color: white;
            margin-top: 20px;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🏭 Atelier MLOps Platform</h1>
            <p>Interactive Architecture Diagram - Click any component for details</p>
        </div>
        
        <div class="diagram-wrapper">
            <!-- FASE 0: INFRASTRUCTURE -->
            <div class="phase-section">
                <div class="phase-title">📦 Fase 0: Infrastructure & Foundation</div>
                <div class="components-grid">
                    <div class="component fase0" onclick="showModal('postgres')">
                        <div class="component-name">PostgreSQL</div>
                        <div class="component-tech">Data Storage</div>
                    </div>
                    <div class="component fase0" onclick="showModal('mlflow')">
                        <div class="component-name">MLflow</div>
                        <div class="component-tech">Model Tracking</div>
                    </div>
                    <div class="component fase0" onclick="showModal('metabase')">
                        <div class="component-name">Metabase</div>
                        <div class="component-tech">BI & Dashboards</div>
                    </div>
                    <div class="component fase0" onclick="showModal('airflow')">
                        <div class="component-name">Apache Airflow</div>
                        <div class="component-tech">Orchestration</div>
                    </div>
                    <div class="component fase0" onclick="showModal('minio')">
                        <div class="component-name">MinIO</div>
                        <div class="component-tech">S3-Compatible Storage</div>
                    </div>
                    <div class="component fase0" onclick="showModal('redis')">
                        <div class="component-name">Redis</div>
                        <div class="component-tech">Cache & Sessions</div>
                    </div>
                    <div class="component fase0" onclick="showModal('docker')">
                        <div class="component-name">Docker</div>
                        <div class="component-tech">Containerization</div>
                    </div>
                    <div class="component fase0" onclick="showModal('makefile')">
                        <div class="component-name">Makefile</div>
                        <div class="component-tech">Build Automation</div>
                    </div>
                </div>
            </div>
            
            <!-- FASE 1: ML PIPELINE -->
            <div class="phase-section">
                <div class="phase-title">🧠 Fase 1: Demand Forecast Model</div>
                <div class="components-grid">
                    <div class="component fase1" onclick="showModal('config')">
                        <div class="component-name">config.py</div>
                        <div class="component-tech">Configuration</div>
                    </div>
                    <div class="component fase1" onclick="showModal('features')">
                        <div class="component-name">features.py</div>
                        <div class="component-tech">Feature Engineering</div>
                    </div>
                    <div class="component fase1" onclick="showModal('train')">
                        <div class="component-name">train.py</div>
                        <div class="component-tech">Model Training</div>
                    </div>
                    <div class="component fase1" onclick="showModal('predict')">
                        <div class="component-name">predict.py</div>
                        <div class="component-tech">Inference</div>
                    </div>
                    <div class="component fase1" onclick="showModal('metrics')">
                        <div class="component-name">metrics.py</div>
                        <div class="component-tech">Evaluation</div>
                    </div>
                </div>
            </div>
            
            <!-- LEGEND -->
            <div class="legend">
                <div class="legend-item">
                    <div class="legend-box fase0"></div>
                    <span>Fase 0: Infrastructure Services (Shared by all models)</span>
                </div>
                <div class="legend-item">
                    <div class="legend-box fase1"></div>
                    <span>Fase 1: ML Pipeline Components (Demand Forecast)</span>
                </div>
            </div>
        </div>
        
        <div class="footer">
            <p>Atelier © 2024 | Decoupled MLOps Platform for Retail | <a href="https://github.com/jcastiblancoc/atelier" style="color: white;">GitHub Repository</a></p>
        </div>
    </div>
    
    <!-- MODALS for each component -->
"""

# Component data
COMPONENTS = {
    'postgres': {
        'title': 'PostgreSQL Database',
        'tech': 'PostgreSQL 14+',
        'purpose': 'Central data warehouse storing all retail transactions, inventory, products, and predictions',
        'why': 'Reliable, ACID-compliant database ensuring data integrity. Perfect for structured retail data with complex relationships.',
        'how': 'All Fase 0 scripts seed data via Docker. Fase 1 reads raw data for features, writes predictions back.',
        'coupling': 'Fase 1 train.py queries transactions, inventory, store_traffic tables. Writes forecast_predictions table.',
        'key_tables': [
            '• products: Catalog with IDs, names, categories',
            '• transactions: Historical sales with quantity, price, timestamp',
            '• inventory: Stock levels by product and store',
            '• store_traffic: Customer count by store and hour',
            '• forecast_predictions: Output of Fase 1 model'
        ]
    },
    'mlflow': {
        'title': 'MLflow Model Tracking',
        'tech': 'MLflow 2.0+',
        'purpose': 'Tracks all model training runs, hyperparameters, metrics, and artifacts for reproducibility',
        'why': 'Version control for ML experiments. Prevents "did it work better?" confusion. Enables rollback to previous models.',
        'how': 'Fase 1 train.py logs parameters, metrics (MAE, RMSE), and trained model to MLflow server.',
        'coupling': 'train.py imports mlflow, logs runs. predict.py can load latest production model from MLflow.',
        'key_tracking': [
            '• Hyperparameters: learning_rate, max_depth, n_estimators',
            '• Metrics: MAE, RMSE, R² score for train & test',
            '• Artifacts: Trained XGBoost model, feature encoders',
            '• Tags: model_type=demand_forecast, tier=production'
        ]
    },
    'metabase': {
        'title': 'Metabase BI & Dashboards',
        'tech': 'Metabase 50+',
        'purpose': 'Business Intelligence tool creating dashboards from forecast_predictions and actual sales',
        'why': 'Non-technical stakeholders (product, sales) need to see forecast accuracy and trends without SQL queries.',
        'how': 'Metabase connects to PostgreSQL, creates visualizations of model predictions vs actuals.',
        'coupling': 'Reads forecast_predictions table. Shows accuracy, trend analysis, store-level performance.',
        'key_dashboards': [
            '• Forecast Accuracy: Predicted vs Actual demand by product',
            '• Store Performance: Forecast quality by location',
            '• Trend Analysis: Model confidence intervals and seasonality',
            '• Anomalies: Unusual patterns triggering retraining alerts'
        ]
    },
    'airflow': {
        'title': 'Apache Airflow Orchestration',
        'tech': 'Airflow 2.0+',
        'purpose': 'Schedules and monitors Fase 1 training and prediction pipelines. Handles dependencies and retries.',
        'why': 'Models need daily/hourly retraining. Airflow ensures: seed data → train → predict → Metabase updates.',
        'how': 'DAGs defined in Python. Each task wraps Fase 1 scripts. Runs on schedule (e.g., daily 2 AM).',
        'coupling': 'Airflow DAG calls: make seed → make train → make predict. Monitors failures.',
        'key_dags': [
            '• daily_forecast_train: Seed → feature engineering → train model',
            '• hourly_forecast_predict: Load model → predict next 24h → write to Postgres',
            '• weekly_evaluation: Measure actual vs predicted, alert if accuracy drops'
        ]
    },
    'minio': {
        'title': 'MinIO S3-Compatible Storage',
        'tech': 'MinIO / S3',
        'purpose': 'Stores large artifacts: raw datasets, feature matrices, model binaries, historical predictions',
        'why': 'PostgreSQL stores structured data; MinIO stores blobs. Local dev (MinIO) ↔ Production (AWS S3) with same code.',
        'how': 'Fase 1 can optionally export feature matrices as Parquet to MinIO. MLflow artifacts stored here.',
        'coupling': 'Optional: train.py exports feature_matrix.parquet to MinIO for backup/audit. Same S3 API in AWS production.',
        'key_artifacts': [
            '• feature_matrix_YYYYMMDD.parquet: 25+ features for all products/stores',
            '• model_xgboost_v1.pkl: Serialized model binary',
            '• training_logs_YYYYMMDD.json: Feature statistics, data quality metrics'
        ]
    },
    'redis': {
        'title': 'Redis Cache & Sessions',
        'tech': 'Redis 7+',
        'purpose': 'Fast caching layer for predictions and session data. Enables low-latency inference.',
        'why': 'Store frequently-accessed predictions in-memory. 1000x faster than disk. Prevents redundant computations.',
        'how': 'predict.py can cache recent forecasts by product+store. API checks Redis before querying Postgres.',
        'coupling': 'Optional for Fase 1. If Fase 2 (FastAPI) added, Redis becomes critical for API response times.',
        'key_use_cases': [
            '• Cache predictions: forecast[product_123][store_456] → 24h forecast in Redis',
            '• Session tracking: Track user interactions with recommendations',
            '• Rate limiting: Prevent API abuse (Fase 2 feature)'
        ]
    },
    'docker': {
        'title': 'Docker Containerization',
        'tech': 'Docker & Docker Compose',
        'purpose': 'Packages all services (Postgres, MLflow, Metabase, Redis) + Fase 1 scripts as containers',
        'why': 'Reproducible environments. "It works on my machine" → it works everywhere. Easy local dev & cloud deployment.',
        'how': 'docker-compose.yml defines services. make up starts all containers. make seed populates data.',
        'coupling': 'Fase 1 scripts run inside container or on host. Same entry point: make train, make predict.',
        'key_services': [
            '• postgres: DB on port 5432',
            '• mlflow: Tracking server on port 5000',
            '• metabase: BI on port 3000',
            '• redis: Cache on port 6379',
            '• minio: S3 clone on port 9000'
        ]
    },
    'makefile': {
        'title': 'Makefile Build Automation',
        'tech': 'GNU Make',
        'purpose': 'Simple commands (make up, make train, make predict) abstract away complexity',
        'why': 'No need to remember 20 docker/python commands. Consistent interface across team. Encapsulates best practices.',
        'how': 'Each target runs Docker command or Python script. make help shows all targets.',
        'coupling': 'make train calls models/demand-forecast/train.py inside container. Same for make predict.',
        'key_targets': [
            '• make up: Start all services',
            '• make down: Stop services',
            '• make seed: Populate sample data',
            '• make train: Train demand forecast model',
            '• make predict: Run inference',
            '• make test: Run pytest suite'
        ]
    },
    'config': {
        'title': 'config.py - Configuration Module',
        'tech': 'Python Dataclass',
        'purpose': 'Central parameter store for entire Fase 1 pipeline. Defines defaults for local dev & production cloud.',
        'why': 'Single source of truth. Change config_obj.train_test_split in one place, affects all downstream components.',
        'how': 'DemandForecastConfig dataclass with 20+ params. DEFAULT_CONFIG for free tier, PRODUCTION_CONFIG for paid tier.',
        'coupling': 'All Fase 1 modules import: from config import DEFAULT_CONFIG. Fase 0 agnostic to config choices.',
        'key_parameters': [
            '• train_test_split: 0.8 (80% train, 20% test)',
            '• feature_lag_days: [1, 7, 14] (capture weekly patterns)',
            '• xgboost_params: n_estimators=100, max_depth=7, learning_rate=0.1',
            '• batch_size: 1000 (inference batch size)',
            '• db_host, db_name: Postgres connection (DEFAULT: localhost, production: RDS endpoint)'
        ]
    },
    'features': {
        'title': 'features.py - Feature Engineering',
        'tech': 'Pandas, NumPy',
        'purpose': 'Transforms raw PostgreSQL data into 25+ ML-ready features capturing retail patterns',
        'why': 'Raw data (timestamp, quantity) → ML features (day_of_week, lag_7_days, inventory_ratio). Quality features = accurate model.',
        'how': 'create_features() reads transactions/inventory/traffic from Postgres, creates lags, rolling averages, temporal features.',
        'coupling': 'Reads: products, transactions, inventory, store_traffic tables. Output: feature_matrix DataFrame with 25+ columns.',
        'key_features': [
            '• Lags: lag_1_day, lag_7_days, lag_14_days (capture seasonality)',
            '• Rolling: rolling_mean_3, rolling_mean_7 (smooth noise)',
            '• Temporal: day_of_week, day_of_month, week_of_year (calendar patterns)',
            '• Cross: inventory_ratio, traffic_ratio (causal relationships)',
            '• Target: demand_next_7_days (what we predict)'
        ]
    },
    'train': {
        'title': 'train.py - Model Training',
        'tech': 'XGBoost, Scikit-learn, MLflow',
        'purpose': 'Main orchestrator: reads data → engineers features → trains XGBoost → logs to MLflow → saves predictions',
        'why': 'Encapsulates entire training workflow. Called daily by Airflow. Single entry point: python train.py.',
        'how': '1) Read Postgres, 2) Create features, 3) Train/test split, 4) Fit XGBoost, 5) Evaluate metrics, 6) Log to MLflow, 7) Write to Postgres.',
        'coupling': 'Read: ALL Fase 0 tables. Write: forecast_predictions table. Log: MLflow (Fase 0). Import: config, features, metrics.',
        'workflow': [
            '1. Load config (DEFAULT or PRODUCTION)',
            '2. Connect to PostgreSQL (from config)',
            '3. Read transactions, inventory, store_traffic',
            '4. Call features.create_features() → 25+ features',
            '5. Train/test split (config.train_test_split)',
            '6. Fit XGBoost model with config.xgboost_params',
            '7. Evaluate: MAE, RMSE, R² on test set',
            '8. Log to MLflow: params, metrics, model artifact',
            '9. Write predictions to forecast_predictions table',
            '10. Return trained model'
        ]
    },
    'predict': {
        'title': 'predict.py - Inference / Predictions',
        'tech': 'XGBoost, joblib',
        'purpose': 'Loads trained model, generates predictions for next 7 days for all products/stores',
        'why': 'Business needs daily forecasts. Run hourly to update Redis cache. Lightweight compared to training.',
        'how': 'Load latest model from MLflow (or disk), create features for next 7 days, batch predict, write to Postgres.',
        'coupling': 'Read: config, latest features. Load: model from MLflow. Write: forecast_predictions table. Query: products, stores.',
        'workflow': [
            '1. Load config & latest model from MLflow',
            '2. For next 7 days: create features (features.py)',
            '3. Predict demand: model.predict(X_future)',
            '4. Format predictions (product_id, store_id, forecast_date, predicted_demand)',
            '5. Write to PostgreSQL forecast_predictions table',
            '6. Optional: Cache in Redis for fast API access',
            '7. Return prediction DataFrame'
        ]
    },
    'metrics': {
        'title': 'metrics.py - Evaluation Metrics',
        'tech': 'Scikit-learn, NumPy',
        'purpose': 'Computes model performance metrics: MAE, RMSE, R², MAPE. Detects data drift.',
        'why': 'Know if model is performing well or degrading. Trigger retraining if metrics drop below threshold.',
        'how': 'Compare predicted vs actual demand. Calculate regression metrics. Flag anomalies.',
        'coupling': 'Called by train.py and evaluation DAG. Returns metrics dict logged to MLflow.',
        'key_metrics': [
            '• MAE (Mean Absolute Error): Avg |predicted - actual| demand units',
            '• RMSE (Root Mean Squared Error): Penalizes large errors more',
            '• R² Score: 0-1, % of variance explained by model',
            '• MAPE (Mean Absolute Percentage Error): % error relative to actual',
            '• Drift Detection: Alert if recent accuracy drops >10%'
        ]
    }
}

# Helper function to get details
def get_key_details(data):
    for key in ['key_tables', 'key_tracking', 'key_dashboards', 'key_dags', 'key_artifacts', 'key_use_cases', 'key_services', 'key_targets', 'key_parameters', 'key_features', 'workflow']:
        if key in data:
            return '<br>'.join(data[key])
    return ''

# Generate modals
for comp_id, data in COMPONENTS.items():
    details = get_key_details(data)
    modal_html = f"""
    <div id="{comp_id}Modal" class="modal">
        <div class="modal-content">
            <span class="close" onclick="closeModal('{comp_id}')">&times;</span>
            <div class="modal-header">{data['title']}</div>
            <div class="modal-tech">🔧 {data['tech']}</div>
            
            <div class="modal-section">
                <div class="modal-section-title">What?</div>
                <div class="modal-section-text">{data['purpose']}</div>
            </div>
            
            <div class="modal-section">
                <div class="modal-section-title">Why?</div>
                <div class="modal-section-text">{data['why']}</div>
            </div>
            
            <div class="modal-section">
                <div class="modal-section-title">How?</div>
                <div class="modal-section-text">{data['how']}</div>
            </div>
            
            <div class="modal-section">
                <div class="modal-section-title">Coupling with Fase 0/1</div>
                <div class="modal-section-text">{data['coupling']}</div>
            </div>
            
            <div class="modal-section">
                <div class="modal-section-title">Key Details</div>
                <div class="modal-section-text">{details}</div>
            </div>
        </div>
    </div>
    """
    HTML_TEMPLATE += modal_html

HTML_TEMPLATE += """
    <script>
        function showModal(componentId) {
            document.getElementById(componentId + 'Modal').style.display = 'block';
        }
        
        function closeModal(componentId) {
            document.getElementById(componentId + 'Modal').style.display = 'none';
        }
        
        window.onclick = function(event) {
            if (event.target.classList.contains('modal')) {
                event.target.style.display = 'none';
            }
        }
    </script>
</body>
</html>
"""

if __name__ == '__main__':
    output_path = '/Users/jcastiblanco/Desktop/atelier/docs/interactive_architecture.html'
    with open(output_path, 'w') as f:
        f.write(HTML_TEMPLATE)
    print(f"✅ Interactive diagram created at: {output_path}")
