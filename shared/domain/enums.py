"""Enums de dominio compartidos."""

from django.db import models


class EstadoCuenta(models.TextChoices):
    ACTIVA = "ACTIVA", "Activa"
    BLOQUEADA = "BLOQUEADA", "Bloqueada"


class EstadoCargador(models.TextChoices):
    DISPONIBLE = "DISPONIBLE", "Disponible"
    OCUPADO = "OCUPADO", "Ocupado"
    FUERA_SERVICIO = "FUERA_SERVICIO", "Fuera de servicio"


class EstadoReserva(models.TextChoices):
    PENDIENTE = "PENDIENTE", "Pendiente"
    CONFIRMADA = "CONFIRMADA", "Confirmada"
    CHECKED_IN = "CHECKED_IN", "Checked-in"
    CANCELADA = "CANCELADA", "Cancelada"
    NO_SHOW = "NO_SHOW", "No show"
    COMPLETADA = "COMPLETADA", "Completada"


class EstadoSesion(models.TextChoices):
    INICIADA = "INICIADA", "Iniciada"
    FINALIZADA = "FINALIZADA", "Finalizada"


class TipoCobro(models.TextChoices):
    RESERVA = "RESERVA", "Reserva"
    ENERGIA = "ENERGIA", "Energia"
    IDLE = "IDLE", "Idle"
    NO_SHOW = "NO_SHOW", "No show"


class EstadoCobro(models.TextChoices):
    PENDIENTE = "PENDIENTE", "Pendiente"
    AUTORIZADO = "AUTORIZADO", "Autorizado"
    CAPTURADO = "CAPTURADO", "Capturado"
    REEMBOLSADO = "REEMBOLSADO", "Reembolsado"
    FALLIDO = "FALLIDO", "Fallido"


class TipoReferencia(models.TextChoices):
    RESERVA = "RESERVA", "Reserva"
    SESION = "SESION", "Sesion"
