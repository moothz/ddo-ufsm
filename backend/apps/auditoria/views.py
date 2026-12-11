"""
views.py — Endpoint de auditoria para PROINFRA e Engenheiros.

GET /api/v1/auditoria/
    ?obra=<obra_id>      → filtra por ID de obra (opcional)
    ?modelo=<nome>       → filtra por nome do modelo (opcional, ex: Medicao, Diario)
    ?page=<n>            → paginação (padrão 20 itens)
"""
from django.contrib.contenttypes.models import ContentType
from rest_framework import serializers, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from auditlog.models import LogEntry

from apps.accounts.permissions import IsProinfra, IsEngenheiro
from apps.obras.models import Obra


class LogEntrySerializer(serializers.Serializer):
    """Serializer legível para entradas de auditlog."""
    id = serializers.IntegerField()
    timestamp = serializers.DateTimeField()
    actor = serializers.SerializerMethodField()
    action = serializers.SerializerMethodField()
    content_type = serializers.SerializerMethodField()
    object_id = serializers.CharField()
    object_repr = serializers.CharField()
    changes = serializers.SerializerMethodField()
    remote_addr = serializers.IPAddressField(allow_blank=True, default='')

    def get_actor(self, obj):
        if obj.actor:
            return {
                'id': obj.actor.id,
                'nome': obj.actor.nome,
                'tipo': obj.actor.tipo,
            }
        return None

    def get_action(self, obj):
        ACTION_MAP = {
            LogEntry.Action.CREATE: 'criar',
            LogEntry.Action.UPDATE: 'atualizar',
            LogEntry.Action.DELETE: 'deletar',
        }
        return ACTION_MAP.get(obj.action, str(obj.action))

    def get_content_type(self, obj):
        return obj.content_type.model if obj.content_type else None

    def get_changes(self, obj):
        try:
            return obj.changes_dict
        except Exception:
            return {}


class AuditoriaListView(APIView):
    """
    Lista entradas de auditlog para PROINFRA e Engenheiros.

    Parâmetros de query:
      - obra (int): filtra por ID da obra (associa via content_type + object_id)
      - modelo (str): filtra por nome do modelo (ex: 'medicao', 'diario', 'obra')
      - page (int): número da página
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        # Apenas PROINFRA e Engenheiros podem visualizar auditoria
        if user.tipo not in ('proinfra', 'engenheiro'):
            return Response(
                {'erro': 'Acesso negado. Somente PROINFRA e Engenheiros podem visualizar a auditoria.'},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = (
            LogEntry.objects
            .select_related('content_type', 'actor')
            .order_by('-timestamp')
        )

        # Filtro por modelo
        modelo_param = request.query_params.get('modelo', '').strip().lower()
        if modelo_param:
            cts = ContentType.objects.filter(model__icontains=modelo_param)
            queryset = queryset.filter(content_type__in=cts)

        # Filtro por obra
        obra_param = request.query_params.get('obra', '').strip()
        if obra_param:
            try:
                obra_id = int(obra_param)
                obra = Obra.objects.get(pk=obra_id)

                # Engenheiro só pode ver obras vinculadas a ele
                if user.tipo == 'engenheiro':
                    if not obra.engenheiros.filter(usuario=user).exists():
                        return Response(
                            {'erro': 'Você não está vinculado a esta obra.'},
                            status=status.HTTP_403_FORBIDDEN
                        )

                # Coleta os IDs de objetos relacionados à obra
                modelos_relacionados = _coletar_ids_relacionados_obra(obra)

                # Filtra LogEntry apenas para esses objetos
                from django.db.models import Q
                filtro_q = Q()
                for ct, ids in modelos_relacionados.items():
                    if ids:
                        filtro_q |= Q(content_type=ct, object_id__in=[str(i) for i in ids])

                queryset = queryset.filter(filtro_q) if filtro_q else queryset.none()

            except (ValueError, Obra.DoesNotExist):
                return Response(
                    {'erro': f'Obra com id={obra_param} não encontrada.'},
                    status=status.HTTP_404_NOT_FOUND
                )
        elif user.tipo == 'engenheiro':
            # Engenheiro sem filtro de obra: mostra apenas registros de suas obras
            obras_vinculadas = Obra.objects.filter(engenheiros__usuario=user)
            modelos_relacionados = {}
            for obra in obras_vinculadas:
                for ct, ids in _coletar_ids_relacionados_obra(obra).items():
                    if ct not in modelos_relacionados:
                        modelos_relacionados[ct] = set()
                    modelos_relacionados[ct].update(ids)

            from django.db.models import Q
            filtro_q = Q()
            for ct, ids in modelos_relacionados.items():
                if ids:
                    filtro_q |= Q(content_type=ct, object_id__in=[str(i) for i in ids])
            queryset = queryset.filter(filtro_q) if filtro_q else queryset.none()

        # Paginação manual
        page_size = 20
        try:
            page = max(1, int(request.query_params.get('page', 1)))
        except ValueError:
            page = 1

        total = queryset.count()
        inicio = (page - 1) * page_size
        fim = inicio + page_size
        items = queryset[inicio:fim]

        serializer = LogEntrySerializer(items, many=True)
        return Response({
            'count': total,
            'page': page,
            'page_size': page_size,
            'num_pages': max(1, (total + page_size - 1) // page_size),
            'results': serializer.data,
        })


def _coletar_ids_relacionados_obra(obra):
    """
    Retorna um dict {ContentType: [ids]} com todos os objetos relacionados à obra
    para filtragem na auditoria.
    """
    from apps.medicoes.models import Medicao
    from apps.diarios.models import Diario
    from apps.obras.models import AditivoPrazo, AditivoValor, ReajusteContratual

    resultado = {}

    # Obra em si
    ct_obra = ContentType.objects.get_for_model(Obra)
    resultado[ct_obra] = [obra.pk]

    # Aditivos de prazo, valor e reajustes contratuais da obra
    ct_aditivo_prazo = ContentType.objects.get_for_model(AditivoPrazo)
    resultado[ct_aditivo_prazo] = list(obra.aditivos_prazo.values_list('pk', flat=True))

    ct_aditivo_valor = ContentType.objects.get_for_model(AditivoValor)
    resultado[ct_aditivo_valor] = list(obra.aditivos_valor.values_list('pk', flat=True))

    ct_reajuste = ContentType.objects.get_for_model(ReajusteContratual)
    resultado[ct_reajuste] = list(obra.reajustes_contratuais.values_list('pk', flat=True))

    # Medições da obra
    ct_medicao = ContentType.objects.get_for_model(Medicao)
    ids_medicoes = list(obra.medicoes.values_list('pk', flat=True))
    resultado[ct_medicao] = ids_medicoes

    # Diários da obra
    ct_diario = ContentType.objects.get_for_model(Diario)
    ids_diarios = list(obra.diarios.values_list('pk', flat=True))
    resultado[ct_diario] = ids_diarios

    return resultado
