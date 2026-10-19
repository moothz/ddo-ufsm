import datetime
from decimal import Decimal
from django.db.models import Count, Q
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from apps.accounts.permissions import IsProinfra, IsEngenheiroVinculado, IsEmpresaVinculada
from apps.accounts.models import Engenheiro
from .models import Obra
from .serializers import (
    ObraSerializer,
    ObraListSerializer,
    ObraCreateUpdateSerializer,
    VincularEngenheiroSerializer,
    EngenheiroSimplesSerializer,
)


class ObraViewSet(viewsets.ModelViewSet):
    """
    API de Obras.
    - PROINFRA: visualiza todas, cria, edita, exclui e vincula engenheiros/empresa.
    - Engenheiro: visualiza todas em listagem e detalhe, filtra por minhas com ?minhas=true.
    - Empresa: visualiza estritamente apenas as obras vinculadas a ela.
    """
    queryset = Obra.objects.select_related('empresa__usuario').prefetch_related('engenheiros__usuario').all()
    permission_classes = [permissions.IsAuthenticated]

    def get_permissions(self):
        if self.action in ['create', 'destroy', 'vincular_engenheiro', 'desvincular_engenheiro', 'dashboard_geral']:
            return [permissions.IsAuthenticated(), IsProinfra()]
        if self.action in ['update', 'partial_update']:
            return [permissions.IsAuthenticated(), IsProinfra()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if not user or not user.is_authenticated:
            return Obra.objects.none()

        qs = Obra.objects.select_related('empresa__usuario').prefetch_related('engenheiros__usuario').all()

        if user.tipo == 'proinfra':
            return qs
        elif user.tipo == 'engenheiro':
            # Se solicitado apenas as obras em que atua como fiscal
            if self.request.query_params.get('minhas') == 'true' and hasattr(user, 'engenheiro'):
                return qs.filter(engenheiros=user.engenheiro)
            return qs
        elif user.tipo == 'empresa':
            if hasattr(user, 'empresa'):
                return qs.filter(empresa=user.empresa)
            return Obra.objects.none()

        return Obra.objects.none()

    def get_serializer_class(self):
        if self.action == 'list':
            return ObraListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return ObraCreateUpdateSerializer
        return ObraSerializer

    @action(detail=True, methods=['post'], url_path='vincular-engenheiro', permission_classes=[permissions.IsAuthenticated, IsProinfra])
    def vincular_engenheiro(self, request, pk=None):
        obra = self.get_object()
        serializer = VincularEngenheiroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        engenheiro_id = serializer.validated_data['engenheiro_id']

        engenheiro = Engenheiro.objects.get(id=engenheiro_id)
        obra.engenheiros.add(engenheiro)

        return Response({
            'status': 'success',
            'mensagem': f'Engenheiro {engenheiro.usuario.nome} vinculado com sucesso à obra {obra.id_obra}.',
            'engenheiros': EngenheiroSimplesSerializer(obra.engenheiros.all(), many=True).data
        })

    @action(detail=True, methods=['post'], url_path='desvincular-engenheiro', permission_classes=[permissions.IsAuthenticated, IsProinfra])
    def desvincular_engenheiro(self, request, pk=None):
        obra = self.get_object()
        serializer = VincularEngenheiroSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        engenheiro_id = serializer.validated_data['engenheiro_id']

        engenheiro = Engenheiro.objects.get(id=engenheiro_id)
        obra.engenheiros.remove(engenheiro)

        return Response({
            'status': 'success',
            'mensagem': f'Engenheiro {engenheiro.usuario.nome} desvinculado com sucesso da obra {obra.id_obra}.',
            'engenheiros': EngenheiroSimplesSerializer(obra.engenheiros.all(), many=True).data
        })

    @action(detail=True, methods=['get'], url_path='dashboard')
    def dashboard(self, request, pk=None):
        obra = self.get_object()
        hoje = datetime.date.today()

        dias_de_obra = (hoje - obra.data_inicio).days if obra.data_inicio and hoje >= obra.data_inicio else 0
        dias_restantes = (obra.previsao_termino - hoje).days if obra.previsao_termino and obra.previsao_termino >= hoje else 0

        # Contadores
        num_diarios = obra.diarios.count() if hasattr(obra, 'diarios') else 0
        num_vistorias = obra.vistorias.count() if hasattr(obra, 'vistorias') else 0
        
        medicoes_qs = obra.medicoes.all().order_by('numero') if hasattr(obra, 'medicoes') else []
        num_medicoes = len(medicoes_qs) if hasattr(obra, 'medicoes') else 0
        
        medicoes_resumo = {
            'rascunho': sum(1 for m in medicoes_qs if m.status == 'rascunho'),
            'submetida': sum(1 for m in medicoes_qs if m.status == 'submetida'),
            'aprovada': sum(1 for m in medicoes_qs if m.status == 'aprovada'),
            'retornada': sum(1 for m in medicoes_qs if m.status == 'retornada'),
        }

        # Cálculo do valor do orçamento
        valor_total_orcamento = Decimal('0.00')
        if hasattr(obra, 'orcamento') and obra.orcamento:
            itens_folha = obra.orcamento.itens.filter(eh_item_pai=False)
            if itens_folha.exists():
                valor_total_orcamento = sum((i.valor_total_reajustado for i in itens_folha), Decimal('0.00'))
            else:
                itens_raiz = obra.orcamento.itens.filter(item_pai=None)
                if itens_raiz.exists():
                    valor_total_orcamento = sum((i.valor_total_reajustado for i in itens_raiz), Decimal('0.00'))

        if valor_total_orcamento <= Decimal('0.00'):
            valor_total_orcamento = obra.valor_contrato

        # Medições e valor executado
        valor_executado = Decimal('0.00')
        medicoes_por_numero = []
        valor_acumulado = Decimal('0.00')

        for m in medicoes_qs:
            v_total = Decimal(str(m.valor_total))
            if m.status == 'aprovada':
                valor_executado += v_total
                valor_acumulado += v_total

            medicoes_por_numero.append({
                'id': m.id,
                'numero': m.numero,
                'status': m.status,
                'data_criacao': m.data_criacao,
                'data_aprovacao': m.data_aprovacao,
                'valor': float(v_total),
                'valor_acumulado': float(valor_acumulado),
            })

        percentual_executado = float(round((valor_executado / valor_total_orcamento) * Decimal('100.0'), 2)) if valor_total_orcamento > Decimal('0.00') else 0.0

        # Última publicação
        ultimo_diario = obra.diarios.order_by('-data_publicacao').first() if hasattr(obra, 'diarios') else None
        ultima_vistoria = obra.vistorias.order_by('-data_vistoria').first() if hasattr(obra, 'vistorias') else None

        ultima_publicacao = None
        if ultimo_diario and ultima_vistoria:
            if ultimo_diario.data_publicacao >= ultima_vistoria.data_vistoria:
                ultima_publicacao = {
                    'tipo': 'diario',
                    'data': ultimo_diario.data_publicacao,
                    'descricao': ultimo_diario.descricao[:100],
                }
            else:
                ultima_publicacao = {
                    'tipo': 'vistoria',
                    'data': ultima_vistoria.data_vistoria,
                    'descricao': ultima_vistoria.descricao[:100],
                }
        elif ultimo_diario:
            ultima_publicacao = {
                'tipo': 'diario',
                'data': ultimo_diario.data_publicacao,
                'descricao': ultimo_diario.descricao[:100],
            }
        elif ultima_vistoria:
            ultima_publicacao = {
                'tipo': 'vistoria',
                'data': ultima_vistoria.data_vistoria,
                'descricao': ultima_vistoria.descricao[:100],
            }

        # Dias sem diário e alerta
        dias_sem_diario = (hoje - ultimo_diario.data_publicacao.date()).days if ultimo_diario else ((hoje - obra.data_inicio).days if obra.data_inicio and hoje >= obra.data_inicio else 0)
        alerta_diario_ativo = obra.status == 'ativa' and dias_sem_diario >= obra.limiar_alerta_dias

        # Cronograma previsto vs executado
        cronograma_previsto_vs_executado = []
        if hasattr(obra, 'cronograma') and obra.cronograma:
            itens_cronograma = obra.cronograma.itens.all().order_by('ordem', 'id')
            etapas_map = {}
            for item in itens_cronograma:
                if isinstance(item.dados_mensais, dict):
                    for etapa_key, perc_val in item.dados_mensais.items():
                        try:
                            val_num = float(perc_val)
                        except (ValueError, TypeError):
                            val_num = 0.0
                        etapas_map[etapa_key] = etapas_map.get(etapa_key, 0.0) + val_num

            previsto_acum = 0.0
            for etapa_nome, perc in etapas_map.items():
                previsto_acum += perc
                cronograma_previsto_vs_executado.append({
                    'etapa': etapa_nome,
                    'percentual_previsto': round(perc, 2),
                    'percentual_previsto_acumulado': min(round(previsto_acum, 2), 100.0),
                    'percentual_executado_acumulado': percentual_executado,
                })

        is_vinculado = False
        user = request.user
        if user.tipo == 'proinfra' or user.is_superuser:
            is_vinculado = True
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            is_vinculado = obra.engenheiros.filter(id=user.engenheiro.id).exists()
        elif user.tipo == 'empresa' and hasattr(user, 'empresa'):
            is_vinculado = obra.empresa_id == user.empresa.id

        return Response({
            'obra_id': obra.id,
            'id_obra': obra.id_obra,
            'nome': obra.nome or obra.objeto_contratado,
            'objeto_contratado': obra.objeto_contratado,
            'numero_contrato': obra.numero_contrato,
            'numero_processo': obra.numero_processo,
            'status': obra.status,
            'status_display': obra.get_status_display(),
            'valor_contrato': float(obra.valor_contrato),
            'valor_total_orcamento': float(valor_total_orcamento),
            'valor_executado': float(valor_executado),
            'percentual_executado': percentual_executado,
            'num_medicoes': num_medicoes,
            'medicoes_resumo': medicoes_resumo,
            'num_diarios': num_diarios,
            'num_vistorias': num_vistorias,
            'dias_de_obra': dias_de_obra,
            'dias_restantes': dias_restantes,
            'dias_sem_diario': dias_sem_diario,
            'limiar_alerta_dias': obra.limiar_alerta_dias,
            'alerta_diario_ativo': alerta_diario_ativo,
            'ultima_publicacao': ultima_publicacao,
            'medicoes_por_numero': medicoes_por_numero,
            'cronograma_previsto_vs_executado': cronograma_previsto_vs_executado,
            'engenheiros_detalhes': EngenheiroSimplesSerializer(obra.engenheiros.all(), many=True).data,
            'visibilidade_tabs': obra.get_visibilidade_tabs(),
            'is_vinculado': is_vinculado,
        })

    @action(detail=True, methods=['patch', 'post'], url_path='visibilidade-tabs')
    def visibilidade_tabs(self, request, pk=None):
        obra = self.get_object()
        user = request.user

        pode_editar = False
        if user.tipo == 'proinfra' or user.is_superuser:
            pode_editar = True
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            pode_editar = obra.engenheiros.filter(id=user.engenheiro.id).exists()

        if not pode_editar:
            raise PermissionDenied('Apenas administradores PROINFRA ou engenheiros fiscais vinculados podem alterar a visibilidade das abas.')

        vis_atual = obra.get_visibilidade_tabs()
        tab = request.data.get('tab')
        if tab:
            publico_val = request.data.get('publico', False)
            if isinstance(publico_val, str):
                publico_val = publico_val.lower() in ['true', '1', 't', 'yes']
            else:
                publico_val = bool(publico_val)
            vis_atual[str(tab)] = publico_val
        elif isinstance(request.data.get('visibilidade_tabs'), dict):
            for k, v in request.data['visibilidade_tabs'].items():
                vis_atual[str(k)] = bool(v)
        else:
            return Response({'detail': 'Informe a aba (tab) e o status (publico).'}, status=status.HTTP_400_BAD_REQUEST)

        obra.visibilidade_tabs = vis_atual
        obra.save(update_fields=['visibilidade_tabs', 'atualizado_em'])

        return Response({
            'status': 'success',
            'visibilidade_tabs': obra.get_visibilidade_tabs(),
        })

    @action(detail=False, methods=['get'], url_path='dashboard-geral', permission_classes=[permissions.IsAuthenticated, IsProinfra])
    def dashboard_geral(self, request):
        hoje = datetime.date.today()
        qs = Obra.objects.select_related('empresa__usuario').prefetch_related('medicoes', 'diarios').all()

        total_obras = qs.count()
        ativas = qs.filter(status='ativa').count()
        paralisadas = qs.filter(status='paralisada').count()
        concluidas = qs.filter(status='concluida').count()
        canceladas = qs.filter(status='cancelada').count()

        obras_com_medicoes_pendentes = []
        obras_com_alerta_diario = []
        obras_resumo = []

        total_medicoes_pendentes = 0

        for obra in qs:
            medicoes_aprovadas = [m for m in obra.medicoes.all() if m.status == 'aprovada']
            medicoes_submetidas = [m for m in obra.medicoes.all() if m.status == 'submetida']
            
            valor_aprovado = sum((Decimal(str(m.valor_total)) for m in medicoes_aprovadas), Decimal('0.00'))
            perc_exec = float(round((valor_aprovado / obra.valor_contrato) * Decimal('100.0'), 2)) if obra.valor_contrato > 0 else 0.0

            # Medições pendentes
            qtd_pendentes = len(medicoes_submetidas)
            if qtd_pendentes > 0:
                total_medicoes_pendentes += qtd_pendentes
                obras_com_medicoes_pendentes.append({
                    'id': obra.id,
                    'id_obra': obra.id_obra,
                    'nome': obra.nome or obra.objeto_contratado,
                    'qtd_pendentes': qtd_pendentes,
                })

            # Alerta de diário
            ultimo_diario = obra.diarios.order_by('-data_publicacao').first()
            if ultimo_diario:
                dias_sem_diario = (hoje - ultimo_diario.data_publicacao.date()).days
                ultima_atividade = ultimo_diario.data_publicacao
            else:
                dias_sem_diario = (hoje - obra.data_inicio).days if obra.data_inicio and hoje >= obra.data_inicio else 0
                ultima_atividade = obra.criado_em

            tem_alerta = obra.status == 'ativa' and dias_sem_diario >= obra.limiar_alerta_dias
            if tem_alerta:
                obras_com_alerta_diario.append({
                    'id': obra.id,
                    'id_obra': obra.id_obra,
                    'nome': obra.nome or obra.objeto_contratado,
                    'dias_sem_diario': dias_sem_diario,
                    'limiar_alerta_dias': obra.limiar_alerta_dias,
                })

            obras_resumo.append({
                'id': obra.id,
                'id_obra': obra.id_obra,
                'nome': obra.nome or obra.objeto_contratado,
                'objeto_contratado': obra.objeto_contratado,
                'empresa_nome': (obra.empresa.razao_social or obra.empresa.usuario.nome) if obra.empresa and hasattr(obra.empresa, 'usuario') else '',
                'status': obra.status,
                'status_display': obra.get_status_display(),
                'valor_contrato': float(obra.valor_contrato),
                'percentual_executado': perc_exec,
                'valor_executado': float(valor_aprovado),
                'dias_sem_diario': dias_sem_diario,
                'tem_alerta_diario': tem_alerta,
                'qtd_medicoes_pendentes': qtd_pendentes,
                'ultima_atividade': ultima_atividade,
            })

        obras_recentes = ObraListSerializer(
            qs.order_by('-criado_em')[:5],
            many=True,
            context={'request': request}
        ).data

        return Response({
            'total_obras': total_obras,
            'ativas': ativas,
            'paralisadas': paralisadas,
            'concluidas': concluidas,
            'canceladas': canceladas,
            'medicoes_pendentes': total_medicoes_pendentes,
            'obras_medicoes_pendentes': obras_com_medicoes_pendentes,
            'obras_alerta_diario': len(obras_com_alerta_diario),
            'lista_obras_alerta_diario': obras_com_alerta_diario,
            'obras_resumo': obras_resumo,
            'obras_recentes': obras_recentes,
        })


class DocumentoObraViewSet(viewsets.ModelViewSet):
    """
    API de Documentos Gerais da Obra (Contratos, Aditivos, Projetos).
    - PROINFRA e Engenheiro vinculado: criam e deletam.
    - Empresa vinculada: pode visualizar e baixar.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        from .serializers import DocumentoObraSerializer
        return DocumentoObraSerializer

    def get_queryset(self):
        from .models import DocumentoObra
        user = self.request.user
        qs = DocumentoObra.objects.select_related('obra', 'criado_por').all()

        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            qs = qs.filter(obra__empresa=user.empresa)

        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if obra_param.isdigit():
                qs = qs.filter(obra_id=int(obra_param))
            else:
                qs = qs.filter(obra__id_obra=obra_param)

        tipo = self.request.query_params.get('tipo')
        if tipo:
            qs = qs.filter(tipo=tipo)

        return qs

    def perform_create(self, serializer):
        user = self.request.user
        obra = serializer.validated_data.get('obra')

        if user.tipo == 'empresa':
            raise PermissionDenied('Apenas engenheiros fiscais e PROINFRA podem adicionar documentos gerais à obra.')
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Você não é fiscal vinculado a esta obra.')

        serializer.save(criado_por=user)

    def perform_destroy(self, instance):
        user = self.request.user
        if user.tipo == 'empresa':
            raise PermissionDenied('Permissão negada.')
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not instance.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Permissão negada.')

        instance.delete()
