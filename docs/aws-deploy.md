# Guía completa: desplegar CargaYA en AWS (cuenta personal)

> Despliegue **reproducible** sobre AWS personal usando CloudFormation. Crea EC2 + IAM Role + Security Group + Elastic IP en una sola operación. Pensado para la sustentación del Entregable 2 y para que cualquier compañero replique el entorno.

## TL;DR (si ya hiciste todo una vez)

```bash
# Re-deploy idempotente (cambia params según necesites)
aws cloudformation deploy \
  --stack-name cargaya-e2 \
  --template-file infra/aws/cargaya-stack.yml \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides \
      KeyName=cargaya-aws \
      RepoUrl=https://github.com/MateoLoperaOrtiz/ArquitecturaDeSofware.git \
      OpenChargeMapApiKey=<API_KEY>

# Ver outputs
aws cloudformation describe-stacks --stack-name cargaya-e2 \
  --query 'Stacks[0].Outputs' --output table
```

## Costo aproximado (us-east-1, on-demand)

| Recurso | Tamaño | Costo / mes |
|---|---|---|
| EC2 `t3.medium` | 24/7 | ~USD 30 |
| EBS gp3 | 30 GB | ~USD 2.40 |
| Elastic IP asociada | — | gratis si está asociada |
| Tráfico de salida | <1 GB | ~USD 0 |
| **Total ~** |  | **USD 32 / mes** |

> **Tip**: si solo la necesitas para la sustentación, apaga la EC2 entre demos. Con la stack levantada pero la instancia detenida, pagas solo EBS + EIP no asociada (~USD 5/mes).

## 0. Pre-requisitos

| Requisito | Comando |
|---|---|
| AWS CLI v2 | `brew install awscli` |
| Credenciales configuradas | `aws configure` (o `aws sso login`) |
| Región us-east-1 (cualquier región funciona; el template usa AMI por SSM) | `aws configure set region us-east-1` |
| Verificar identidad | `aws sts get-caller-identity` |

> ⚠️ **Buena práctica**: no usar el usuario `root`. Crear un IAM User con `AdministratorAccess` y configurarlo en `aws configure`. Si ya estás en root, el deploy funcionará igual.

## 1. Crear la llave SSH (una sola vez)

```bash
ssh-keygen -t ed25519 -f ~/.ssh/cargaya-aws -N "" -C cargaya-aws
aws ec2 import-key-pair \
  --key-name cargaya-aws \
  --public-key-material "fileb://$HOME/.ssh/cargaya-aws.pub"
```

Si la llave ya existe en AWS, `aws ec2 import-key-pair` devuelve `InvalidKeyPair.Duplicate` — ignora.

## 2. Lanzar la stack

```bash
# Reemplaza el API key con el tuyo de openchargemap.org/site/develop/api
OPEN_CHARGE_MAP_API_KEY="2a6b8a41-1eb3-4161-99a1-a2f5ebac3365"

aws cloudformation create-stack \
  --stack-name cargaya-e2 \
  --template-body file://infra/aws/cargaya-stack.yml \
  --parameters \
      ParameterKey=KeyName,ParameterValue=cargaya-aws \
      ParameterKey=RepoUrl,ParameterValue=https://github.com/MateoLoperaOrtiz/ArquitecturaDeSofware.git \
      ParameterKey=GitBranch,ParameterValue=main \
      ParameterKey=InstanceType,ParameterValue=t3.medium \
      ParameterKey=SshIngressCidr,ParameterValue=0.0.0.0/0 \
      ParameterKey=OpenChargeMapApiKey,ParameterValue=$OPEN_CHARGE_MAP_API_KEY \
  --capabilities CAPABILITY_IAM
```

**Qué crea**:
- Security Group (puertos 22 y 80 públicos)
- IAM Role + InstanceProfile (`AmazonSSMManagedInstanceCore` para acceso por Session Manager)
- EC2 `t3.medium`, 30 GB EBS gp3
- Elastic IP asociada
- UserData que instala Docker, clona el repo, genera `.env` con `SECRET_KEY`/`JWT_SECRET` aleatorios + tu API key, y ejecuta `docker compose up -d`

