from decimal import Decimal
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from apps.vistorias.models import Vistoria
from .models import Medicao


def obter_valor_total_obra(obra, orcamento=None):
    """
    Retorna o valor total de referência da planilha informada (ou soma das
    planilhas original e aditivas da obra, sem incidência de reajuste), usando
    valor_contrato como fallback.
    """
    total = Decimal('0.00')
    orcamentos_alvo = [orcamento] if orcamento is not None else list(obra.orcamentos.prefetch_related('itens').all())

    for orc in orcamentos_alvo:
        if not orc:
            continue
        itens = list(orc.itens.all())
        folhas = [i for i in itens if not i.eh_item_pai]
        if folhas:
            total += sum((i.valor_total_base for i in folhas), Decimal('0.00'))
        else:
            raizes = [i for i in itens if i.item_pai_id is None]
            if raizes:
                total += sum((i.valor_total_base for i in raizes), Decimal('0.00'))

    if total <= Decimal('0.00') and orcamento is None:
        total = obra.valor_contrato_atualizado or Decimal('0.00')

    return total


def validar_usuario_fiscal_obra(user, obra):
    """Permite ação apenas a PROINFRA/superuser ou engenheiro fiscal vinculado à obra."""
    if user.tipo == 'proinfra' or user.is_superuser:
        return
    if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
        if obra.engenheiros.filter(id=user.engenheiro.id).exists():
            return
        raise PermissionDenied('Você não é fiscal vinculado a esta obra.')
    raise PermissionDenied('Apenas engenheiros fiscais vinculados ou PROINFRA podem realizar esta ação.')


def vincular_vistoria_medicao(medicao, vistoria, user):
    """
    Vincula ou desvincula (quando vistoria is None) uma Vistoria Pré-Medição a uma Medição.
    Garante permissões de fiscal vinculado/PROINFRA, imutabilidade de medições aprovadas e vínculo único 1:1.
    """
    validar_usuario_fiscal_obra(user, medicao.obra)

    if medicao.status == Medicao.STATUS_APROVADA:
        raise PermissionDenied(
            'Medições aprovadas são imutáveis e não podem ter a vistoria alterada.'
        )

    if vistoria is None:
        medicao.vistoria_pre_medicao = None
        medicao.save(update_fields=['vistoria_pre_medicao', 'atualizado_em'])
        return medicao

    if vistoria.obra_id != medicao.obra_id:
        raise serializers.ValidationError({
            'erro': 'A vistoria pré-medição selecionada não pertence à mesma obra desta medição.'
        })

    if vistoria.tipo != Vistoria.TIPO_PRE_MEDICAO:
        raise serializers.ValidationError({
            'erro': 'Apenas vistorias do tipo Pré-Medição podem ser vinculadas a uma medição.'
        })

    outra_medicao = getattr(vistoria, 'medicao_vinculada', None)
    if outra_medicao is not None and outra_medicao.id != medicao.id:
        raise serializers.ValidationError({
            'erro': (
                f'Esta vistoria pré-medição já está vinculada à Medição #{outra_medicao.numero}. '
                'Cada vistoria pode ser vinculada a apenas uma medição.'
            )
        })

    with transaction.atomic():
        medicao.vistoria_pre_medicao = vistoria
        medicao.save(update_fields=['vistoria_pre_medicao', 'atualizado_em'])

    return medicao
