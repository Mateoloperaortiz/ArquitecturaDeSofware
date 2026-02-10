# Diagrama de Clases (Mermaid)

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Pruebas-y-Evidencias]]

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
  +puede_reservar()
  +registrar_no_show()
}

class Vehiculo {
  +id
  +placa
  +tipo_conector
  +capacidad_kwh
  +es_compatible()
}

class Estacion {
  +id
  +nombre
  +ubicacion
  +horario
  +operador
  +activa
  +esta_abierta()
}

class Cargador {
  +id
  +potencia_kw
  +tipos_conector
  +estado
  +verificar_disponibilidad()
  +marcar_fuera_servicio()
}

class Reserva {
  +id
  +ventana_inicio
  +ventana_fin
  +gracia_minutos
  +estado
  +token_check_in
  +confirmar()
  +cancelar()
  +registrar_check_in()
  +marcar_no_show()
  +completar()
}

class SesionCarga {
  +id
  +inicio_real
  +fin_carga_real
  +liberado_en
  +kwh_consumidos
  +estado
  +iniciar()
  +finalizar()
}

class Cobro {
  +id
  +referencia_tipo
  +referencia_id
  +tipo
  +monto
  +estado
  +marcar_autorizado()
  +capturar()
  +reembolsar()
}

Usuario "1" --> "0..*" Vehiculo : registra
Usuario "1" --> "0..*" Reserva : crea
Estacion "1" --> "1..*" Cargador : contiene
Cargador "1" --> "0..*" Reserva : recibe
Reserva "1" --> "0..1" SesionCarga : genera
Reserva "1" --> "0..*" Cobro : NO_SHOW
SesionCarga "1" --> "0..*" Cobro : ENERGIA/IDLE
```

## Como leer este diagrama

- `Usuario` es el agregado raiz de identidad y estado de cuenta.
- `Reserva` es el eje del flujo transaccional (confirmar, check-in, no-show, completar).
- `SesionCarga` existe solo si hubo check-in valido y transicion a carga real.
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
- `tests/test_reserva_builder.py`
- `tests/test_no_show.py`
- `tests/test_sesion_carga.py`
