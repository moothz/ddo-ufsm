import logging
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


@shared_task
def enviar_email_notificacao(usuario_id, assunto, template_name, contexto):
    """Envia email assíncrono para o usuário com template HTML formatado."""
    from apps.accounts.models import Usuario

    try:
        usuario = Usuario.objects.get(id=usuario_id)
        if not usuario.email:
            logger.info(f"Usuário {usuario_id} não possui e-mail cadastrado.")
            return

        # Contexto padrão
        contexto_completo = {
            'usuario': usuario,
            'assunto': assunto,
            'host': getattr(settings, 'ALLOWED_HOSTS', ['localhost'])[0],
            **contexto
        }

        try:
            html_message = render_to_string(template_name, contexto_completo)
            plain_message = strip_tags(html_message)
        except Exception as e:
            logger.warning(f"Erro ao renderizar template {template_name}: {e}. Enviando texto plano.")
            html_message = None
            plain_message = contexto.get('mensagem', assunto)

        send_mail(
            subject=f"[DDO PROINFRA UFSM] {assunto}",
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[usuario.email],
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"E-mail de notificação enviado para {usuario.email}.")
    except Exception as exc:
        logger.error(f"Falha ao enviar e-mail para usuário {usuario_id}: {exc}")


@shared_task
def verificar_diarios_atrasados():
    """Tarefa diária agendada via Celery Beat para verificar obras sem diário."""
    import datetime
    from django.utils import timezone
    from apps.obras.models import Obra
    from apps.diarios.models import Diario
    from apps.notificacoes.models import Notificacao

    hoje = timezone.now().date()
    obras_ativas = Obra.objects.filter(status=Obra.STATUS_ATIVA).select_related('empresa__usuario')

    for obra in obras_ativas:
        ultimo_diario = Diario.objects.filter(obra=obra).order_by('-data_publicacao').first()
        dias_sem_diario = 0

        if ultimo_diario:
            dias_sem_diario = (timezone.now() - ultimo_diario.data_publicacao).days
        elif obra.data_inicio:
            dias_sem_diario = (hoje - obra.data_inicio).days

        if dias_sem_diario >= obra.limiar_alerta_dias:
            empresa_user = obra.empresa.usuario
            if empresa_user:
                titulo = f"Alerta de Diário Atrasado - Obra {obra.id_obra}"
                mensagem = (
                    f"A obra {obra.id_obra} ({obra.nome or obra.objeto_contratado[:40]}) "
                    f"está há {dias_sem_diario} dias sem publicação de diário de obras."
                )
                link = f"/empresa/obras/{obra.id}/diarios"

                Notificacao.objects.create(
                    destinatario=empresa_user,
                    tipo='alerta_diario',
                    titulo=titulo,
                    mensagem=mensagem,
                    link=link,
                )

                if getattr(empresa_user, 'notif_alerta_diario', True):
                    enviar_email_notificacao.delay(
                        empresa_user.id,
                        titulo,
                        'notificacoes/emails/alerta_diario.html',
                        {'mensagem': mensagem, 'obra': obra, 'dias': dias_sem_diario}
                    )
