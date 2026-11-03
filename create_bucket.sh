#!/bin/bash
set -e

# Carrega variáveis do .env se existir
if [ -f .env ]; then
  set -a
  source .env 2>/dev/null || true
  set +a
fi

BUCKET_NAME="${S3_STORAGE_BUCKET:-${STORAGE_BUCKET:-${MINIO_BUCKET:-ddo-ufsm}}}"
STORAGE_ENDPOINT_URL="${S3_STORAGE_ENDPOINT:-${STORAGE_ENDPOINT:-${MINIO_ENDPOINT:-http://rustfs:9000}}}"
ACCESS_KEY="${S3_STORAGE_ACCESS_KEY:-${STORAGE_ACCESS_KEY:-${MINIO_ACCESS_KEY:-s3localadmin}}}"
SECRET_KEY="${S3_STORAGE_SECRET_KEY:-${STORAGE_SECRET_KEY:-${MINIO_SECRET_KEY:-s3localadmin}}}"

echo "Configurando bucket S3 Local: $BUCKET_NAME..."

# Usa o container backend com python e boto3 para criar o bucket
docker compose exec -T backend python -c "
import boto3
from botocore.client import Config

s3 = boto3.client(
    's3',
    endpoint_url='$STORAGE_ENDPOINT_URL',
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
