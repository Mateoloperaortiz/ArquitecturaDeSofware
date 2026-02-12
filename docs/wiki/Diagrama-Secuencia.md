# Diagrama de Secuencia — Finalizar Sesion de Carga

> Navegacion: [[Home]] | [[Decisiones-Arquitectura]] | [[Patrones-Usados]] | [[Diagrama-Clases]] | [[Pruebas-y-Evidencias]] | [[API-Gateway]]

## Flujo modelado

Se documenta la finalizacion de sesion de carga por ser la operacion mas compleja del sistema: cruza 3 bounded contexts (`operacion`, `reservas`, `pagos`), ejecuta 2 calculos de costos, interactua con la pasarela de pago y evalua condicionalmente el idle fee.

## Diagrama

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

## Lectura del diagrama

1. **Entrada**: el cliente envia `kwh_consumidos` y opcionalmente `liberado_en` (momento en que libero el cargador). La vista valida la estructura con DRF.
2. **Transaccion atomica**: todo el flujo corre dentro de `@transaction.atomic`. Si cualquier paso falla, se revierte la base de datos completa.
3. **Cierre de sesion**: `SesionCargaService.finalizar_sesion()` valida estado de sesion, valida `liberado_en` y persiste `FIN/ESTADO` en la entidad.
4. **Transicion de reserva**: el mismo servicio mueve la reserva a `COMPLETADA` (solo valido desde `CHECKED_IN`).
5. **Liberacion del cargador**: el cargador vuelve a `DISPONIBLE` para futuras reservas.
6. **Cobro de energia**: se calcula `kwh * TARIFA_KWH` y se genera un cobro que se autoriza y captura via la pasarela.
7. **Cobro idle (condicional)**: si el usuario tardo mas de `IDLE_TOLERANCIA_MINUTOS` en liberar el cargador despues de finalizar la carga, se cobra `exceso_minutos * TARIFA_IDLE_POR_MINUTO`.
8. **Respuesta**: la vista serializa la sesion y la lista de cobros generados.

## Trazabilidad a codigo

| Paso del diagrama | Archivo | Metodo/Linea |
|---|---|---|
| Validar entrada | `api/views.py` | `SesionFinalizarView.post()` |
| `finalizar_sesion()` | `operacion/application/sesion_carga_service.py` | `SesionCargaService.finalizar_sesion()` |
| Validacion de tiempos (`liberado_en`) | `operacion/application/sesion_carga_service.py` | `SesionCargaService.finalizar_sesion()` |
| Transicion de reserva a completada | `operacion/application/sesion_carga_service.py` | `SesionCargaService.finalizar_sesion()` |
| Calculo energia | `operacion/application/sesion_carga_service.py` | `_calcular_costo_energia()` |
| Calculo idle fee | `operacion/application/sesion_carga_service.py` | `_calcular_idle_fee()` |
| `generar_cobro()` | `pagos/application/cobro_service.py` | `CobroService.generar_cobro()` |
| Pasarela de pago | `pagos/infra/factory.py` | `PaymentGatewayFactory.crear()` |
