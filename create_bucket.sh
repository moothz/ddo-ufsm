#!/bin/bash
set -e

# Carrega variáveis do .env se existir
if [ -f .env ]; then
  set -a
  source .env 2>/dev/null || true
  set +a
fi

BUCKET_NAME="${MINIO_BUCKET:-ddo-ufsm}"
MINIO_ENDPOINT_URL="${MINIO_ENDPOINT:-http://minio:9000}"
ACCESS_KEY="${MINIO_ACCESS_KEY:-minioadmin}"
SECRET_KEY="${MINIO_SECRET_KEY:-minioadmin}"

echo "Configurando bucket MinIO: $BUCKET_NAME..."

# Usa o container backend com python e boto3 para criar o bucket
docker compose exec -T backend python -c "
import boto3
from botocore.client import Config

s3 = boto3.client(
    's3',
    endpoint_url='$MINIO_ENDPOINT_URL',
    aws_access_key_id='$ACCESS_KEY',
    aws_secret_access_key='$SECRET_KEY',
    config=Config(signature_version='s3v4')
)

bucket = '$BUCKET_NAME'
try:
    s3.head_bucket(Bucket=bucket)
    print(f'Bucket \"{bucket}\" já existe.')
except Exception:
    s3.create_bucket(Bucket=bucket)
    print(f'Bucket \"{bucket}\" criado com sucesso!')
" || {
    echo "Aviso: Não foi possível conectar ao MinIO pelo backend. Certifique-se de que os containers estejam rodando."
}
