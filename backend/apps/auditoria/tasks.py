import logging
from celery import shared_task
from django.core.management import call_command
from decouple import config

logger = logging.getLogger(__name__)


@shared_task(name='apps.auditoria.tasks.executar_backup_remoto_agendado')
def executar_backup_remoto_agendado():
    """
    Tarefa agendada pelo Celery Beat (12:00 e 21:00 BRT):
    1. Gera sempre um novo dump completo local (PostgreSQL + RustFS) em /app/dumps/.
    2. Aplica política de retenção local (LOCAL_BACKUP_RETENTION_DAYS, padrão 7 dias).
    3. Se REMOTE_BACKUP_ENABLED=True e o bucket/credenciais S3 estiverem definidos no .env,
       envia o pacote para o bucket S3 remoto e expurga backups remotos antigos
       (REMOTE_BACKUP_RETENTION_DAYS, padrão 7 dias). Caso contrário, mantém apenas o backup local.
    """
    local_retention_days = config('LOCAL_BACKUP_RETENTION_DAYS', default=7, cast=int)
    remote_retention_days = config('REMOTE_BACKUP_RETENTION_DAYS', default=7, cast=int)

    logger.info(
        'Iniciando rotina automática de backup '
        f'(retenção local: {local_retention_days}d | retenção remota: {remote_retention_days}d)...'
    )

    try:
        result = call_command(
            'backup_to_s3',
            generate=True,
            skip_remote_if_unconfigured=True,
            local_retention_days=local_retention_days,
            retention_days=remote_retention_days,
        )
        logger.info(f'Rotina automática de backup concluída via Celery ({result}).')
        return result or 'sucesso'
    except Exception as e:
        logger.error(f'Falha ao executar rotina automática de backup via Celery: {e}', exc_info=True)
        raise
