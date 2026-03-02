# CargaYA Wiki Tecnica

## Que construimos

Desarrollamos un sistema para gestionar reservas de cargadores electricos (EV). La idea es que un usuario pueda reservar un cargador por franja horaria, hacer check-in con un token, iniciar y finalizar la sesion de carga, y que el sistema le cobre automaticamente por la energia consumida y el tiempo extra que dejó ocupado el cargador. Tambien implementamos la penalidad automatica cuando alguien reserva y no aparece.

Las funcionalidades principales son:

- Reserva por franja horaria
- Check-in por token
- Inicio y cierre de sesion de carga
- Cobro por energia e idle fee
- Penalidad automatica por no-show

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

- `usuarios`: `Usuario` custom + `Vehiculo`.
- `reservas`: entidad `Reserva`, `ReservaBuilder`, `ReservaService`.
- `operacion`: `Estacion`, `Cargador`, `SesionCarga`, `SesionCargaService`.
- `pagos`: `Cobro`, `CobroService`, `PaymentGatewayFactory`, pasarelas `MOCK/REAL`.
- `api`: DRF con serializadores y vistas delgadas.
- `shared`: enums, excepciones y utilidades comunes.

## Flujo transaccional end-to-end

1. Cliente consulta disponibilidad (`GET /api/v1/disponibilidad`).
2. Cliente crea reserva (`POST /api/v1/reservas`).
3. Cliente confirma y hace check-in con token.
4. Sistema inicia/finaliza sesion de carga.
5. Sistema genera cobros de energia e idle.
6. Job de no-show procesa reservas vencidas y aplica penalidad.

## Convenciones de lectura

- Tratamos de trazar cada decision hasta el archivo concreto del repositorio.
- Los snippets son representativos y compatibles con el codigo actual.
- Las evidencias de pruebas incluyen fecha y comandos reproducibles.
