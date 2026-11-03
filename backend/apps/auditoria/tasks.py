import logging
from celery import shared_task
from django.core.management import call_command
from decouple import config

logger = logging.getLogger(__name__)


@shared_task(name='apps.auditoria.tasks.executar_backup_remoto_agendado')
def executar_backup_remoto_agendado():
    """
    Tarefa agendada (12:00 e 21:00) para envio do backup para bucket S3 remoto
    (Cloudflare R2 ou Backblaze B2) e expurgo de arquivos com mais de 7 dias.
    """
    if not config('REMOTE_BACKUP_ENABLED', default=False, cast=bool):
        logger.info('Backup remoto desabilitado (REMOTE_BACKUP_ENABLED=False). Tarefa ignorada.')
        return 'desabilitado'

    retention_days = config('REMOTE_BACKUP_RETENTION_DAYS', default=7, cast=int)
    logger.info(f'Iniciando envio de backup remoto agendado (retenção: {retention_days} dias)...')

    try:
        call_command('backup_to_s3', retention_days=retention_days)
        logger.info('Backup remoto concluído com sucesso via Celery.')
        return 'sucesso'
    except Exception as e:
        logger.error(f'Falha ao executar backup remoto via Celery: {e}', exc_info=True)
        raise
