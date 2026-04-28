# Diagrama de Clases (Mermaid)

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Diagrama-Secuencia]] | [[API-Gateway]] | [[Pruebas-y-Evidencias]]

## Vista principal del dominio

```mermaid
classDiagram
direction LR

class Usuario {
  +id
  +username
  +email
  +estado_cuenta : EstadoCuenta
  +strikes_no_show : int
}

class Vehiculo {
  +id
  +placa
  +tipo_conector
  +capacidad_kwh : Decimal
}

class Estacion {
  +id
  +nombre
  +ubicacion
  +horario
  +operador
  +activa : bool
}

class Cargador {
  +id
  +potencia_kw : Decimal
  +tipos_conector : JSON
  +estado : EstadoCargador
}

class Reserva {
  +id
  +ventana_inicio : datetime
  +ventana_fin : datetime
  +gracia_minutos : int
  +estado : EstadoReserva
  +token_check_in : str
  +check_in_realizado_en : datetime?
  +created_at : datetime
}

class SesionCarga {
  +id
  +inicio_real : datetime
  +fin_carga_real : datetime?
  +liberado_en : datetime?
  +kwh_consumidos : Decimal
  +estado : EstadoSesion
}

class Cobro {
  +id
  +referencia_tipo : TipoReferencia
  +referencia_id : int
  +tipo : TipoCobro
  +monto : Decimal
  +estado : EstadoCobro
  +transaccion_id : str
  +created_at : datetime
}

class PasarelaPago {
  <<abstract>>
  +autorizar(monto, referencia) str
  +capturar(transaccion_id) void
  +reembolsar(transaccion_id) void
}

class MockPasarelaPago {
  +autorizar(monto, referencia) str
  +capturar(transaccion_id) void
  +reembolsar(transaccion_id) void
}

class RealPasarelaPago {
  +autorizar(monto, referencia) str
  +capturar(transaccion_id) void
  +reembolsar(transaccion_id) void
}

class PaymentGatewayFactory {
  +crear()$ PasarelaPago
}

class AllyServiceAdapter {
  +fetch_summary() dict
}

class OpenChargeMapAdapter {
  +fetch_stations() list
}

class ReservaBuilder {
  +con_usuario()
  +con_vehiculo()
  +con_cargador()
  +con_ventana()
  +con_gracia()
  +build() Reserva
}

class ReservaService {
  +disponibilidad()
  +crear_reserva()
  +confirmar_reserva()
  +registrar_check_in()
  +cancelar_reserva()
  +marcar_no_show_vencidas()
}

class SesionCargaService {
  +iniciar_sesion()
  +finalizar_sesion()
  +calcular_costo_total()
}

class CobroService {
  +generar_cobro()
  +capturar_cobro()
  +reembolsar_cobro()
  +listar_cobros()
}

Usuario "1" --> "0..*" Vehiculo : registra
Usuario "1" --> "0..*" Reserva : crea
Estacion "1" --> "1..*" Cargador : contiene
Cargador "1" --> "0..*" Reserva : recibe
Reserva "1" --> "0..1" SesionCarga : genera
Reserva "1" --> "0..*" Cobro : NO_SHOW
SesionCarga "1" --> "0..*" Cobro : ENERGIA/IDLE
ReservaService ..> ReservaBuilder : usa
ReservaService ..> Reserva : persiste/transiciona
ReservaService ..> CobroService : compone
SesionCargaService ..> SesionCarga : persiste/transiciona
SesionCargaService ..> CobroService : compone
CobroService ..> PasarelaPago : delega pagos
PaymentGatewayFactory ..> PasarelaPago : crea
MockPasarelaPago --|> PasarelaPago : implementa
RealPasarelaPago --|> PasarelaPago : implementa
OpenChargeMapAdapter ..> Cargador : normaliza estaciones externas
```

## Enums de dominio

