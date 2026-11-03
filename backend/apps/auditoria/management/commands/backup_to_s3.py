import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from decouple import config
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        'Gerencia o envio de dumps de backup para bucket S3 remoto '
        '(Cloudflare R2, Backblaze B2 ou AWS S3) e aplica política de retenção.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default=None,
            help='Caminho do arquivo de dump (.tar.gz) a ser enviado. Se omitido, busca o mais recente em dumps/.',
        )
        parser.add_argument(
            '--test',
            action='store_true',
            help='Apenas testa a conectividade e permissões de escrita/leitura no bucket S3 remoto.',
        )
        parser.add_argument(
            '--retention-days',
            type=int,
            default=None,
            help='Número de dias para manter backups remotos antes de expurgo (padrão: REMOTE_BACKUP_RETENTION_DAYS ou 30).',
        )
        parser.add_argument(
            '--bucket',
            type=str,
            default=None,
            help='Sobrescreve o bucket remoto configurado no .env.',
        )
        parser.add_argument(
            '--prefix',
            type=str,
            default='ddo_backups/',
            help='Prefixo/pasta no bucket S3 onde os backups serão armazenados (padrão: ddo_backups/).',
        )

    def get_s3_client(self, endpoint, access_key, secret_key, region):
        kwargs = {
            'aws_access_key_id': access_key,
            'aws_secret_access_key': secret_key,
            'config': Config(
                signature_version='s3v4',
                connect_timeout=15,
                read_timeout=120,
                retries={'max_attempts': 3, 'mode': 'standard'},
            ),
        }
        if endpoint:
            kwargs['endpoint_url'] = endpoint
        if region:
            kwargs['region_name'] = region

        return boto3.client('s3', **kwargs)

    def handle(self, *args, **options):
        endpoint = config('REMOTE_BACKUP_S3_ENDPOINT', default='')
        access_key = config('REMOTE_BACKUP_S3_ACCESS_KEY', default='')
        secret_key = config('REMOTE_BACKUP_S3_SECRET_KEY', default='')
        bucket = options['bucket'] or config('REMOTE_BACKUP_S3_BUCKET', default='')
        region = config('REMOTE_BACKUP_S3_REGION', default='auto')
        retention_days = options['retention_days'] or config(
            'REMOTE_BACKUP_RETENTION_DAYS', default=30, cast=int
        )
        prefix = options['prefix'].rstrip('/') + '/'

        if not endpoint or not access_key or not secret_key or not bucket:
            raise CommandError(
                'Configurações de backup S3 remoto incompletas. '
                'Defina REMOTE_BACKUP_S3_ENDPOINT, REMOTE_BACKUP_S3_ACCESS_KEY, '
                'REMOTE_BACKUP_S3_SECRET_KEY e REMOTE_BACKUP_S3_BUCKET no .env.'
            )

        self.stdout.write(self.style.NOTICE('=== Backup S3 Remoto (R2 / B2 / S3) ==='))
        self.stdout.write(f'Endpoint: {endpoint}')
        self.stdout.write(f'Bucket:   {bucket}')
        self.stdout.write(f'Prefixo:  {prefix}')

        try:
            s3 = self.get_s3_client(endpoint, access_key, secret_key, region)
        except Exception as e:
            raise CommandError(f'Falha ao inicializar cliente S3: {e}')

        # 1. Modo de Teste de Conexão
        if options['test']:
            self.stdout.write(self.style.NOTICE('\nTestando conectividade e permissões no bucket remoto...'))
            test_key = f'{prefix}.ddo_test_probe_{datetime.now().strftime("%Y%m%d%H%M%S")}.tmp'
            try:
                # Testa escrita
                s3.put_object(
                    Bucket=bucket,
                    Key=test_key,
                    Body=b'DDO-UFSM S3 Backup Connectivity Test',
                )
                self.stdout.write(self.style.SUCCESS('✓ Permissão de escrita (PutObject): OK'))

                # Testa leitura
                resp = s3.get_object(Bucket=bucket, Key=test_key)
                body = resp['Body'].read()
                if b'DDO-UFSM' in body:
                    self.stdout.write(self.style.SUCCESS('✓ Permissão de leitura (GetObject): OK'))

                # Testa listagem
                s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=5)
                self.stdout.write(self.style.SUCCESS('✓ Permissão de listagem (ListObjects): OK'))

                # Testa deleção
                s3.delete_object(Bucket=bucket, Key=test_key)
                self.stdout.write(self.style.SUCCESS('✓ Permissão de exclusão (DeleteObject): OK'))

                self.stdout.write(
                    self.style.SUCCESS('\n✓ Conexão com o bucket S3 remoto validada com sucesso!')
                )
                return
            except ClientError as e:
                err_code = e.response.get('Error', {}).get('Code', 'Unknown')
                err_msg = e.response.get('Error', {}).get('Message', str(e))
                raise CommandError(f'Erro de autorização S3 [{err_code}]: {err_msg}')
            except Exception as e:
                raise CommandError(f'Falha na validação do bucket remoto: {e}')

        # 2. Localização do Arquivo de Dump
        file_path = options['file']
        if not file_path:
            # Procura o dump mais recente nas pastas candidatas
            search_dirs = [
                Path('/app/dumps'),
                settings.BASE_DIR.parent / 'dumps',
                settings.BASE_DIR / 'dumps',
                Path('dumps'),
            ]
            found_files = []
            for d in search_dirs:
                if d.exists():
                    found_files.extend(list(d.glob('ddo_dump_*.tar.gz')))

            if not found_files:
                raise CommandError(
                    'Nenhum arquivo de dump (.tar.gz) encontrado. '
                    'Especifique o arquivo via --file ou gere um com make dump.'
                )

            # Ordena pelo mtime mais recente
            found_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            file_path = str(found_files[0])

        target_file = Path(file_path)
        if not target_file.is_file():
            raise CommandError(f'Arquivo de dump não encontrado: {file_path}')

        file_size_mb = target_file.stat().st_size / (1024 * 1024)
        remote_key = f'{prefix}{target_file.name}'

        self.stdout.write(
            f'\nEnviando arquivo: {target_file.name} ({file_size_mb:.2f} MB)...'
        )

        # 3. Upload para o S3 remoto
        try:
            s3.upload_file(
                Filename=str(target_file),
                Bucket=bucket,
                Key=remote_key,
                ExtraArgs={'ContentType': 'application/gzip'},
            )
            self.stdout.write(
                self.style.SUCCESS(f'✓ Upload concluído com sucesso: s3://{bucket}/{remote_key}')
            )
        except Exception as e:
            raise CommandError(f'Falha no upload do dump para S3 remoto: {e}')

        # 4. Aplicação de Política de Retenção Remota
        if retention_days > 0:
            self.stdout.write(
                self.style.NOTICE(
                    f'\nAplicando política de retenção remota ({retention_days} dias)...'
                )
            )
            try:
                paginator = s3.get_paginator('list_objects_v2')
                pages = paginator.paginate(Bucket=bucket, Prefix=prefix)
                now = datetime.now(timezone.utc)
                deleted_count = 0

                for page in pages:
                    for obj in page.get('Contents', []):
                        key = obj['Key']
                        # Só exclui arquivos de dump correspondentes ao padrão
                        if not ('ddo_dump_' in key and key.endswith('.tar.gz')):
                            continue

                        last_modified = obj['LastModified']
                        age_days = (now - last_modified).days

                        if age_days > retention_days:
                            self.stdout.write(
                                f'  - Excluindo backup antigo ({age_days} dias): {key}'
                            )
                            s3.delete_object(Bucket=bucket, Key=key)
                            deleted_count += 1

                if deleted_count > 0:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'✓ Expurgados {deleted_count} backup(s) remotos antigos.'
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.SUCCESS('✓ Nenhum backup remoto excedeu a retenção.')
                    )
            except Exception as e:
                self.stdout.write(
                    self.style.WARNING(f'Aviso: falha ao aplicar política de retenção remota: {e}')
                )
