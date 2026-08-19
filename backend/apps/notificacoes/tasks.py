from celery import shared_task


@shared_task
def verificar_diarios_atrasados():
    """Tarefa diária agendada via Celery Beat para verificar obras sem diário."""
    # Implementação detalhada na Fase 8
    pass


@shared_task
def enviar_email_notificacao(usuario_id, assunto, template_name, contexto):
    """Envia email assíncrono para o usuário."""
    # Implementação detalhada na Fase 8
    pass
