# CargaYA Wiki Tecnica

## Que construimos

Desarrollamos un sistema para gestionar reservas de cargadores electricos (EV). La idea es que un usuario pueda reservar un cargador por franja horaria, hacer check-in con un token, iniciar y finalizar la sesion de carga, y que el sistema le cobre automaticamente por la energia consumida y el tiempo extra que dejo ocupado el cargador. Tambien implementamos la penalidad automatica cuando alguien reserva y no aparece.

Ademas, el sistema incluye un **panel web interactivo** (wizard de 5 pasos) que permite recorrer el flujo completo de reserva desde un navegador, con mapa de estaciones, estimacion de costos, historial de cobros, estado de microservicios e integraciones externas.

Las funcionalidades principales son:

- Reserva por franja horaria con validacion de disponibilidad y horario
- Check-in por token
- Inicio y cierre de sesion de carga
- Cobro por energia e idle fee
- Penalidad automatica por no-show
- Consulta de estado de cuenta
- Panel web con wizard interactivo y mapa de estaciones
- Despliegue con Docker Compose en AWS Academy EC2
- API Gateway Nginx con ruteo hacia Django y microservicios Flask
- Redis/Celery para eventos, no-show, cache warming y reportes
- Consumo de servicio aliado y Open Charge Map mediante adapters
- i18n bilingue con gettext
- `usuarios-service` para que el estado de cuenta tambien quede extraido del BFF

## Mapa de paginas

- [[Decisiones-Arquitectura]]
- [[Patrones-Usados]]
- [[Diagrama-Clases]]
- [[Diagrama-Secuencia]]
- [[API-Gateway]]
- [[Pruebas-y-Evidencias]]

## Como organizamos cada caso en esta wiki

Para cada decision o patron que documentamos, usamos esta estructura:

- `Modulo`: a que parte del sistema corresponde.
- `Por que lo hicimos`: que problema o riesgo tecnico encontramos.
- `Que hicimos`: patron o decision arquitectonica aplicada y por que.
- `Snippet clave`: fragmento real del codigo que lo evidencia.
- `Que ganamos`: beneficio concreto que nos dio esa decision.

## Arquitectura resumida

- `nginx`: API Gateway y punto unico de entrada en el puerto 80.
- `web-bff`: Django/DRF para UI, i18n, fallback local y rutas no extraidas.
- `services/reservas_service`: microservicio Flask de disponibilidad y reservas.
- `services/operacion_service`: microservicio Flask de estaciones y sesiones.
- `services/pagos_service`: microservicio Flask de cobros.
- `services/integraciones_service`: microservicio Flask de system-info, aliado y Open Charge Map.
- `services/usuarios_service`: microservicio Flask de estado de cuenta.
- `postgres`: persistencia principal.
- `redis`: broker/cache para Celery e integraciones resilientes.
- `celery-worker` / `celery-beat`: tareas asincronas y programadas.
- `shared`: enums, excepciones, utilidades, panel web y tareas asincronas.

## Bono de excelencia arquitectonica

Para optar al bono, todas las APIs publicas de negocio quedaron detras de microservicios Flask: reservas, operacion, pagos, integraciones y usuarios. Django conserva el rol de BFF/UI/admin. La evidencia automatica esta en `GET /api/v1/system-info`, campo `architecture.business_api_migration_percentage=100`, y en `scripts/verify_entrega2.sh`.

## Flujo transaccional end-to-end

1. Cliente consulta disponibilidad (`GET /api/v1/disponibilidad`).
2. Cliente crea reserva (`POST /api/v1/reservas`).
3. Cliente confirma reserva (`POST /api/v1/reservas/{id}/confirmar`).
4. Cliente hace check-in con token (`POST /api/v1/reservas/{id}/check-in`).
5. Sistema inicia sesion de carga (`POST /api/v1/sesiones/iniciar`).
6. Sistema finaliza sesion y genera cobros de energia e idle (`POST /api/v1/sesiones/{id}/finalizar`).
7. Cliente consulta cobros (`GET /api/v1/cobros`).
8. Cliente consulta estado de cuenta (`GET /api/v1/cuenta`).
9. Celery procesa eventos de dominio, no-show vencidas, cache warming y reporte operativo.

## Convenciones de lectura

- Tratamos de trazar cada decision hasta el archivo concreto del repositorio.
- Los snippets son representativos y compatibles con el codigo actual.
- Las evidencias de pruebas incluyen fecha y comandos reproducibles.
