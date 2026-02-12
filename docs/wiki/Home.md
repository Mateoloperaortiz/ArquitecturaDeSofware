# CargaYA Wiki Tecnica

## Objetivo del sistema

Nucleo transaccional para gestionar reservas y sesiones de carga EV con foco en:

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

## Estructura sugerida por modulo (segun ejemplo)

Cada caso documentado en esta wiki sigue esta plantilla:

- `Modulo`: componente o flujo de negocio.
- `Problema`: complejidad o riesgo tecnico detectado.
- `Solucion Arquitectonica`: patron(es) aplicados y justificacion.
- `Snippet clave`: fragmento real del codigo que evidencia la decision.
- `Resultado`: beneficio tecnico esperado.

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

- Se prioriza trazabilidad a archivos concretos del repositorio.
- Los snippets son representativos y compatibles con el codigo actual.
- Las evidencias de pruebas incluyen fecha y comandos reproducibles.