### Esperar a que termine

```bash
# Ver estado en vivo (poll cada 30 s)
aws cloudformation wait stack-create-complete --stack-name cargaya-e2

# O ver el estado puntual
aws cloudformation describe-stacks --stack-name cargaya-e2 \
  --query 'Stacks[0].StackStatus'
```

`CREATE_IN_PROGRESS` → `CREATE_COMPLETE` (~4-6 min para la infra, +5-8 min adicionales para Docker build).

### Recuperar URL pública y comandos

```bash
aws cloudformation describe-stacks --stack-name cargaya-e2 \
  --query 'Stacks[0].Outputs' --output table
```

Outputs esperados:
- `PublicURL` — la URL HTTP del sistema
- `SystemInfoURL` — `/api/v1/system-info` directo
- `OpenChargeMapURL` — adapter con API key real
- `SSHCommand` — comando SSH
- `SessionManagerCommand` — alternativa sin SSH
- `InstanceId`, `ElasticIp`

## 3. Verificar el deploy

### 3.1 Desde tu máquina

```bash
EIP=$(aws cloudformation describe-stacks --stack-name cargaya-e2 \
  --query 'Stacks[0].Outputs[?OutputKey==`ElasticIp`].OutputValue' --output text)

curl -i http://$EIP/health
curl -s http://$EIP/api/v1/system-info | jq
curl -s "http://$EIP/api/v1/integraciones/open-charge-map?latitud=6.244&longitud=-75.581" | jq
```

### 3.2 Por SSH

```bash
ssh -i ~/.ssh/cargaya-aws ec2-user@$EIP
cd ArquitecturaDeSofware
sudo docker compose ps           # los 11 servicios deben estar "healthy"
sudo docker compose logs nginx -n 30
sudo docker compose logs usuarios-service -n 30
```

### 3.3 Por SSM Session Manager (sin SSH)

```bash
INSTANCE_ID=$(aws cloudformation describe-stacks --stack-name cargaya-e2 \
  --query 'Stacks[0].Outputs[?OutputKey==`InstanceId`].OutputValue' --output text)
aws ssm start-session --target $INSTANCE_ID
```

> Requiere el plugin: `brew install --cask session-manager-plugin`.

### 3.4 Flujo demo punta a punta

```bash
# Registro (devuelve JWT)
curl -s -X POST http://$EIP/api/v1/auth/registro \
  -H "Content-Type: application/json" \
  -d '{"username":"prof","password":"sustentacion2026","email":"prof@uni.edu"}' | jq

# Login → guardar token
TOKEN=$(curl -s -X POST http://$EIP/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"prof","password":"sustentacion2026"}' | jq -r .access_token)

# Perfil protegido (atravesando 2 microservicios + Gateway + BFF)
curl -s http://$EIP/api/v1/usuarios/me -H "Authorization: Bearer $TOKEN" | jq

# i18n en acción (mismo endpoint, dos idiomas)
curl -s http://$EIP/api/v1/system-info -H "Accept-Language: en" | jq
curl -s http://$EIP/api/v1/system-info -H "Accept-Language: es-co" | jq
```

## 4. Plan de sustentación

Orden sugerido (~15 min):

1. Diagrama: abrir [docs/diagramas/arquitectura-e2.md](diagramas/arquitectura-e2.md) (Mermaid).
2. AWS Console: pestaña CloudFormation con `cargaya-e2` y EC2 corriendo.
3. Browser: `http://<EIP>` → SPA, cambiar idioma EN/ES en vivo.
4. API expuesta: `curl http://<EIP>/api/v1/system-info` → 5 servicios listados.
5. Auth: registrar + login + me usando los `curl` de arriba.
6. Containers: SSH → `sudo docker compose ps` (11 contenedores `healthy`).
7. Async: `sudo docker compose logs celery-worker -n 50`.
8. Adapter real: `curl http://<EIP>/api/v1/integraciones/open-charge-map` → JSON normalizado de OpenChargeMap (no es mock — usa la API key real).
9. Métrica del bono: abrir [docs/migracion-bono.md](migracion-bono.md) con la tabla + cálculo 85-91%.

