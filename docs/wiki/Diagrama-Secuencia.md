# Diagrama de Secuencia — Finalizar Sesion de Carga

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Pruebas-y-Evidencias]] | [[API-Gateway]]

## Flujo modelado

Elegimos documentar la finalizacion de sesion de carga porque es la operacion mas compleja del sistema: cruza 3 bounded contexts (`operacion`, `reservas`, `pagos`), tiene 2 calculos de costos, interactua con la pasarela de pago y tiene un cobro condicional (idle fee). Es la operacion donde mas decisiones arquitectonicas confluyen.

## Diagrama — Finalizar Sesion

```mermaid
sequenceDiagram
    autonumber
    participant Cliente
    participant View as SesionFinalizarView
    participant Service as SesionCargaService
    participant Sesion as SesionCarga
    participant Reserva as Reserva
    participant Cargador as Cargador
    participant Cobro as CobroService
    participant Pasarela as PasarelaPago

    Cliente->>View: POST /api/v1/sesiones/{id}/finalizar<br/>{kwh_consumidos, liberado_en}
    View->>View: Validar entrada (FinalizarSesionSerializer)
    View->>Service: finalizar_sesion(sesion_id, kwh, liberado_en)

    Note over Service: @transaction.atomic

    Service->>Service: Validar sesion INICIADA y liberado_en >= fin
    alt Estado invalido / tiempo invalido
        Service-->>View: raise ConflictError
        View-->>Cliente: 409/400
    end
    Service->>Sesion: Actualizar fin_carga_real, liberado_en, kwh, estado=FINALIZADA

    Service->>Reserva: Actualizar estado=COMPLETADA (requiere CHECKED_IN)

    Service->>Cargador: estado = DISPONIBLE
    Cargador->>Cargador: save()

    Note over Service: Calcular costo energia = kwh * TARIFA_KWH

    Service->>Cobro: generar_cobro(SESION, ENERGIA, monto, capturar=True)
    Cobro->>Pasarela: autorizar(monto)
    Pasarela-->>Cobro: transaccion_id
    Cobro->>Cobro: persistir estado AUTORIZADO/CAPTURADO
    Cobro-->>Service: cobro_energia

    Note over Service: Calcular idle fee<br/>exceso = liberado_en - fin_carga - tolerancia

    alt idle fee > 0
        Service->>Cobro: generar_cobro(SESION, IDLE, idle_fee, capturar=True)
        Cobro->>Pasarela: autorizar(idle_fee)
        Pasarela-->>Cobro: transaccion_id
        Cobro->>Cobro: persistir estado AUTORIZADO/CAPTURADO
        Cobro-->>Service: cobro_idle
    end

    Service-->>View: (sesion, [cobros])
    View-->>Cliente: 200 OK {sesion_id, estado, cobros}
```

## Diagrama — Crear Reserva

```mermaid
sequenceDiagram
    autonumber
    participant Cliente
    participant View as ReservaCreateView
    participant Service as ReservaService
    participant Builder as ReservaBuilder
    participant Horario as estacion_esta_abierta
    participant DB as Database

    Cliente->>View: POST /api/v1/reservas<br/>{usuario_id, vehiculo_id, cargador_id, ventana_inicio, ventana_fin}
    View->>View: Validar entrada (ReservaCreateSerializer)
    View->>Service: crear_reserva(**datos)

    Note over Service: @transaction.atomic

    Service->>DB: Buscar usuario, vehiculo, cargador
    alt Entidad no encontrada
        Service-->>View: raise NotFoundError
        View-->>Cliente: 404
    end

    Service->>Builder: con_usuario().con_vehiculo().con_cargador().con_ventana()
    Builder->>Builder: _validar_campos_requeridos()
    Builder->>Builder: _validar_ventana() — inicio < fin, inicio en futuro
    Builder->>Builder: _validar_usuario_habilitado() — cuenta activa, strikes < umbral
    Builder->>Builder: _validar_vehiculo_usuario() — vehiculo pertenece al usuario
    Builder->>Horario: estacion_esta_abierta(horario, activa, inicio)
    Horario-->>Builder: True/False
    Builder->>Builder: _validar_estacion_y_conector() — estacion abierta, conector compatible
    Builder->>DB: Verificar solapamiento de franjas
    alt Validacion falla
        Builder-->>Service: raise ValidationError / ConflictError
        Service-->>View: propaga excepcion
        View-->>Cliente: 400/409
    end

    Builder-->>Service: Reserva (sin persistir)
    Service->>DB: reserva.save()
    Service-->>View: reserva creada
    View-->>Cliente: 201 Created {reserva}
```

