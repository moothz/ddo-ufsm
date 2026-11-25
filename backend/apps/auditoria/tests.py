import json
import os
import tarfile
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings

from apps.auditoria.tasks import executar_backup_remoto_agendado


class BackupAutomaticoTests(SimpleTestCase):
    def setUp(self):
        self.tmp_root = tempfile.TemporaryDirectory(prefix='ddo_test_bkp_')
        self.root_path = Path(self.tmp_root.name)
        self.dumps_dir = self.root_path / 'dumps'
        self.dumps_dir.mkdir(parents=True, exist_ok=True)

        self.rustfs_root = self.root_path / 'rustfs_data'
        self.bucket_dir = self.rustfs_root / 'ddo-ufsm' / 'vistorias' / '1'
        self.bucket_dir.mkdir(parents=True, exist_ok=True)
        (self.bucket_dir / 'xl.meta').write_bytes(b'rustfs-xl-meta-sample')

    def tearDown(self):
        self.tmp_root.cleanup()

    def _fake_pg_dump(self, cmd, **kwargs):
        out_idx = cmd.index('-f') + 1
        sql_file = Path(cmd[out_idx])
        sql_file.write_text('-- PostgreSQL dump test\nSELECT 1;\n', encoding='utf-8')
        return MagicMock(returncode=0, stdout='', stderr='')

    def _create_dummy_dump(self, name: str, age_days: float) -> Path:
        p = self.dumps_dir / name
        p.write_bytes(b'dummy-tar-gz')
        mtime = time.time() - (age_days * 86400.0)
        os.utime(p, (mtime, mtime))
        return p

    def test_celery_beat_schedule_sempre_registra_backup(self):
        self.assertIn('backup-s3-remoto-agendado', settings.CELERY_BEAT_SCHEDULE)
        entry = settings.CELERY_BEAT_SCHEDULE['backup-s3-remoto-agendado']
        self.assertEqual(
            entry['task'], 'apps.auditoria.tasks.executar_backup_remoto_agendado'
        )

    @override_settings(S3_STORAGE_BUCKET='ddo-ufsm')
    def test_backup_local_quando_remote_disabled_aplica_retencao_local(self):
        old_dump = self._create_dummy_dump('ddo_dump_20260101_120000.tar.gz', age_days=10)
        recent_dump = self._create_dummy_dump('ddo_dump_20261124_120000.tar.gz', age_days=2)

        env_overrides = {
            'RUSTFS_DATA_DIR': str(self.rustfs_root),
            'BACKUP_DUMPS_DIR': str(self.dumps_dir),
            'LOCAL_BACKUP_RETENTION_DAYS': '7',
            'REMOTE_BACKUP_ENABLED': 'False',
            'REMOTE_BACKUP_S3_BUCKET': '',
            'REMOTE_BACKUP_S3_ENDPOINT': '',
        }

        with (
            patch.dict(os.environ, env_overrides, clear=False),
            patch(
                'apps.auditoria.management.commands.backup_to_s3.subprocess.run',
                side_effect=self._fake_pg_dump,
            ),
            patch(
                'apps.auditoria.management.commands.backup_to_s3.boto3.client'
            ) as mock_boto,
        ):
            result = call_command(
                'backup_to_s3',
                generate=True,
                skip_remote_if_unconfigured=True,
            )

        self.assertEqual(result, 'backup_local')
        mock_boto.assert_not_called()

        # Dump antigo (>7d) removido, recente (2d) mantido + novo dump gerado
        self.assertFalse(old_dump.exists())
        self.assertTrue(recent_dump.exists())

        dumps = sorted(
            p for p in self.dumps_dir.glob('ddo_dump_*.tar.gz') if p != recent_dump
        )
        self.assertEqual(len(dumps), 1)

        # Verifica estrutura interna do .tar.gz compatível com import-dump.sh
        with tarfile.open(dumps[0], 'r:gz') as tar:
            names = set(tar.getnames())
            self.assertIn('database.sql', names)
            self.assertIn('manifest.json', names)
            self.assertIn('s3_data/ddo-ufsm/vistorias/1/xl.meta', names)
            manifest = json.loads(tar.extractfile('manifest.json').read().decode('utf-8'))
            self.assertEqual(manifest['app'], 'ddo-ufsm')
            self.assertEqual(manifest['storage']['bucket'], 'ddo-ufsm')

    @override_settings(S3_STORAGE_BUCKET='ddo-ufsm')
    def test_backup_local_quando_remote_enabled_mas_bucket_nao_definido(self):
        old_dump = self._create_dummy_dump('ddo_dump_20260101_120000.tar.gz', age_days=15)

        env_overrides = {
            'RUSTFS_DATA_DIR': str(self.rustfs_root),
            'BACKUP_DUMPS_DIR': str(self.dumps_dir),
            'LOCAL_BACKUP_RETENTION_DAYS': '7',
            'REMOTE_BACKUP_ENABLED': 'True',
            'REMOTE_BACKUP_S3_BUCKET': '',
            'REMOTE_BACKUP_S3_ENDPOINT': 'https://s3.us-east-005.backblazeb2.com',
            'REMOTE_BACKUP_S3_ACCESS_KEY': 'key123',
            'REMOTE_BACKUP_S3_SECRET_KEY': 'secret123',
        }

        with (
            patch.dict(os.environ, env_overrides, clear=False),
            patch(
                'apps.auditoria.management.commands.backup_to_s3.subprocess.run',
                side_effect=self._fake_pg_dump,
            ),
            patch(
                'apps.auditoria.management.commands.backup_to_s3.boto3.client'
            ) as mock_boto,
        ):
            result = executar_backup_remoto_agendado()

        self.assertEqual(result, 'backup_local')
        mock_boto.assert_not_called()
        self.assertFalse(old_dump.exists())
        self.assertEqual(len(list(self.dumps_dir.glob('ddo_dump_*.tar.gz'))), 1)

    @override_settings(S3_STORAGE_BUCKET='ddo-ufsm')
    def test_backup_completo_com_upload_s3_e_retencao_remota(self):
        env_overrides = {
            'RUSTFS_DATA_DIR': str(self.rustfs_root),
            'BACKUP_DUMPS_DIR': str(self.dumps_dir),
            'LOCAL_BACKUP_RETENTION_DAYS': '7',
            'REMOTE_BACKUP_ENABLED': 'True',
            'REMOTE_BACKUP_S3_BUCKET': 'seu-bucket-backup',
            'REMOTE_BACKUP_S3_ENDPOINT': 'https://s3.us-east-005.backblazeb2.com',
            'REMOTE_BACKUP_S3_REGION': 'us-east-005',
            'REMOTE_BACKUP_S3_ACCESS_KEY': 'real_key_id',
            'REMOTE_BACKUP_S3_SECRET_KEY': 'real_secret_key',
            'REMOTE_BACKUP_RETENTION_DAYS': '7',
        }

        now = datetime.now(timezone.utc)
        mock_s3 = MagicMock()
        mock_paginator = MagicMock()
        mock_paginator.paginate.return_value = [
            {
                'Contents': [
                    {
                        'Key': 'ddo_backups/ddo_dump_20261101_120000.tar.gz',
                        'LastModified': now - timedelta(days=12),
                    },
                    {
                        'Key': 'ddo_backups/ddo_dump_20261124_120000.tar.gz',
                        'LastModified': now - timedelta(days=1),
                    },
                ]
            }
        ]
        mock_s3.get_paginator.return_value = mock_paginator

        with (
            patch.dict(os.environ, env_overrides, clear=False),
            patch(
                'apps.auditoria.management.commands.backup_to_s3.subprocess.run',
                side_effect=self._fake_pg_dump,
            ),
            patch(
                'apps.auditoria.management.commands.backup_to_s3.boto3.client',
                return_value=mock_s3,
            ),
        ):
            result = executar_backup_remoto_agendado()

        self.assertEqual(result, 'sucesso')
        mock_s3.upload_file.assert_called_once()
        upload_kwargs = mock_s3.upload_file.call_args.kwargs
        self.assertEqual(upload_kwargs['Bucket'], 'seu-bucket-backup')
        self.assertTrue(upload_kwargs['Key'].startswith('ddo_backups/ddo_dump_'))

        # Apenas o objeto remoto com 12 dias (>7d) deve ser expurgado
        mock_s3.delete_object.assert_called_once_with(
            Bucket='seu-bucket-backup',
            Key='ddo_backups/ddo_dump_20261101_120000.tar.gz',
        )

    def test_modo_test_exige_configuracao_s3_completa(self):
        env_overrides = {
            'REMOTE_BACKUP_S3_BUCKET': '',
            'REMOTE_BACKUP_S3_ENDPOINT': '',
        }
        with patch.dict(os.environ, env_overrides, clear=False):
            with self.assertRaises(CommandError):
                call_command('backup_to_s3', test=True)