## 5. Operación común

### Actualizar a la última versión del repo

```bash
ssh -i ~/.ssh/cargaya-aws ec2-user@$EIP "
  cd ArquitecturaDeSofware && \
  git pull --ff-only && \
  sudo docker compose build && \
  sudo docker compose up -d
"
```

### Reiniciar todos los servicios

```bash
ssh -i ~/.ssh/cargaya-aws ec2-user@$EIP "cd ArquitecturaDeSofware && sudo docker compose restart"
```

### Apagar la EC2 (ahorrar mientras no la usas)

```bash
INSTANCE_ID=$(aws cloudformation describe-stacks --stack-name cargaya-e2 \
  --query 'Stacks[0].Outputs[?OutputKey==`InstanceId`].OutputValue' --output text)
aws ec2 stop-instances --instance-ids $INSTANCE_ID
# Re-encender
aws ec2 start-instances --instance-ids $INSTANCE_ID
```

> La Elastic IP **se mantiene** asociada incluso con la instancia detenida.

## 6. Borrar todo al final

```bash
aws cloudformation delete-stack --stack-name cargaya-e2
aws cloudformation wait stack-delete-complete --stack-name cargaya-e2
aws ec2 delete-key-pair --key-name cargaya-aws
rm ~/.ssh/cargaya-aws ~/.ssh/cargaya-aws.pub
```

## 7. Troubleshooting

| Síntoma | Causa probable | Acción |
|---|---|---|
| `aws sts get-caller-identity` falla | credenciales mal o expiradas | `aws configure` o `aws sso login` |
| `CREATE_FAILED` con `InsufficientInstanceCapacity` | la AZ no tiene capacidad t3.medium | reintentar con otra `InstanceType` o esperar |
| Stack queda en `ROLLBACK_COMPLETE` | falla en UserData | revisar `aws cloudformation describe-stack-events --stack-name cargaya-e2` |
| `502 Bad Gateway` pasados 10 min | build de Docker en curso o falló | SSH → `sudo tail -f /var/log/cargaya-bootstrap.log` |
| `OOMKilled` en algún contenedor | t3.medium corto en RAM | `aws cloudformation update-stack` con `InstanceType=t3.large` |
| `docker compose ps` muestra `unhealthy` | dependencia tardó más | `sudo docker compose restart` |
| Cambio de idioma no funciona | `.mo` no compilado | `sudo docker compose exec web-bff python scripts/compile_locale.py && sudo docker compose restart web-bff` |
| Quiero cambiar la API key sin re-crear | UserData solo corre 1 vez | SSH → editar `.env` → `sudo docker compose up -d --force-recreate` |

## 8. Plan B: bootstrap manual sin CloudFormation

Si CloudFormation falla por una razón ajena:

```bash
# 1. Lanzar EC2 desde la consola web (Amazon Linux 2023, t3.medium, llave cargaya-aws, SG con 22+80)
# 2. Asignar Elastic IP
# 3. SSH y copiar script
scp -i ~/.ssh/cargaya-aws scripts/aws-bootstrap.sh ec2-user@<EIP>:/tmp/
ssh -i ~/.ssh/cargaya-aws ec2-user@<EIP> "ALLY_BASE_URL='' OPEN_CHARGE_MAP_API_KEY='<KEY>' bash /tmp/aws-bootstrap.sh"
```

## 9. Anexos

- Template CloudFormation: [`infra/aws/cargaya-stack.yml`](../infra/aws/cargaya-stack.yml)
- Bootstrap manual: [`scripts/aws-bootstrap.sh`](../scripts/aws-bootstrap.sh)
- Configuración Nginx: [`docker/nginx.conf`](../docker/nginx.conf)
- Variables de entorno: [`.env.example`](../.env.example)
- Diagrama de arquitectura: [`docs/diagramas/arquitectura-e2.md`](diagramas/arquitectura-e2.md)
- Evidencia del bono: [`docs/migracion-bono.md`](migracion-bono.md)