## Como leer los diagramas

### Finalizar Sesion
1. **Entrada**: el cliente manda `kwh_consumidos` y opcionalmente `liberado_en` (cuando saco el auto del cargador). La vista valida que los datos tengan el formato correcto con DRF antes de pasar al servicio.
2. **Transaccion atomica**: todo el flujo corre dentro de `@transaction.atomic`. Si algo falla en el medio, Django revierte todo automaticamente — no quedan estados inconsistentes en la base de datos.
3. **Cierre de sesion**: `SesionCargaService.finalizar_sesion()` valida que la sesion este en estado correcto, que `liberado_en` no sea anterior al fin de carga, y persiste el cierre en la entidad.
4. **Transicion de reserva**: el mismo servicio cambia la reserva a `COMPLETADA`. Esto solo es valido si la reserva estaba en `CHECKED_IN`, de lo contrario lanza error.
5. **Liberacion del cargador**: el cargador vuelve a `DISPONIBLE` para que otro usuario pueda reservarlo.
6. **Cobro de energia**: calculamos `kwh * TARIFA_KWH` y generamos un cobro que se autoriza y captura directamente via la pasarela de pago.
7. **Cobro idle (condicional)**: si el usuario demoro mas de `IDLE_TOLERANCIA_MINUTOS` en sacar el auto despues de que termino la carga, cobramos `exceso_minutos * TARIFA_IDLE_POR_MINUTO`. Este cobro solo se genera si hay exceso real.
8. **Respuesta**: la vista serializa la sesion y todos los cobros generados y los devuelve al cliente.

### Crear Reserva
1. **Entrada**: el cliente manda los IDs de usuario, vehiculo y cargador, junto con la ventana horaria.
2. **Resolucion de entidades**: el servicio busca las entidades en base de datos y lanza `NotFoundError` si alguna no existe.
3. **Builder**: `ReservaBuilder` ejecuta 6 validaciones en cadena antes de construir la reserva.
4. **Validacion de horario**: usa `estacion_esta_abierta()` de `operacion/domain/horario.py` para verificar que la estacion estara abierta.
5. **Anti-solapamiento**: consulta la base de datos para verificar que no haya otra reserva activa en la misma franja y cargador.
6. **Persistencia**: solo si todas las validaciones pasan, el servicio persiste la reserva.

## Trazabilidad a codigo

| Paso del diagrama | Archivo | Metodo/Funcion |
|---|---|---|
| Validar entrada (Finalizar) | `api/views.py` | `SesionFinalizarView.post()` |
| `finalizar_sesion()` | `operacion/application/sesion_carga_service.py` | `SesionCargaService.finalizar_sesion()` |
| Validacion de tiempos | `operacion/application/sesion_carga_service.py` | `SesionCargaService.finalizar_sesion()` |
| Transicion de reserva | `operacion/application/sesion_carga_service.py` | `SesionCargaService.finalizar_sesion()` |
| Calculo energia | `operacion/application/sesion_carga_service.py` | `_calcular_costo_energia()` |
| Calculo idle fee | `operacion/application/sesion_carga_service.py` | `_calcular_idle_fee()` |
| `generar_cobro()` | `pagos/application/cobro_service.py` | `CobroService.generar_cobro()` |
| Pasarela de pago | `pagos/infra/factory.py` | `PaymentGatewayFactory.crear()` |
| Validar entrada (Reserva) | `api/views.py` | `ReservaCreateView.post()` |
| `crear_reserva()` | `reservas/application/reserva_service.py` | `ReservaService.crear_reserva()` |
| Builder validaciones | `reservas/domain/reserva_builder.py` | `ReservaBuilder.build()` |
| Validacion de horario | `operacion/domain/horario.py` | `estacion_esta_abierta()` |
