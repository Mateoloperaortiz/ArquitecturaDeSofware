# Diagrama de Clases (Mermaid)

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
Reserva "1" --> "0..*" Cobro : no_show/reserva
SesionCarga "1" --> "0..*" Cobro : energia/idle
```

## Reglas clave

- Sin doble reserva en franjas solapadas por cargador.
- Sin check-in dentro de `gracia_minutos` -> `NO_SHOW` + cobro.
- Si se libera tarde el cargador tras finalizar carga -> `IDLE`.
