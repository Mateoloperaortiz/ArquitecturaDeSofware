# Patrones Usados

## Builder (`reservas/domain/reserva_builder.py`)

Construye `Reserva` con interfaz fluida y valida invariantes antes de persistir:

- Ventana valida
- Usuario habilitado
- Compatibilidad vehiculo-cargador
- Estacion abierta
- No solapamiento

## Factory (`pagos/infra/factory.py`)

`PaymentGatewayFactory` selecciona implementacion segun `PAYMENT_BACKEND`:

- `MOCK` -> `MockPasarelaPago`
- `REAL` -> `RealPasarelaPago`

### Evidencia por variable de entorno

Configuracion:

```bash
export PAYMENT_BACKEND=MOCK
```

Resultado esperado:

- `PaymentGatewayFactory.crear()` retorna `MockPasarelaPago`.
- `autorizar(...)` genera un id con prefijo `mock-`.

Configuracion:

```bash
export PAYMENT_BACKEND=REAL
```

Resultado esperado:

- `PaymentGatewayFactory.crear()` retorna `RealPasarelaPago`.
- `autorizar(...)` genera un id con prefijo `real-`.

## Service Layer

- `ReservaService`
- `SesionCargaService`
- `CobroService`

Cada uno concentra reglas de negocio y transacciones; la API solo orquesta.
