import logging
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


def obter_emails_usuario(usuario):
    """
    Retorna a lista deduplicada de e-mails de destino de um usuário.
    Para perfis principais de empresa, inclui também os e-mails adicionais cadastrados.
    """
    if not usuario:
        return []
    if hasattr(usuario, 'empresa_perfil') and usuario.empresa_perfil:
        return usuario.empresa_perfil.get_emails_notificacao()
    if usuario.email:
        email = str(usuario.email).strip()
        return [email] if email else []
    return []


@shared_task
def enviar_email_notificacao(usuario_id, assunto, template_name, contexto):
    """Envia email assíncrono para o usuário (e e-mails adicionais da empresa) com template HTML formatado."""
    from apps.accounts.models import Usuario
    from apps.notificacoes.models import ConfiguracaoSistema

    try:
        config = ConfiguracaoSistema.get_solo()
        if not config.email_notificacoes_ativas:
            logger.info("Envio de e-mails globalmente desativado nas configurações do sistema.")
            return

        usuario = Usuario.objects.select_related('empresa_perfil').get(id=usuario_id)
        destinatarios = obter_emails_usuario(usuario)
        if not destinatarios:
            logger.info(f"Usuário {usuario_id} não possui e-mail cadastrado.")
            return

        identidade = config.get_identidade_dict()
        site_url = config.get_site_url()

        # Contexto padrão
        contexto_completo = {
            'usuario': usuario,
            'assunto': assunto,
            'identidade': identidade,
            'site_url': site_url,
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

        remetente = (
            config.copa_email_remetente
            or getattr(settings, 'DEFAULT_FROM_EMAIL', '')
            or getattr(settings, 'EMAIL_HOST_USER', '')
            or 'noreply@localhost'
        )

        send_mail(
            subject=f"{identidade['prefixo_email']} {assunto}",
            message=plain_message,
            from_email=remetente,
            recipient_list=destinatarios,
            html_message=html_message,
            fail_silently=False,
        )
        logger.info(f"E-mail de notificação enviado para {', '.join(destinatarios)}.")
    except Exception as exc:
        logger.error(f"Falha ao enviar e-mail para usuário {usuario_id}: {exc}")


@shared_task
def enviar_email_boas_vindas_empresa(empresa_id, senha):
    """Envia e-mail de boas-vindas com credenciais para todos os e-mails cadastrados na empresa."""
    from apps.accounts.models import Empresa
    from apps.notificacoes.models import ConfiguracaoSistema

    try:
        config = ConfiguracaoSistema.get_solo()
        if not config.email_notificacoes_ativas or not config.email_cadastro_empresa_ativo:
            logger.info("Envio de e-mail de boas-vindas desativado nas configurações do sistema.")
            return

        empresa = Empresa.objects.select_related('usuario').get(id=empresa_id)
        usuario = empresa.usuario
        destinatarios = empresa.get_emails_notificacao()
        if not destinatarios:
            return

        identidade = config.get_identidade_dict()
        site_url = config.get_site_url()
        remetente = (
            config.copa_email_remetente
            or getattr(settings, 'DEFAULT_FROM_EMAIL', '')
            or getattr(settings, 'EMAIL_HOST_USER', '')
            or 'noreply@localhost'
        )
        assunto = f"Acesso ao Sistema de {identidade['sistema_nome']} ({identidade['sigla_sistema']})"
        assinatura_linhas = [
            p for p in [
                identidade['setor_nome'] or identidade['orgao_nome'] or identidade['orgao_sigla'],
                identidade['instituicao_nome'],
            ]
            if p
        ]
        assinatura = "\n".join(assinatura_linhas) or identidade['orgao_instituicao']
        mensagem = (
            f"Prezada empresa {empresa.razao_social or usuario.nome},\n\n"
            f"Seu cadastro no Sistema de {identidade['sistema_nome']} ({identidade['orgao_instituicao']}) foi concluído com sucesso.\n\n"
            f"Dados para acesso:\n"
            f"• Identificador (CNPJ): {empresa.cnpj}\n"
            f"• Senha inicial: {senha}\n\n"
            f"Acesse o sistema pelo link: {site_url}/login\n\n"
            f"Atenciosamente,\n"
            f"{assinatura}"
        )

        send_mail(
            subject=f"{identidade['prefixo_email']} {assunto}",
            message=mensagem,
            from_email=remetente,
            recipient_list=destinatarios,
            fail_silently=False,
        )
        logger.info(f"E-mail de boas-vindas enviado para {', '.join(destinatarios)}.")
    except Exception as exc:
        logger.error(f"Falha ao enviar e-mail de boas-vindas para empresa {empresa_id}: {exc}")


@shared_task
def verificar_diarios_atrasados():
    """Tarefa diária agendada via Celery Beat para verificar obras sem diário."""
    from django.utils import timezone
    from apps.obras.models import Obra
    from apps.diarios.models import Diario
    from apps.accounts.models import Usuario
    from apps.notificacoes.models import ConfiguracaoSistema
    from apps.notificacoes.services import criar_notificacao

    config = ConfiguracaoSistema.get_solo()
    enviar_email = bool(config.email_notificacoes_ativas and config.email_alerta_diarios_ativo)

    hoje = timezone.now().date()
    obras_ativas = (
        Obra.objects.filter(status=Obra.STATUS_ATIVA)
        .select_related('empresa__usuario', 'gestor_contrato__usuario')
        .prefetch_related('engenheiros__usuario')
    )

    for obra in obras_ativas:
        ultimo_diario = Diario.objects.filter(obra=obra).order_by('-data_publicacao').first()
        dias_sem_diario = 0

        if ultimo_diario:
            dias_sem_diario = (timezone.now() - ultimo_diario.data_publicacao).days
        elif obra.data_inicio:
            dias_sem_diario = (hoje - obra.data_inicio).days

        if dias_sem_diario >= obra.limiar_alerta_dias:
            titulo = f"Alerta: Obra {obra.id_obra} com Diário Atrasado ({dias_sem_diario} dias)"
            mensagem = (
                f"A obra {obra.id_obra} ({obra.nome or obra.objeto_contratado[:40]}) "
                f"está há {dias_sem_diario} dias sem publicação de diário de obras."
            )

            notificados_ids = set()

            # Notificar empresa
            if obra.empresa and obra.empresa.usuario and obra.empresa.usuario.ativo:
                notificados_ids.add(obra.empresa.usuario.id)
                criar_notificacao(
                    destinatario=obra.empresa.usuario,
                    tipo='alerta_diario',
                    titulo=titulo,
                    mensagem=mensagem,
                    link=f"/empresa/obras/{obra.id}/diarios",
                    enviar_email=enviar_email,
                    obra=obra,
                )

            # Notificar engenheiros fiscais e gestor de contrato vinculados
            fiscais_usuarios = [
                eng.usuario for eng in obra.engenheiros.all()
                if eng.usuario and eng.usuario.ativo
            ]
            if obra.gestor_contrato and obra.gestor_contrato.usuario and obra.gestor_contrato.usuario.ativo:
                fiscais_usuarios.append(obra.gestor_contrato.usuario)

            for fiscal_user in fiscais_usuarios:
                if fiscal_user.id not in notificados_ids:
                    notificados_ids.add(fiscal_user.id)
                    prefixo = 'admin' if fiscal_user.tipo == 'proinfra' else 'engenheiro'
                    criar_notificacao(
                        destinatario=fiscal_user,
                        tipo='alerta_diario',
                        titulo=titulo,
                        mensagem=mensagem,
                        link=f"/{prefixo}/obras/{obra.id}/diarios",
                        enviar_email=enviar_email,
                        obra=obra,
                    )

            # Notificar PROINFRA superadmins (respeitando quem optou por receber somente das obras em que é fiscal)
            for admin_user in Usuario.objects.filter(tipo='proinfra', ativo=True):
                if admin_user.id in notificados_ids:
                    continue
                if admin_user.notif_somente_obras_vinculadas:
                    continue
                notificados_ids.add(admin_user.id)
                criar_notificacao(
                    destinatario=admin_user,
                    tipo='alerta_diario',
                    titulo=titulo,
                    mensagem=mensagem,
                    link=f"/admin/obras/{obra.id}/diarios",
                    enviar_email=enviar_email,
                    obra=obra,
                )