```mermaid
classDiagram
class EstadoCuenta {
  <<enumeration>>
  ACTIVA
  BLOQUEADA
}

class EstadoCargador {
  <<enumeration>>
  DISPONIBLE
  OCUPADO
  FUERA_SERVICIO
}

class EstadoReserva {
  <<enumeration>>
  PENDIENTE
  CONFIRMADA
  CHECKED_IN
  CANCELADA
  NO_SHOW
  COMPLETADA
}

class EstadoSesion {
  <<enumeration>>
  INICIADA
  FINALIZADA
}

class TipoCobro {
  <<enumeration>>
  RESERVA
  ENERGIA
  IDLE
  NO_SHOW
}

class EstadoCobro {
  <<enumeration>>
  PENDIENTE
  AUTORIZADO
  CAPTURADO
  REEMBOLSADO
  FALLIDO
}

class TipoReferencia {
  <<enumeration>>
  RESERVA
  SESION
}
```

## Lo que implementamos y lo que nos faltaria si lo expandieramos

- Clases de dominio implementadas en esta entrega (7): `Usuario`, `Vehiculo`, `Estacion`, `Cargador`, `Reserva`, `SesionCarga`, `Cobro`
- Abstracciones e infraestructura implementadas (5): `PasarelaPago` (ABC), `MockPasarelaPago`, `RealPasarelaPago`, `AllyServiceAdapter`, `OpenChargeMapAdapter`
- Services implementados (3): `ReservaService`, `SesionCargaService`, `CobroService`
- Builders/Factories implementados (2): `ReservaBuilder`, `PaymentGatewayFactory`
- Enums implementados (6): `EstadoCuenta`, `EstadoCargador`, `EstadoReserva`, `EstadoSesion`, `TipoCobro`, `EstadoCobro`, `TipoReferencia`
- Lo que nos faltaria si continuaramos el proyecto: `MantenimientoCargador`, `TarifaDinamica`, `Factura`, `Reembolso`, `Notificacion`

## Como leer este diagrama

- Las entidades Django (`models.py`) modelan estado y relaciones persistidas.
- Las reglas de negocio y transiciones viven en `Service Layer` y `ReservaBuilder`.
- `Reserva` es el eje del flujo transaccional (crear, confirmar, check-in, cancelar/no-show/completar).
- `Cobro` se asocia por referencia polimorfica (`RESERVA` o `SESION`).
- `PasarelaPago` es una abstraccion (ABC) con dos implementaciones concretas; `CobroService` depende de la abstraccion y `PaymentGatewayFactory` decide cual instanciar segun `PAYMENT_BACKEND`.

## Reglas de negocio trazadas

- No hay doble reserva por cargador con ventana solapada.
- Solo se puede reservar si la estacion estara abierta en la franja (validacion de horario).
- El vehiculo debe ser compatible con el tipo de conector del cargador.
- El vehiculo debe pertenecer al usuario que reserva.
- El usuario debe tener cuenta activa y menos strikes que el umbral.
- Check-in invalido o fuera de flujo no cambia estado de reserva.
- No-show marca reserva, suma strike al usuario y genera cobro de penalidad.
- Usuarios con strikes >= umbral quedan con cuenta bloqueada.
- Finalizar sesion genera cobro de energia y puede generar idle fee.
- Todos los cobros pasan por autorizacion y captura en la pasarela.

## Evidencia en codigo

- `usuarios/models.py`
- `reservas/models.py`
- `operacion/models.py`
- `pagos/models.py`
- `pagos/infra/pasarela.py`
- `pagos/infra/factory.py`
- `pagos/infra/mock_pasarela.py`
- `pagos/infra/real_pasarela.py`
- `services/integraciones_service/adapters.py`
- `reservas/domain/reserva_builder.py`
- `reservas/application/reserva_service.py`
- `operacion/application/sesion_carga_service.py`
- `pagos/application/cobro_service.py`
- `shared/domain/enums.py`
- `tests/test_reserva_builder.py`
- `tests/test_no_show.py`
- `tests/test_sesion_carga.py`
