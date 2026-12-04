#!/usr/bin/env python3
"""
Generador de datos sintéticos de retail para Atelier.

Crea tablas e inserta datos ficticios en Postgres:
- products: catálogo de SKUs con categorías y precios
- transactions: histórico de compras (receipt_id, usuario, tienda, producto, cantidad, fecha)
- inventory: snapshots de inventario por tienda/producto
- store_traffic: tráfico de tiendas (últimos 7 días)
"""

import os
import random
from datetime import datetime, timedelta

import sqlalchemy as sa
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Importar el esquema definido en pipelines/schema.py
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from pipelines.schema import metadata, products, transactions, inventory, store_traffic

# ============================================================================
# Configuración
# ============================================================================
POSTGRES_USER = os.getenv('POSTGRES_USER', 'atelier')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'atelier')
POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'localhost')
POSTGRES_PORT = os.getenv('POSTGRES_PORT', '5432')
POSTGRES_DB = os.getenv('POSTGRES_DB', 'atelier')

DATABASE_URL = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"

# ============================================================================
# Datos maestros de retail
# ============================================================================
CATEGORIES = [
    'Ropa',
    'Accesorios',
    'Calzado',
    'Electrónica',
    'Hogar',
    'Deportes',
]

STORE_IDS = [f'store_{i:03d}' for i in range(1, 6)]  # 5 tiendas

PRODUCT_COUNT = 50  # SKUs en catálogo

USER_COUNT = 100  # Clientes únicos

# ============================================================================
# Generadores de datos sintéticos
# ============================================================================

def generate_products():
    """Genera SKUs de catálogo con categoría y precio."""
    products_data = []
    for i in range(PRODUCT_COUNT):
        products_data.append({
            'product_id': f'SKU-{i:04d}',
            'category': random.choice(CATEGORIES),
            'price': round(random.uniform(10, 500), 2),
        })
    return products_data


def generate_transactions(product_ids, num_transactions=1000):
    """Genera histórico de transacciones (últimos 90 días)."""
    transactions_data = []
    
    for idx in range(num_transactions):
        # Fecha aleatoria en los últimos 90 días
        days_ago = random.randint(0, 90)
        event_ts = datetime.now() - timedelta(days=days_ago, hours=random.randint(0, 23), minutes=random.randint(0, 59))
        
        transactions_data.append({
            'transaction_line_id': f'TRX-{event_ts.strftime("%Y%m%d")}-{idx:06d}',
            'receipt_id': f'REC-{event_ts.strftime("%Y%m%d")}-{idx//5:04d}',  # 5 items por recibo
            'event_ts': event_ts,
            'user_id': f'user_{random.randint(1, USER_COUNT):05d}',
            'store_id': random.choice(STORE_IDS),
            'product_id': random.choice(product_ids),
            'quantity': random.randint(1, 5),
            'unit_price': round(random.uniform(10, 500), 2),
        })
    
    return transactions_data


def generate_inventory(product_ids):
    """Genera snapshots de inventario (últimos 30 días)."""
    inventory_data = []
    
    today = datetime.now().date()
    for days_ago in range(30):
        snapshot_date = today - timedelta(days=days_ago)
        
        for store_id in STORE_IDS:
            for product_id in random.sample(product_ids, min(20, len(product_ids))):
                inventory_data.append({
                    'snapshot_date': snapshot_date,
                    'store_id': store_id,
                    'product_id': product_id,
                    'on_hand': random.randint(0, 100),
                })
    
    return inventory_data


def generate_store_traffic(num_days=30):
    """Genera tráfico de tiendas (últimos N días)."""
    traffic_data = []
    
    today = datetime.now().date()
    for days_ago in range(num_days):
        sale_date = today - timedelta(days=days_ago)
        
        for store_id in STORE_IDS:
            traffic_data.append({
                'store_id': store_id,
                'sale_date': sale_date,
                'traffic_7d': random.randint(100, 500),  # Tráfico de últimos 7 días
            })
    
    return traffic_data


# ============================================================================
# Carga de datos en la base de datos
# ============================================================================

def seed_database():
    """Crea tablas e inserta datos sintéticos."""
    
    print(f"Conectando a {DATABASE_URL}...")
    engine = create_engine(DATABASE_URL, echo=False)
    
    # Crear tablas
    print("Creando tablas...")
    metadata.create_all(engine)
    
    # Generar datos
    print("Generando datos sintéticos...")
    products_data = generate_products()
    product_ids = [p['product_id'] for p in products_data]
    transactions_data = generate_transactions(product_ids, num_transactions=1000)
    inventory_data = generate_inventory(product_ids)
    traffic_data = generate_store_traffic(num_days=30)
    
    # Insertar datos
    with engine.begin() as conn:
        # Limpiar tablas existentes (para idempotencia)
        conn.execute(sa.delete(transactions))
        conn.execute(sa.delete(inventory))
        conn.execute(sa.delete(store_traffic))
        conn.execute(sa.delete(products))
        
        print(f"Insertando {len(products_data)} productos...")
        conn.execute(products.insert(), products_data)
        
        print(f"Insertando {len(transactions_data)} transacciones...")
        conn.execute(transactions.insert(), transactions_data)
        
        print(f"Insertando {len(inventory_data)} snapshots de inventario...")
        conn.execute(inventory.insert(), inventory_data)
        
        print(f"Insertando {len(traffic_data)} registros de tráfico...")
        conn.execute(store_traffic.insert(), traffic_data)
    
    print("✅ Base de datos poblada exitosamente")
    
    # Verificar
    with engine.begin() as conn:
        print("\nVerificación:")
        print(f"  Products: {conn.execute(sa.select(sa.func.count()).select_from(products)).scalar()}")
        print(f"  Transactions: {conn.execute(sa.select(sa.func.count()).select_from(transactions)).scalar()}")
        print(f"  Inventory: {conn.execute(sa.select(sa.func.count()).select_from(inventory)).scalar()}")
        print(f"  Store Traffic: {conn.execute(sa.select(sa.func.count()).select_from(store_traffic)).scalar()}")


if __name__ == '__main__':
    seed_database()
