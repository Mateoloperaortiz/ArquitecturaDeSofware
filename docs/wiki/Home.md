# CargaYA Wiki Tecnica

## Objetivo

Nucleo transaccional para reservas de cargadores EV con:

- Reserva por franja
- Check-in con token
- Sesion de carga
- Cobro por energia e idle fee
- Penalidad por no-show

## Arquitectura

- `usuarios`: usuario custom y vehiculos
- `reservas`: entidad reserva, builder y service layer
- `operacion`: estaciones, cargadores y sesiones
- `pagos`: cobros, factory de pasarela e integracion mock/real
- `api`: DRF con vistas delgadas
- `shared`: enums, excepciones y utilidades

## Patrones aplicados

- Service Layer
- Builder
- Factory
- Inyeccion de dependencias ligera

## Evidencia de calidad

- Vistas delgadas con logica en servicios
- Reglas de negocio centralizadas
- Tests unitarios + integracion ligera
