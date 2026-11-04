from django.db.models.signals import post_delete
from django.dispatch import receiver
from .models import Empresa, Engenheiro, Usuario


@receiver(post_delete, sender=Empresa)
def deletar_usuario_empresa(sender, instance, **kwargs):
    """
    Ao excluir uma Empresa, garante a remoção do Usuário associado para não deixar
    registros órfãos impedindo novos cadastros com o mesmo CNPJ.
    """
    if instance.usuario_id:
        try:
            Usuario.objects.filter(id=instance.usuario_id).delete()
        except Exception:
            pass


@receiver(post_delete, sender=Engenheiro)
def deletar_usuario_engenheiro(sender, instance, **kwargs):
    """
    Ao excluir um Fiscal/Engenheiro, garante a remoção do Usuário associado para não deixar
    registros órfãos impedindo novos cadastros com o mesmo SIAPE.
    """
    if instance.usuario_id:
        try:
            Usuario.objects.filter(id=instance.usuario_id).delete()
        except Exception:
            pass
