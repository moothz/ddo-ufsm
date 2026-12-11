"""
signals.py — Registra os modelos sensíveis no django-auditlog.

Conforme PROJECT.md seção 18.1:
    Medicao, Diario, Obra, Engenheiro, Empresa
"""
from auditlog.registry import auditlog

from apps.medicoes.models import Medicao
from apps.diarios.models import Diario
from apps.obras.models import Obra, AditivoPrazo, AditivoValor, ReajusteContratual
from apps.accounts.models import Engenheiro, Empresa


auditlog.register(
    Medicao,
    include_fields=[
        'status',
        'justificativa_retorno',
        'flag_retorno',
        'aprovada_por',
        'data_aprovacao',
    ],
)

auditlog.register(
    Diario,
    include_fields=[
        'descricao',
        'visto_por',
        'data_visto',
    ],
)

auditlog.register(
    Obra,
    include_fields=[
        'id_obra',
        'nome',
        'status',
        'numero_aditivos',
        'limiar_alerta_dias',
        'empresa',
        'valor_contrato',
        'data_inicio',
        'prazo_dias',
        'previsao_termino',
    ],
)

auditlog.register(
    AditivoPrazo,
    include_fields=[
        'ordem',
        'dias',
        'descricao',
        'data_aditivo',
    ],
)

auditlog.register(
    AditivoValor,
    include_fields=[
        'ordem',
        'sequencia',
        'valor',
        'descricao',
        'data_aditivo',
    ],
)

auditlog.register(
    ReajusteContratual,
    include_fields=[
        'ordem',
        'sequencia',
        'valor',
        'descricao',
        'data_reajuste',
    ],
)

auditlog.register(
    Engenheiro,
    include_fields=[
        'siape',
    ],
)

auditlog.register(
    Empresa,
    include_fields=[
        'cnpj',
        'razao_social',
    ],
)
