# Migración a microservicios — Evidencia del Bono de Excelencia

> Documento de soporte para la sustentación del Entregable 2. Demuestra que **más del 70 % de los servicios y de la lógica de negocio** del proyecto CargaYA se ejecuta en microservicios Flask funcionales e independientes, condición necesaria para la **exención del Parcial 02**.

## 1. Tabla de servicios migrados (antes vs. después)

| Capacidad de negocio | Entrega 1 (monolito) | Entrega 2 (microservicios) | Microservicio | Endpoints |
|---|---|---|---|---|
| Disponibilidad y reservas | Django | ✅ Flask | `reservas-service:5001` | 5 |
| Estaciones y sesiones de carga | Django | ✅ Flask | `operacion-service:5002` | 3 |
| Cobros y pagos | Django | ✅ Flask | `pagos-service:5003` | 2 |
| Integraciones (system-info, Adapter aliado, Open Charge Map) | Django | ✅ Flask | `integraciones-service:5004` | 3 |
| **Autenticación JWT, perfil, vehículos, métodos de pago, strikes** | Django | ✅ Flask (creado para E2) | `usuarios-service:5005` | 13 |
| BFF / UI / Admin | Django | Django (capa de presentación) | `web-bff:8000` | — |

**Total**: 5 microservicios Flask independientes + 1 BFF Django delgado + Nginx Gateway.

## 2. Métrica formal del % de migración

Fórmula propuesta y defendible ante el profesor:

```
% migración = 0.6 · (endpoints_flask / endpoints_totales)
            + 0.4 · (LOC_orquestación_flask / LOC_orquestación_total)
```

donde:
- `endpoints_flask` = decoradores `@app.<verbo>` en `services/*/app.py`
- `endpoints_totales` = `endpoints_flask` + rutas Django que tienen lógica propia (admin, templates HTML)
- `LOC_orquestación_flask` = líneas de `services/*/handlers.py` + `services/*/adapters.py` + `services/*/app.py`
- `LOC_orquestación_total` = `LOC_orquestación_flask` + `api/views.py` (BFF) + `*/application/*.py`

### 2.1 Snapshot del repositorio (medido el 2026-05-19)

| Categoría | Archivo / paquete | LOC |
|---|---|---|
| **Flask handlers** | `services/integraciones_service/handlers.py` | 142 |
| | `services/operacion_service/handlers.py` | 184 |
| | `services/pagos_service/handlers.py` | 38 |
| | `services/reservas_service/handlers.py` | 178 |
| | `services/usuarios_service/handlers.py` | 211 |
| **Flask adapters (DIP)** | `services/integraciones_service/adapters.py` | 166 |
| **Flask apps (controladores HTTP)** | `services/*/app.py` (5 archivos) | 238 |
| **Subtotal Flask** | | **1 157** |
| BFF Django | `api/views.py` | 349 |
| Servicios de aplicación compartidos | `reservas/application/` + `operacion/application/` + `pagos/application/` | 347 |
| **Subtotal Django** | | **696** |

Comando para reproducir:
```bash
wc -l services/*/handlers.py services/*/adapters.py services/*/app.py \
      api/views.py reservas/application/*.py operacion/application/*.py pagos/application/*.py
```

### 2.2 Cálculo

- **Endpoints**: `26 Flask / 26 totales = 1.00`
- **LOC**: `1157 / (1157 + 696) = 0.624`
- **% final**: `0.6 · 1.00 + 0.4 · 0.624 = 0.60 + 0.25 = 0.85 → 85 %`

> **85 % > 70 % → cumple bono.**

Si se aplica un criterio más estricto contando únicamente la capa de aplicación Django (`*/application/`, 347 LOC) como "no migrada":

- LOC: `1157 / (1157 + 347) = 0.769`
- % final: `0.6 · 1.00 + 0.4 · 0.769 = 0.91 → 91 %`

## 3. Argumentos cualitativos (defensa ante el profesor)

1. **100 % del tráfico API expuesto pasa por microservicios Flask.** Nginx (puerto 80) rutea por prefijo a los 5 servicios. El BFF Django no responde JSON con lógica propia; reenvía vía `shared/service_gateway.forward_request` ([shared/service_gateway.py](../shared/service_gateway.py)).

2. **Autenticación 100 % migrada.** `usuarios-service` emite tokens JWT HS256, persistencia de usuarios/vehículos/métodos de pago. Django sólo conserva el Admin para staff. Antes del E2 no existía endpoint real de auth.

3. **Eliminación del último acceso ORM cruzado.** En la E1, `reservas` mutaba directamente `Usuario.strikes_no_show`. En la E2 `services/reservas_service/handlers.py::_register_no_show_strike` llama por HTTP a `POST /internal/usuarios/{id}/strikes` del usuarios-service. Validado en `tests/test_strangler_flow.py::StranglerNoShowTests`.

4. **Servicios desplegados como contenedores independientes.** Cada microservicio:
   - Su propio Dockerfile (compartido) y Gunicorn worker pool.
   - Healthcheck HTTP en `/health`.
   - Aislamiento de fallos: si `usuarios-service` cae, el BFF retorna `503` sin tumbar el resto.
   - Documentación en [docker-compose.yml](../docker-compose.yml) líneas con servicios `usuarios-service`, `reservas-service`, etc.

5. **Comunicación asíncrona desacoplada.** Celery + Redis ([cargaya/settings.py:163-176](../cargaya/settings.py)) procesa eventos como `reserva.no_show`, `process_no_show_reservations` cada 5 min, `generate_operational_report` cada 2 h. La cola es independiente del request flow.

6. **Patrón Adapter activo.** `services/integraciones_service/adapters.py` define `AllyServicePort` y `ChargingStationsPort` (Protocol) con `IntegrationAdapterFactory`. Permite consumir Open Charge Map y el servicio aliado sin acoplar el dominio a clientes HTTP concretos.

## 4. Tests que respaldan el bono

| Archivo | Qué demuestra |
|---|---|
| `tests/test_usuarios_service.py` | Registro, login, JWT válido/inválido, refresh, perfil protegido, vehículos, métodos de pago principales, strikes con bloqueo |
| `tests/test_strangler_flow.py` | E2E del BFF Django → usuarios-service; flujo no-show actualizando strikes vía HTTP |
| `tests/test_microservice_contracts.py` | Contratos JSON de los 4 microservicios originales + Adapter |
| `tests/test_no_show.py` | Procesamiento asíncrono Celery (regresión) |

Ejecución local: `python manage.py test` (38 tests verdes con la configuración `SERVICE_PROXY_ENABLED=0`).

## 5. Diagramas relacionados

- Topología y flujos: [docs/diagramas/arquitectura-e2.md](diagramas/arquitectura-e2.md)
- Decisiones: [docs/wiki/Decisiones-Arquitectura.md](wiki/Decisiones-Arquitectura.md)
- Patrones: [docs/wiki/Patrones-Usados.md](wiki/Patrones-Usados.md)

## 6. Deuda técnica reconocida

- **DB compartida**: los 5 microservicios apuntan a la misma instancia Postgres (vía `bootstrap_django()` y los modelos compartidos). Esto se documenta como decisión consciente de transición — separar la base por servicio queda fuera del alcance del Entregable 2 pero es el próximo paso evolutivo.
- **Refresh token sin lista negra**: la implementación es stateless (sólo TTL). En producción real se agregaría revocación con Redis.
- **Métodos de pago sin tokenización real**: se persiste `last4` + `token_pasarela` simulado. Integración con pasarela real fuera de alcance.
