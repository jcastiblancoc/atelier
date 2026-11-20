# ADR-0004: SQL portable con sqlglot (DuckDB ↔ BigQuery)

- Estado: Aceptado
- Fecha: 2026-11-20
- Decisores: Platform Engineering, Data Engineering

## Contexto

Los features de los modelos se calculan con SQL contra el warehouse. En free el warehouse es DuckDB; en paid
es BigQuery. Si escribimos SQL distinto para cada motor, los features pueden divergir → *training/serving
skew* entre tracks, que es el peor bug de un sistema ML.

## Decisión

El SQL de features se escribe **una sola vez** en un dialecto base y se transpila al motor activo con
`sqlglot` en tiempo de ejecución. Se prohíben funciones propietarias no transpilables; si una es
imprescindible, se encapsula en una función de usuario con dos implementaciones.

```python
import sqlglot
def to_engine(sql: str, dialect: str) -> str:
    return sqlglot.transpile(sql, read="duckdb", write=dialect)[0]
```

Todas las consultas viven en `models/_sql/` y se validan en CI contra ambos motores con datos de muestra.

## Consecuencias

- **+** Un solo SQL → mismos features en free y paid, sin skew.
- **+** CI detecta divergencias antes de desplegar.
- **−** Subconjunto de SQL restringido (sin funciones propietarias libres).
- **−** sqlglot puede no cubrir el 100% de casos → se mitiga con tests de equivalencia por consulta.
