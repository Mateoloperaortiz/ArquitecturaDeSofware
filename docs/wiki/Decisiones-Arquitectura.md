# Decisiones de Arquitectura

## 1) Service Layer

Se separa la logica de negocio de la capa web para cumplir SOLID y mantener vistas DRF minimalistas.

## 2) Apps por dominio

Se eligio modular por contexto de negocio (`reservas`, `operacion`, `pagos`, `usuarios`) para reducir acoplamiento.

## 3) User custom

`usuarios.Usuario` extiende `AbstractUser` para incorporar `estado_cuenta` y `strikes_no_show` sin perfiles acoplados.

## 4) Regla no-show programable

Se implementa `manage.py procesar_no_show`, integrable con cron, evitando complejidad de infraestructura en esta fase.

## 5) Configuracion por settings

Tarifas y politicas (`gracia`, `idle`, `penalidad`) son configurables por variables de entorno.

## 6) Persistencia

SQLite para iteracion local, con modelo portable a PostgreSQL.
