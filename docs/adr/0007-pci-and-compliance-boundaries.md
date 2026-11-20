# ADR-0007: Fronteras de cumplimiento (PCI DSS) y gobierno

- Estado: Aceptado
- Fecha: 2026-11-20
- Decisores: Platform Engineering, Security, Compliance

## Contexto

En retail el procesamiento de pagos está bajo **PCI DSS**. Aunque los modelos de recomendación y demanda
**no** procesan datos de tarjeta (PAN), la plataforma vive en una organización donde PCI existe, y debe
demostrar que entiende y respeta esas fronteras. Un modelo mal diseñado podría ingerir PAN por accidente
(p.ej. de logs de transacciones).

## Decisión

1. **Los modelos nunca procesan PAN.** Las features derivan de datos de comportamiento (vistas, compras por
   SKU, precios), nunca del instrumento de pago. Un test de CI escanea los datasets de features buscando
   patrones de PAN (regex de tarjeta + Luhn) y falla si los encuentra.
2. **Segmentación de red.** La zona PCI es un conjunto de namespaces/clústeres aislados con NetworkPolicies
   *default-deny*. Atelier vive **fuera** de la zona PCI y solo consume datos ya tokenizados/agregados.
3. **Mínimo privilegio.** Identidad por workload (IRSA/Workload Identity), sin claves estáticas; acceso al
   warehouse con cuentas de servicio de solo-lectura a vistas curadas, no a tablas crudas.
4. **Trazabilidad.** Todo despliegue a producción se liga a un *change request* (ServiceNow en paid,
   plantilla de CR en free) con aprobador, ventana y plan de rollback.
5. **Gobierno de datos.** Catálogo de datasets con clasificación (público/interno/restringido/PCI),
   propietario y política de retención. Los datasets restringidos requieren justificación de acceso.

## Consecuencias

- **+** Demuestra conciencia de cumplimiento, no solo capacidad técnica (diferenciador senior).
- **+** El escaneo anti-PAN en CI previene incidentes de datos por diseño.
- **−** Añade gates y restricciones de acceso que ralentizan la iteración → se acepta por el contexto retail.
- **−** Requiere mantener el catálogo de datos actualizado.
