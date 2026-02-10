# Decisiones de Arquitectura (ADR Resumido)

> Navegacion: [[Home]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Pruebas-y-Evidencias]]

## ADR-001: Service Layer para logica de negocio

- `Contexto`: las vistas DRF no deben concentrar reglas de estado ni transacciones.
- `Decision`: mover orquestacion a `ReservaService`, `SesionCargaService` y `CobroService`.
- `Impacto`: mayor testabilidad, menor duplicacion y mejor separacion por capas.
- `Evidencia`:
  - `reservas/application/reserva_service.py`
  - `operacion/application/sesion_carga_service.py`
  - `pagos/application/cobro_service.py`
  - `api/views.py`

## ADR-002: Modularizacion por dominio

- `Contexto`: el flujo de negocio cruza usuarios, reservas, operacion y pagos.
- `Decision`: dividir en apps Django por bounded context (`usuarios`, `reservas`, `operacion`, `pagos`, `api`, `shared`).
- `Impacto`: acoplamiento menor y ownership mas claro por modulo.
- `Evidencia`:
  - Estructura de carpetas en raiz del repositorio.
  - Modelos y servicios agrupados por dominio.

## ADR-003: Builder para creacion de reservas validas

- `Contexto`: la construccion de `Reserva` exige validaciones encadenadas.
- `Decision`: encapsular precondiciones en `ReservaBuilder`.
- `Impacto`: invariantes expresadas en un solo punto y creacion de reservas consistente.
- `Evidencia`:
  - `reservas/domain/reserva_builder.py`
  - `tests/test_reserva_builder.py`

## ADR-004: Factory para pasarela de pago configurable

- `Contexto`: se requiere alternar backend de pagos real/simulado por entorno.
- `Decision`: usar `PaymentGatewayFactory` gobernado por `PAYMENT_BACKEND`.
- `Impacto`: despliegue flexible y pruebas desacopladas de proveedores externos.
- `Evidencia`:
  - `pagos/infra/factory.py`
  - `tests/test_payment_factory.py`

## ADR-005: Regla no-show como comando operativo

- `Contexto`: marcar no-show depende de tiempo y ventana de gracia.
- `Decision`: exponer proceso en `manage.py procesar_no_show` para ejecucion programada.
- `Impacto`: operacion simple (cron/scheduler) sin agregar infraestructura de colas en esta fase.
- `Evidencia`:
  - `reservas/management/commands/procesar_no_show.py`
  - `reservas/application/reserva_service.py`
  - `tests/test_no_show.py`

## ADR-006: Configuracion de tarifas y politicas via settings

- `Contexto`: tarifas y politicas cambian por ambiente y ciclo de negocio.
- `Decision`: parametrizar (`PENALIDAD_NO_SHOW`, `TARIFA_KWH`, `TARIFA_IDLE_POR_MINUTO`, `RESERVA_GRACIA_MINUTOS`, `UMBRAL_BLOQUEO_NO_SHOW`).
- `Impacto`: ajustes operativos sin cambios de codigo.
- `Evidencia`:
  - `cargaya/settings.py`
  - Uso en servicios y modelos (`reservas`, `operacion`, `usuarios`).

## ADR-007: Persistencia local para iteracion rapida

- `Contexto`: etapa inicial de desarrollo y validacion funcional.
- `Decision`: usar SQLite local, manteniendo diseño portable a PostgreSQL.
- `Impacto`: setup minimo para pruebas, con migraciones como contrato de evolucion.
- `Evidencia`:
  - Configuracion de DB en `cargaya/settings.py`
  - Migraciones en cada app (`*/migrations/`).
