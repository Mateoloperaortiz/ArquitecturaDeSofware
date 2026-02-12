"""Excepciones de dominio y aplicacion."""


class DomainError(Exception):
    """Error de regla de negocio."""


class NotFoundError(DomainError):
    """Entidad no encontrada."""


class ValidationError(DomainError):
    """Datos invalidos para una operacion."""


class ConflictError(DomainError):
    """Conflicto de estado o recurso duplicado."""
