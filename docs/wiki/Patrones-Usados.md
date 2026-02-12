# Patrones Usados

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Diagrama-Clases]] | [[Diagrama-Secuencia]] | [[API-Gateway]] | [[Pruebas-y-Evidencias]]

## Caso 1: Procesamiento de Reservas

- `Modulo`: `reservas`
- `Problema`: la creacion de reserva combina validaciones de ventana, compatibilidad tecnica, estado del usuario y regla anti-solapamiento.
- `Solucion Arquitectonica`:
  - `Service Layer`: `ReservaService` orquesta el flujo transaccional.
  - `Builder`: `ReservaBuilder` valida invariantes paso a paso antes de persistir.
  - `Inyeccion de dependencias`: `ReservaService` recibe `CobroService` por constructor.
- `Snippet clave` (`reservas/application/reserva_service.py`):

```python
builder = (
    ReservaBuilder()
    .con_usuario(usuario)
    .con_vehiculo(vehiculo)
    .con_cargador(cargador)
    .con_ventana(ventana_inicio, ventana_fin)
)
if gracia_minutos is not None:
    builder = builder.con_gracia(gracia_minutos)
reserva = builder.build()
reserva.save()
```

- `Resultado`: la vista/API delega y las reglas quedan centralizadas y testeables.

## Caso 2: Seleccion de Pasarela de Pago por Entorno

- `Modulo`: `pagos`
- `Problema`: el dominio debe cambiar entre pasarela simulada y real sin tocar servicios de negocio.
- `Solucion Arquitectonica`:
  - `Factory`: `PaymentGatewayFactory` selecciona implementacion via `PAYMENT_BACKEND`.
  - `Abstraccion`: `CobroService` depende de `PasarelaPago`, no de implementaciones concretas.
- `Snippet clave` (`pagos/infra/factory.py`):

```python
backend = settings.PAYMENT_BACKEND
if backend == "MOCK":
    return MockPasarelaPago()
if backend == "REAL":
    return RealPasarelaPago()
raise ValidationError(f"PAYMENT_BACKEND no soportado: {backend}")
```

- `Resultado`: cambio de backend por configuracion, sin branching en controladores ni modelos.

## Caso 3: Cierre de Sesion con Cobros Derivados

- `Modulo`: `operacion` + `pagos`
- `Problema`: al finalizar sesion se deben sincronizar estados y generar cobros de energia e idle en una sola unidad de trabajo.
- `Solucion Arquitectonica`:
  - `Service Layer`: `SesionCargaService.finalizar_sesion(...)` concentra transicion de estados.
  - `Composicion de servicios`: usa `CobroService` para materializar los cobros.
  - `Transaccionalidad`: metodo marcado con `@transaction.atomic`.
- `Snippet clave` (`operacion/application/sesion_carga_service.py`):

```python
if liberado_en is not None and liberado_en < fin:
    raise ValidationError("La fecha de liberacion no puede ser anterior al fin de carga")

sesion.fin_carga_real = fin
sesion.liberado_en = liberado_en or fin
sesion.kwh_consumidos = decimalize(kwh_consumidos)
sesion.estado = EstadoSesion.FINALIZADA
sesion.save(update_fields=["fin_carga_real", "liberado_en", "kwh_consumidos", "estado"])

sesion.reserva.estado = EstadoReserva.COMPLETADA
sesion.reserva.save(update_fields=["estado"])
sesion.reserva.cargador.estado = EstadoCargador.DISPONIBLE
sesion.reserva.cargador.save(update_fields=["estado"])

cobro_energia = self._cobro_service.generar_cobro(
    referencia_tipo=TipoReferencia.SESION,
    referencia_id=sesion.id,
    tipo=TipoCobro.ENERGIA,
    monto=self._calcular_costo_energia(sesion.kwh_consumidos),
    capturar=True,
)
```

- `Resultado`: consistencia entre sesion, reserva, estado del cargador y cobros asociados.

## Caso 4: API Delgada (Orquestacion)

- `Modulo`: `api`
- `Problema`: meter reglas de dominio en endpoints DRF eleva acoplamiento y duplica validaciones.
- `Solucion Arquitectonica`:
  - `Thin Controllers`: vistas validan entrada y delegan al Service Layer.
  - `DI ligera`: `api/dependencies.py` centraliza creacion de servicios.
  - `Errores de dominio`: se traducen en respuestas HTTP controladas.
- `Snippet clave` (`api/views.py`):

```python
serializer = ReservaCreateSerializer(data=request.data)
serializer.is_valid(raise_exception=True)
try:
    reserva = get_reserva_service().crear_reserva(**serializer.validated_data)
except DomainError as exc:
    return _error_response(exc)
return Response(ReservaSerializer(reserva).data, status=status.HTTP_201_CREATED)
```

- `Resultado`: endpoints simples, reglas unificadas y menor costo de mantenimiento.
