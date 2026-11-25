import fcntl
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from decouple import config
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


@contextmanager
def backup_lock(lock_path='/tmp/ddo_backup.lock'):
    """Garante que apenas uma rotina de backup rode por vez no container."""
    lock_file = open(lock_path, 'w')
    try:
        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise CommandError('Outro processo de backup já está em execução.')
        yield
    finally:
        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
        finally:
            lock_file.close()


class Command(BaseCommand):
    help = (
        'Gera dump completo (PostgreSQL + RustFS), aplica retenção local e, '
        'quando habilitado/configurado, envia o pacote para bucket S3 remoto '
        '(Backblaze B2, Cloudflare R2 ou AWS S3) com política de retenção.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--generate',
            action='store_true',
            help='Gera um novo dump completo (.tar.gz) antes de aplicar retenção e envio remoto.',
        )
        parser.add_argument(
            '--skip-remote-if-unconfigured',
            action='store_true',
            help=(
                'Usado na execução automática (Celery): se REMOTE_BACKUP_ENABLED=False '
                'ou o bucket/credenciais S3 não estiverem definidos no .env, mantém apenas '
                'o backup local com retenção sem gerar erro.'
            ),
        )
        parser.add_argument(
            '--file',
            type=str,
            default=None,
            help='Caminho do arquivo de dump (.tar.gz) a ser enviado. Se omitido e sem --generate, busca o mais recente em dumps/.',
        )
        parser.add_argument(
            '--dumps-dir',
            type=str,
            default=None,
            help='Diretório onde os dumps locais são gravados e expurgados (padrão: /app/dumps ou ../dumps).',
        )
        parser.add_argument(
            '--test',
            action='store_true',
            help='Apenas testa a conectividade e permissões de escrita/leitura no bucket S3 remoto.',
        )
        parser.add_argument(
            '--local-retention-days',
            type=int,
            default=None,
            help='Dias para manter dumps locais em dumps/ antes de expurgo (padrão: LOCAL_BACKUP_RETENTION_DAYS ou 7).',
        )
        parser.add_argument(
            '--retention-days',
            type=int,
            default=None,
            help='Dias para manter backups remotos no S3 antes de expurgo (padrão: REMOTE_BACKUP_RETENTION_DAYS ou 7).',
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

    def resolve_dumps_dir(self, explicit_dir=None):
        configured = explicit_dir or config('BACKUP_DUMPS_DIR', default='').strip()
        if configured:
            return Path(configured)
        app_dumps = Path('/app/dumps')
        if app_dumps.exists() or Path('/app').exists():
            return app_dumps
        return settings.BASE_DIR.parent / 'dumps'

    @staticmethod
    def is_remote_s3_configured(endpoint, access_key, secret_key, bucket):
        if not endpoint or not access_key or not secret_key or not bucket:
            return False
        if '<account_id>' in endpoint:
            return False
        if access_key.startswith('sua_chave_') or secret_key.startswith('sua_chave_'):
            return False
        return True

    def generate_dump(self, dumps_dir: Path) -> Path:
        """Gera pacote .tar.gz compatível com dump.sh e import-dump.sh."""
        dumps_dir.mkdir(parents=True, exist_ok=True)

        db_cfg = settings.DATABASES.get('default', {})
        db_name = db_cfg.get('NAME') or config('DB_NAME', default='ddo_ufsm')
        db_user = db_cfg.get('USER') or config('DB_USER', default='ddo_user')
        db_password = db_cfg.get('PASSWORD') or config('DB_PASSWORD', default='')
        db_host = db_cfg.get('HOST') or config('DB_HOST', default='db')
        db_port = str(db_cfg.get('PORT') or config('DB_PORT', default='5432'))

        local_bucket = (
            getattr(settings, 'S3_STORAGE_BUCKET', None)
            or config('S3_STORAGE_BUCKET', default='ddo-ufsm')
        )
        rustfs_root = Path(config('RUSTFS_DATA_DIR', default='/rustfs_data'))
        rustfs_bucket_dir = rustfs_root / local_bucket

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        archive_name = f'ddo_dump_{timestamp}.tar.gz'
        final_archive = dumps_dir / archive_name
        if final_archive.exists():
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            archive_name = f'ddo_dump_{timestamp}.tar.gz'
            final_archive = dumps_dir / archive_name

        tmp_archive = dumps_dir / f'.{archive_name}.tmp'

        self.stdout.write(self.style.NOTICE('=== Geração de Dump Completo DDO-UFSM ==='))
        self.stdout.write(f'Destino local: {final_archive}')

        with tempfile.TemporaryDirectory(prefix='ddo_dump_') as tmp_str:
            tmp_dir = Path(tmp_str)
            sql_path = tmp_dir / 'database.sql'
            s3_data_dir = tmp_dir / 's3_data'
            s3_data_dir.mkdir(parents=True, exist_ok=True)

            # 1. Dump PostgreSQL via pg_dump
            self.stdout.write(f'Exportando banco PostgreSQL ({db_name}@{db_host}:{db_port})...')
            env = {**os.environ, 'PGPASSWORD': str(db_password)}
            pg_cmd = [
                'pg_dump',
                '-h', str(db_host),
                '-p', db_port,
                '-U', str(db_user),
                '-d', str(db_name),
                '--clean',
                '--if-exists',
                '--no-owner',
                '--no-privileges',
                '-f', str(sql_path),
            ]
            try:
                res = subprocess.run(
                    pg_cmd,
                    env=env,
                    check=True,
                    capture_output=True,
                    text=True,
                )
            except FileNotFoundError:
                raise CommandError(
                    'Binário pg_dump não encontrado no container. '
                    'Instale postgresql-client na imagem do backend.'
                )
            except subprocess.CalledProcessError as e:
                stderr = (e.stderr or '').strip()
                raise CommandError(f'Falha ao executar pg_dump: {stderr or e}')

            if not sql_path.is_file() or sql_path.stat().st_size == 0:
                raise CommandError('pg_dump gerou um arquivo database.sql vazio ou inexistente.')

            db_size_mb = sql_path.stat().st_size / (1024 * 1024)
            self.stdout.write(
                self.style.SUCCESS(f'✓ Banco exportado com sucesso ({db_size_mb:.2f} MB).')
            )

            # 2. Exporta arquivos do RustFS (volume montado em /rustfs_data ou fallback S3 API)
            storage_service = 'rustfs'
            target_bucket_dir = s3_data_dir / local_bucket
            if rustfs_bucket_dir.is_dir():
                shutil.copytree(rustfs_bucket_dir, target_bucket_dir, dirs_exist_ok=True)
                file_count = sum(1 for p in target_bucket_dir.rglob('*') if p.is_file())
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Storage exportado do volume RustFS ({file_count} arquivo(s)).'
                    )
                )
            else:
                # Fallback via S3 API local caso o volume não esteja montado
                local_ep = getattr(settings, 'S3_STORAGE_ENDPOINT', '') or config(
                    'S3_STORAGE_ENDPOINT', default=''
                )
                local_ak = getattr(settings, 'S3_STORAGE_ACCESS_KEY', '') or config(
                    'S3_STORAGE_ACCESS_KEY', default=''
                )
                local_sk = getattr(settings, 'S3_STORAGE_SECRET_KEY', '') or config(
                    'S3_STORAGE_SECRET_KEY', default=''
                )
                if local_ep and local_ak and local_sk:
                    try:
                        local_s3 = self.get_s3_client(local_ep, local_ak, local_sk, 'us-east-1')
                        paginator = local_s3.get_paginator('list_objects_v2')
                        downloaded = 0
                        for page in paginator.paginate(Bucket=local_bucket):
                            for obj in page.get('Contents', []):
                                key = obj['Key'].lstrip('/')
                                if not key or key.endswith('/'):
                                    continue
                                dest = target_bucket_dir / key
                                dest.parent.mkdir(parents=True, exist_ok=True)
                                local_s3.download_file(local_bucket, obj['Key'], str(dest))
                                downloaded += 1
                        storage_service = 's3-api'
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'✓ Storage exportado via API S3 ({downloaded} objeto(s)).'
                            )
                        )
                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(
                                f'Aviso: não foi possível exportar objetos do storage local ({e}). '
                                'Prosseguindo com dump do banco.'
                            )
                        )
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            f'Aviso: diretório {rustfs_bucket_dir} não encontrado. '
                            'Criando dump sem arquivos de mídia.'
                        )
                    )

            # 3. Manifesto compatível com dump.sh / import-dump.sh
            manifest_path = tmp_dir / 'manifest.json'
            manifest = {
                'app': 'ddo-ufsm',
                'version': '1.0',
                'created_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'storage_service': storage_service,
                'database': {
                    'name': str(db_name),
                    'user': str(db_user),
                },
                'storage': {
                    'bucket': str(local_bucket),
                },
            }
            manifest_path.write_text(json.dumps(manifest, indent=2), encoding='utf-8')

            # 4. Compactação atômica (.tmp -> .tar.gz)
            try:
                with tarfile.open(tmp_archive, 'w:gz') as tar:
                    tar.add(sql_path, arcname='database.sql')
                    tar.add(s3_data_dir, arcname='s3_data')
                    tar.add(manifest_path, arcname='manifest.json')
                os.chmod(tmp_archive, 0o644)
                os.replace(tmp_archive, final_archive)
            except Exception as e:
                if tmp_archive.exists():
                    tmp_archive.unlink(missing_ok=True)
                raise CommandError(f'Falha ao compactar pacote de dump: {e}')

        final_mb = final_archive.stat().st_size / (1024 * 1024)
        self.stdout.write(
            self.style.SUCCESS(f'✓ Dump local gerado: {final_archive.name} ({final_mb:.2f} MB)')
        )
        return final_archive

    def apply_local_retention(self, dumps_dir: Path, retention_days: int, keep_file: Path = None):
        if retention_days <= 0 or not dumps_dir.exists():
            return 0

        self.stdout.write(
            self.style.NOTICE(f'Aplicando política de retenção local ({retention_days} dias)...')
        )
        now_ts = time.time()
        keep_resolved = keep_file.resolve() if keep_file and keep_file.exists() else None
        deleted = 0

        for candidate in sorted(dumps_dir.glob('ddo_dump_*.tar.gz')):
            if not candidate.is_file():
                continue
            if keep_resolved and candidate.resolve() == keep_resolved:
                continue
            age_days = (now_ts - candidate.stat().st_mtime) / 86400.0
            if age_days > retention_days:
                age_int = int(age_days)
                self.stdout.write(
                    f'  - Excluindo dump local antigo ({age_int} dias): {candidate.name}'
                )
                candidate.unlink(missing_ok=True)
                deleted += 1

        if deleted > 0:
            self.stdout.write(
                self.style.SUCCESS(f'✓ Expurgados {deleted} dump(s) locais antigos.')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('✓ Nenhum dump local excedeu a retenção.')
            )
        return deleted

    def handle(self, *args, **options):
        endpoint = config('REMOTE_BACKUP_S3_ENDPOINT', default='').strip()
        access_key = config('REMOTE_BACKUP_S3_ACCESS_KEY', default='').strip()
        secret_key = config('REMOTE_BACKUP_S3_SECRET_KEY', default='').strip()
        bucket = (options['bucket'] or config('REMOTE_BACKUP_S3_BUCKET', default='')).strip()
        region = config('REMOTE_BACKUP_S3_REGION', default='auto').strip() or 'auto'
        remote_enabled = config('REMOTE_BACKUP_ENABLED', default=False, cast=bool)

        local_retention_days = (
            options['local_retention_days']
            if options['local_retention_days'] is not None
            else config('LOCAL_BACKUP_RETENTION_DAYS', default=7, cast=int)
        )
        retention_days = (
            options['retention_days']
            if options['retention_days'] is not None
            else config('REMOTE_BACKUP_RETENTION_DAYS', default=7, cast=int)
        )
        prefix = options['prefix'].rstrip('/') + '/'
        s3_configured = self.is_remote_s3_configured(endpoint, access_key, secret_key, bucket)

        # 1. Modo de Teste de Conexão S3 Remoto
        if options['test']:
            if not s3_configured:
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

            self.stdout.write(
                self.style.NOTICE('\nTestando conectividade e permissões no bucket remoto...')
            )
            test_key = f'{prefix}.ddo_test_probe_{datetime.now().strftime("%Y%m%d%H%M%S")}.tmp'
            try:
                s3.put_object(
                    Bucket=bucket,
                    Key=test_key,
                    Body=b'DDO-UFSM S3 Backup Connectivity Test',
                )
                self.stdout.write(self.style.SUCCESS('✓ Permissão de escrita (PutObject): OK'))

                resp = s3.get_object(Bucket=bucket, Key=test_key)
                body = resp['Body'].read()
                if b'DDO-UFSM' in body:
                    self.stdout.write(self.style.SUCCESS('✓ Permissão de leitura (GetObject): OK'))

                s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=5)
                self.stdout.write(self.style.SUCCESS('✓ Permissão de listagem (ListObjects): OK'))

                s3.delete_object(Bucket=bucket, Key=test_key)
                self.stdout.write(self.style.SUCCESS('✓ Permissão de exclusão (DeleteObject): OK'))

                self.stdout.write(
                    self.style.SUCCESS('\n✓ Conexão com o bucket S3 remoto validada com sucesso!')
                )
                return 'teste_ok'
            except ClientError as e:
                err_code = e.response.get('Error', {}).get('Code', 'Unknown')
                err_msg = e.response.get('Error', {}).get('Message', str(e))
                raise CommandError(f'Erro de autorização S3 [{err_code}]: {err_msg}')
            except Exception as e:
                raise CommandError(f'Falha na validação do bucket remoto: {e}')

        with backup_lock():
            dumps_dir = self.resolve_dumps_dir(options['dumps_dir'])

            # 2. Geração de novo dump local + retenção local (quando --generate está ativo)
            if options['generate']:
                target_file = self.generate_dump(dumps_dir)
                self.apply_local_retention(
                    dumps_dir=dumps_dir,
                    retention_days=local_retention_days,
                    keep_file=target_file,
                )
            else:
                file_path = options['file']
                if not file_path:
                    search_dirs = [
                        dumps_dir,
                        Path('/app/dumps'),
                        settings.BASE_DIR.parent / 'dumps',
                        settings.BASE_DIR / 'dumps',
                        Path('dumps'),
                    ]
                    found_files = []
                    seen = set()
                    for d in search_dirs:
                        if d.exists():
                            for f in d.glob('ddo_dump_*.tar.gz'):
                                resolved = f.resolve()
                                if resolved not in seen:
                                    seen.add(resolved)
                                    found_files.append(f)

                    if not found_files:
                        raise CommandError(
                            'Nenhum arquivo de dump (.tar.gz) encontrado. '
                            'Use --generate ou especifique o arquivo via --file.'
                        )

                    found_files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
                    target_file = found_files[0]
                else:
                    target_file = Path(file_path)
                    if not target_file.is_file():
                        raise CommandError(f'Arquivo de dump não encontrado: {file_path}')

            # 3. Verifica se o envio S3 remoto deve ocorrer
            if options['skip_remote_if_unconfigured']:
                if not remote_enabled:
                    self.stdout.write(
                        self.style.NOTICE(
                            'Envio S3 remoto desabilitado (REMOTE_BACKUP_ENABLED=False). '
                            'Backup local mantido com retenção aplicada.'
                        )
                    )
                    return 'backup_local'
                if not s3_configured:
                    self.stdout.write(
                        self.style.WARNING(
                            'Bucket ou credenciais S3 remotos não definidos no .env '
                            '(REMOTE_BACKUP_S3_BUCKET / ENDPOINT / KEYS). '
                            'Envio remoto ignorado; backup local mantido com retenção aplicada.'
                        )
                    )
                    return 'backup_local'
            elif not s3_configured:
                raise CommandError(
                    'Configurações de backup S3 remoto incompletas. '
                    'Defina REMOTE_BACKUP_S3_ENDPOINT, REMOTE_BACKUP_S3_ACCESS_KEY, '
                    'REMOTE_BACKUP_S3_SECRET_KEY e REMOTE_BACKUP_S3_BUCKET no .env.'
                )

            # 4. Upload para o S3 remoto
            self.stdout.write(self.style.NOTICE('\n=== Backup S3 Remoto (R2 / B2 / S3) ==='))
            self.stdout.write(f'Endpoint: {endpoint}')
            self.stdout.write(f'Bucket:   {bucket}')
            self.stdout.write(f'Prefixo:  {prefix}')

            try:
                s3 = self.get_s3_client(endpoint, access_key, secret_key, region)
            except Exception as e:
                raise CommandError(f'Falha ao inicializar cliente S3: {e}')

            file_size_mb = target_file.stat().st_size / (1024 * 1024)
            remote_key = f'{prefix}{target_file.name}'

            self.stdout.write(
                f'\nEnviando arquivo: {target_file.name} ({file_size_mb:.2f} MB)...'
            )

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

            # 5. Aplicação de Política de Retenção Remota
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
                            if not ('ddo_dump_' in key and key.endswith('.tar.gz')):
                                continue
                            if key == remote_key:
                                continue

                            last_modified = obj['LastModified']
                            age_days = (now - last_modified).total_seconds() / 86400.0

                            if age_days > retention_days:
                                self.stdout.write(
                                    f'  - Excluindo backup antigo ({int(age_days)} dias): {key}'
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

            return 'sucesso'
