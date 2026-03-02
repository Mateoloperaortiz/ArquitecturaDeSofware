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
  +estado_cuenta
  +strikes_no_show
}

class Vehiculo {
  +id
  +placa
  +tipo_conector
  +capacidad_kwh
}

class Estacion {
  +id
  +nombre
  +ubicacion
  +horario
  +operador
  +activa
}

class Cargador {
  +id
  +potencia_kw
  +tipos_conector
  +estado
}

class Reserva {
  +id
  +ventana_inicio
  +ventana_fin
  +gracia_minutos
  +estado
  +token_check_in
}

class SesionCarga {
  +id
  +inicio_real
  +fin_carga_real
  +liberado_en
  +kwh_consumidos
  +estado
}

class Cobro {
  +id
  +referencia_tipo
  +referencia_id
  +tipo
  +monto
  +estado
}

class ReservaBuilder {
  +con_usuario()
  +con_vehiculo()
  +con_cargador()
  +con_ventana()
  +con_gracia()
  +build()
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
}

class CobroService {
  +generar_cobro()
  +capturar_cobro()
  +reembolsar_cobro()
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
SesionCargaService ..> SesionCarga : persiste/transiciona
SesionCargaService ..> CobroService : compone
```

## Lo que implementamos y lo que nos faltaria si lo expandieramos

- Clases implementadas en esta entrega (7):
  - `Usuario`, `Vehiculo`, `Estacion`, `Cargador`, `Reserva`, `SesionCarga`, `Cobro`
- Lo que nos faltaria si continuaramos el proyecto (5):
  - `MantenimientoCargador`, `TarifaDinamica`, `Factura`, `Reembolso`, `Notificacion`
- Avance del modelo para esta entrega:
  - **7 / 12 = 58.3%**

## Como leer este diagrama

- Las entidades Django (`models.py`) modelan estado y relaciones persistidas.
- Las reglas de negocio y transiciones viven en `Service Layer` y `ReservaBuilder`.
- `Reserva` es el eje del flujo transaccional (crear, confirmar, check-in, cancelar/no-show/completar).
- `Cobro` se asocia por referencia polimorfica (`RESERVA` o `SESION`).

## Reglas de negocio trazadas

- No hay doble reserva por cargador con ventana solapada.
- Check-in invalido o fuera de flujo no cambia estado de reserva.
- No-show marca reserva, suma strike al usuario y genera cobro.
- Finalizar sesion genera cobro de energia y puede generar idle fee.

## Evidencia en codigo

- `usuarios/models.py`
- `reservas/models.py`
- `operacion/models.py`
- `pagos/models.py`
- `reservas/domain/reserva_builder.py`
- `reservas/application/reserva_service.py`
- `operacion/application/sesion_carga_service.py`
- `pagos/application/cobro_service.py`
- `tests/test_reserva_builder.py`
- `tests/test_no_show.py`
- `tests/test_sesion_carga.py`
