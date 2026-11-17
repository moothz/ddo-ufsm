import logging
from .tasks import enviar_email_notificacao, obter_emails_usuario

logger = logging.getLogger(__name__)

# Mapeamento do tipo de notificação para o campo booleano de preferência no model Usuario
PREFERENCIA_MAP = {
    'medicao_retornada': 'notif_medicao_retornada',
    'medicao_aprovada': 'notif_medicao_aprovada',
    'nova_vistoria': 'notif_nova_vistoria',
    'diario_visto': 'notif_diario_visto',
    'diario_comentado': 'notif_diario_comentado',
    'alerta_diario': 'notif_alerta_diario',
    'nova_medicao': 'notif_nova_medicao',
    'novo_diario': 'notif_novo_diario',
}


def criar_notificacao(destinatario, tipo, titulo, mensagem, link='', enviar_email=True):
    """
    Cria uma notificação in-app de forma síncrona e despacha o e-mail assíncrono via Celery.
    """
    if not destinatario:
        return None

    try:
        from apps.notificacoes.models import Notificacao
        notificacao = Notificacao.objects.create(
            destinatario=destinatario,
            tipo=tipo,
            titulo=titulo,
            mensagem=mensagem,
            link=link
        )
    except Exception as e:
        logger.warning(f"Não foi possível salvar notificação in-app no momento: {e}")
        notificacao = None

    # Verifica preferência do usuário para envio de e-mail
    campo_pref = PREFERENCIA_MAP.get(tipo)
    deseja_email = True
    if campo_pref and hasattr(destinatario, campo_pref):
        deseja_email = getattr(destinatario, campo_pref)

    emails_destino = obter_emails_usuario(destinatario)
    if enviar_email and deseja_email and emails_destino:
        try:
            enviar_email_notificacao.delay(
                destinatario.id,
                titulo,
                f"notificacoes/emails/{tipo}.html",
                {
                    'titulo': titulo,
                    'mensagem': mensagem,
                    'link': link,
                }
            )
        except Exception as err:
            logger.error(f"Erro ao agendar envio de e-mail de notificação: {err}")

    return notificacao
