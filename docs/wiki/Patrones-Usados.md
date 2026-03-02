# Patrones Usados

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Diagrama-Clases]] | [[Diagrama-Secuencia]] | [[API-Gateway]] | [[Pruebas-y-Evidencias]]

## Caso 1: Procesamiento de Reservas

- `Modulo`: `reservas`
- `Por que lo hicimos`: crear una reserva combina varias validaciones — ventana horaria, compatibilidad del conector, estado del usuario y que no se solape con otra reserva existente. Si eso quedaba todo en la vista, se iba a convertir en un metodo gigante imposible de testear.
- `Que hicimos`:
  - `Service Layer`: `ReservaService` orquesta el flujo transaccional.
  - `Builder`: `ReservaBuilder` valida las invariantes paso a paso antes de persistir.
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

- `Que ganamos`: la vista/API solo delega — las reglas quedan centralizadas y cada una se puede testear por separado. Este fue el patron mas util del proyecto porque nos permitio manejar toda la complejidad de la creacion sin ensuciar la capa de presentacion.

---

## Caso 2: Seleccion de Pasarela de Pago por Entorno

- `Modulo`: `pagos`
- `Por que lo hicimos`: necesitabamos poder probar el flujo de pagos sin depender de una pasarela real, pero tambien tener la opcion de conectar una cuando sea necesario. No queriamos que el servicio de cobros supiera cual pasarela estaba usando.
- `Que hicimos`:
  - `Factory`: `PaymentGatewayFactory` selecciona la implementacion segun `PAYMENT_BACKEND`.
  - `Abstraccion`: `CobroService` depende de `PasarelaPago`, no de la implementacion concreta.
- `Snippet clave` (`pagos/infra/factory.py`):

```python
backend = settings.PAYMENT_BACKEND
if backend == "MOCK":
    return MockPasarelaPago()
if backend == "REAL":
    return RealPasarelaPago()
raise ValidationError(f"PAYMENT_BACKEND no soportado: {backend}")
```

- `Que ganamos`: cambiar de pasarela es cuestion de cambiar una variable de entorno, sin tocar ni un controlador ni un modelo. Nos parecio buena idea separar el modulo de pagos asi para poder cambiar la pasarela sin tocar nada mas.

---

## Caso 3: Cierre de Sesion con Cobros Derivados

- `Modulo`: `operacion` + `pagos`
- `Por que lo hicimos`: al finalizar la sesion de carga hay que actualizar varios estados (sesion, reserva, cargador) y generar cobros de energia y posiblemente idle fee, todo en una sola operacion atomica. Si alguno de esos pasos falla, no queremos dejar el sistema en un estado inconsistente.
- `Que hicimos`:
  - `Service Layer`: `SesionCargaService.finalizar_sesion(...)` concentra toda la transicion de estados.
  - `Composicion de servicios`: usa `CobroService` para materializar los cobros.
  - `Transaccionalidad`: el metodo esta marcado con `@transaction.atomic`.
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

- `Que ganamos`: sesion, reserva, estado del cargador y cobros quedan siempre consistentes entre si. Si algo falla a mitad del proceso, Django revierte todo automaticamente.

---

## Caso 4: API Delgada (Orquestacion)

- `Modulo`: `api`
- `Por que lo hicimos`: meter reglas de dominio en los endpoints DRF eleva el acoplamiento y hace que las validaciones se dupliquen. Quisimos que la capa HTTP fuera lo mas delgada posible.
- `Que hicimos`:
  - `Thin Controllers`: las vistas validan la entrada y delegan al Service Layer.
  - `DI ligera`: `api/dependencies.py` centraliza la creacion de servicios.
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

- `Que ganamos`: los endpoints quedan simples y legibles, las reglas estan unificadas en los servicios, y agregar un nuevo endpoint no implica duplicar logica de negocio.
