# CargaYA Wiki Tecnica

## Que construimos

Desarrollamos un sistema para gestionar reservas de cargadores electricos (EV). La idea es que un usuario pueda reservar un cargador por franja horaria, hacer check-in con un token, iniciar y finalizar la sesion de carga, y que el sistema le cobre automaticamente por la energia consumida y el tiempo extra que dejo ocupado el cargador. Tambien implementamos la penalidad automatica cuando alguien reserva y no aparece.

Ademas, el sistema incluye un **panel web interactivo** (wizard de 5 pasos) que permite recorrer el flujo completo de reserva desde un navegador, con mapa de estaciones, estimacion de costos y historial de cobros.

Las funcionalidades principales son:

- Reserva por franja horaria con validacion de disponibilidad y horario
- Check-in por token
- Inicio y cierre de sesion de carga
- Cobro por energia e idle fee
- Penalidad automatica por no-show
- Consulta de estado de cuenta
- Panel web con wizard interactivo y mapa de estaciones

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

- `usuarios`: `Usuario` custom (AUTH_USER_MODEL) + `Vehiculo`.
- `reservas`: entidad `Reserva`, `ReservaBuilder`, `ReservaService`.
- `operacion`: `Estacion`, `Cargador`, `SesionCarga`, `SesionCargaService`, `estacion_esta_abierta()`.
- `pagos`: `Cobro`, `CobroService`, `PasarelaPago` (ABC), `PaymentGatewayFactory`, pasarelas `MOCK/REAL`.
- `api`: DRF con serializadores y vistas delgadas (`DisponibilidadView`, `ReservaCreateView`, `CuentaView`, etc.).
- `shared`: enums, excepciones, utilidades (`decimalize`, `parse_iso_datetime`), panel web (vista `home`, template `index.html`, `app.js`, `app.css`), seed de datos demo.

## Flujo transaccional end-to-end

1. Cliente consulta disponibilidad (`GET /api/v1/disponibilidad`).
2. Cliente crea reserva (`POST /api/v1/reservas`).
3. Cliente confirma reserva (`POST /api/v1/reservas/{id}/confirmar`).
4. Cliente hace check-in con token (`POST /api/v1/reservas/{id}/check-in`).
5. Sistema inicia sesion de carga (`POST /api/v1/sesiones/iniciar`).
6. Sistema finaliza sesion y genera cobros de energia e idle (`POST /api/v1/sesiones/{id}/finalizar`).
7. Cliente consulta cobros (`GET /api/v1/cobros`).
8. Job de no-show procesa reservas vencidas y aplica penalidad (`manage.py procesar_no_show`).

## Convenciones de lectura

- Tratamos de trazar cada decision hasta el archivo concreto del repositorio.
- Los snippets son representativos y compatibles con el codigo actual.
- Las evidencias de pruebas incluyen fecha y comandos reproducibles.
