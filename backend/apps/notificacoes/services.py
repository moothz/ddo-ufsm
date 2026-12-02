import logging
import re
from django.db.models import Q
from .tasks import enviar_email_notificacao, obter_emails_usuario

logger = logging.getLogger(__name__)

_OBRA_LINK_RE = re.compile(r'/obras/(\d+)(?:/|$|\?)')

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


def extrair_obra_id_do_link(link):
    """Extrai o ID numérico da obra de links no formato '/.../obras/<id>/...'."""
    if not link:
        return None
    match = _OBRA_LINK_RE.search(str(link))
    if match:
        try:
            return int(match.group(1))
        except (TypeError, ValueError):
            return None
    return None


def obter_ids_obras_fiscais(usuario):
    """
    Retorna o conjunto de IDs das obras em que o usuário atua como fiscal
    (vinculado em obra.engenheiros ou obra.gestor_contrato).
    """
    if not usuario:
        return set()
    engenheiro = getattr(usuario, 'engenheiro', None)
    if not engenheiro:
        return set()
    from apps.obras.models import Obra
    return set(
        Obra.objects.filter(
            Q(engenheiros=engenheiro) | Q(gestor_contrato=engenheiro)
        ).values_list('id', flat=True).distinct()
    )


def usuario_eh_fiscal_da_obra(usuario, obra_id):
    """Verifica se o usuário é fiscal ou gestor de contrato da obra informada."""
    if not usuario or not obra_id:
        return False
    engenheiro = getattr(usuario, 'engenheiro', None)
    if not engenheiro:
        return False
    from apps.obras.models import Obra
    return Obra.objects.filter(pk=obra_id).filter(
        Q(engenheiros=engenheiro) | Q(gestor_contrato=engenheiro)
    ).exists()


def criar_notificacao(destinatario, tipo, titulo, mensagem, link='', enviar_email=True, obra=None):
    """
    Cria uma notificação in-app de forma síncrona e despacha o e-mail assíncrono via Celery.
    Respeita a preferência 'notif_somente_obras_vinculadas' para usuários PROINFRA/Engenheiro.
    """
    if not destinatario:
        return None

    obra_id = obra.id if hasattr(obra, 'id') else (int(obra) if str(obra or '').isdigit() else None)
    if obra_id is None:
        obra_id = extrair_obra_id_do_link(link)

    # Se o usuário optou por receber notificações somente das obras em que é fiscal,
    # ignora notificações (in-app e e-mail) de obras em que ele não está vinculado.
    if (
        obra_id is not None
        and getattr(destinatario, 'tipo', None) in ('proinfra', 'engenheiro')
        and getattr(destinatario, 'notif_somente_obras_vinculadas', False)
        and not usuario_eh_fiscal_da_obra(destinatario, obra_id)
    ):
        return None

    try:
        from apps.notificacoes.models import Notificacao
        notificacao = Notificacao.objects.create(
            destinatario=destinatario,
            obra_id=obra_id,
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
