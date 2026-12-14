import datetime
import io
import mimetypes
import os
import posixpath
import zipfile
from decimal import Decimal
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.permissions import IsProinfra, IsEngenheiroVinculado, IsEmpresaVinculada
from apps.accounts.models import Engenheiro
from .models import Obra, AditivoPrazo, AditivoValor, ReajusteContratual, PastaDocumento, DocumentoObra, MensagemObra
from .serializers import (
    ObraSerializer,
    ObraListSerializer,
    ObraCreateUpdateSerializer,
    VincularEngenheiroSerializer,
    EngenheiroSimplesSerializer,
    EmpresaDashboardSerializer,
    PastaDocumentoSerializer,
    DocumentoObraSerializer,
    MensagemObraSerializer,
)


class ObraViewSet(viewsets.ModelViewSet):
    """
    API de Obras.
    - PROINFRA: visualiza todas, cria, edita, exclui e vincula engenheiros/empresa.
    - Engenheiro: visualiza todas em listagem e detalhe, filtra por minhas com ?minhas=true.
    - Empresa: visualiza estritamente apenas as obras vinculadas a ela.
    """
    queryset = Obra.objects.select_related('empresa__usuario', 'gestor_contrato__usuario').prefetch_related('engenheiros__usuario', 'empresa__membros', 'aditivos_prazo', 'aditivos_valor', 'reajustes_contratuais').all()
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

        qs = Obra.objects.select_related('empresa__usuario', 'gestor_contrato__usuario').prefetch_related('engenheiros__usuario', 'empresa__membros', 'aditivos_prazo', 'aditivos_valor', 'reajustes_contratuais').all()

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

    @transaction.atomic
    def perform_destroy(self, instance):
        """
        Remove em cascata segura todos os registros vinculados à obra antes de excluí-la,
        evitando ProtectedError em relações como ItemMedicao->ItemOrcamento e Medicao->Vistoria.
        """
        from apps.medicoes.models import ItemMedicao, DocumentoMedicao, Medicao
        from apps.vistorias.models import FotoVistoria, ParecerVistoria, Vistoria
        from apps.diarios.models import ComentarioDiario, AnexoDiario, Diario
        from apps.orcamentos.models import ItemOrcamento, Orcamento
        from apps.cronogramas.models import ItemCronograma, Cronograma

        ItemMedicao.objects.filter(medicao__obra=instance).delete()
        DocumentoMedicao.objects.filter(medicao__obra=instance).delete()
        Medicao.objects.filter(obra=instance).update(vistoria_pre_medicao=None)
        Medicao.objects.filter(obra=instance).delete()

        FotoVistoria.objects.filter(vistoria__obra=instance).delete()
        ParecerVistoria.objects.filter(vistoria__obra=instance).delete()
        Vistoria.objects.filter(obra=instance).delete()

        ComentarioDiario.objects.filter(diario__obra=instance).delete()
        AnexoDiario.objects.filter(diario__obra=instance).delete()
        Diario.objects.filter(obra=instance).delete()

        ItemOrcamento.objects.filter(orcamento__obra=instance).update(item_pai=None)
        ItemOrcamento.objects.filter(orcamento__obra=instance).delete()
        Orcamento.objects.filter(obra=instance).delete()

        ItemCronograma.objects.filter(cronograma__obra=instance).delete()
        Cronograma.objects.filter(obra=instance).delete()

        DocumentoObra.objects.filter(obra=instance).delete()
        PastaDocumento.objects.filter(obra=instance).update(pasta_pai=None)
        PastaDocumento.objects.filter(obra=instance).delete()
        MensagemObra.objects.filter(obra=instance).delete()
        AditivoPrazo.objects.filter(obra=instance).delete()
        AditivoValor.objects.filter(obra=instance).delete()
        ReajusteContratual.objects.filter(obra=instance).delete()

        instance.colaboradores_alocados.clear()
        instance.engenheiros.clear()
        instance.delete()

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

        # Cálculo do valor do orçamento (planilha original + aditivos contratados)
        valor_total_orcamento = Decimal('0.00')
        orcamentos_obra = list(obra.orcamentos.prefetch_related('itens').all()) if hasattr(obra, 'orcamentos') else []
        for orc in orcamentos_obra:
            itens_folha = [i for i in orc.itens.all() if not i.eh_item_pai]
            if itens_folha:
                valor_total_orcamento += sum((i.valor_total_base for i in itens_folha), Decimal('0.00'))
            else:
                itens_raiz = [i for i in orc.itens.all() if i.item_pai_id is None]
                if itens_raiz:
                    valor_total_orcamento += sum((i.valor_total_base for i in itens_raiz), Decimal('0.00'))

        if valor_total_orcamento <= Decimal('0.00'):
            valor_total_orcamento = obra.valor_contrato_atualizado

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
                'tipo_medicao': getattr(m, 'tipo_medicao', 'contrato'),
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
            cronograma = obra.cronograma
            totais = cronograma.totais_etapas or {}
            etapas_ordem = list(totais.get('etapas') or [])
            porcentagens_totais = totais.get('porcentagem') or {}
            porc_acum_totais = totais.get('porcentagem_acumulada') or {}
            custo_totais = totais.get('custo') or {}

            itens_cronograma = list(cronograma.itens.all().order_by('ordem', 'id'))
            valor_total_crono = sum((Decimal(str(it.valor_total or 0)) for it in itens_cronograma), Decimal('0.00'))

            if not etapas_ordem:
                vistos = set()
                for item in itens_cronograma:
                    if isinstance(item.dados_mensais, dict):
                        for etapa_key in item.dados_mensais.keys():
                            if etapa_key not in vistos:
                                vistos.add(etapa_key)
                                etapas_ordem.append(etapa_key)

            etapas_valor_map = {}
            etapas_perc_fallback = {}
            for item in itens_cronograma:
                if isinstance(item.dados_mensais, dict):
                    for etapa_key, cel in item.dados_mensais.items():
                        if isinstance(cel, dict):
                            try:
                                val_etapa = float(cel.get('valor') or 0.0)
                            except (ValueError, TypeError):
                                val_etapa = 0.0
                            try:
                                perc_etapa = float(cel.get('percentual') or 0.0)
                            except (ValueError, TypeError):
                                perc_etapa = 0.0
                        else:
                            val_etapa = 0.0
                            try:
                                perc_etapa = float(cel)
                            except (ValueError, TypeError):
                                perc_etapa = 0.0
                        etapas_valor_map[etapa_key] = etapas_valor_map.get(etapa_key, 0.0) + val_etapa
                        etapas_perc_fallback[etapa_key] = etapas_perc_fallback.get(etapa_key, 0.0) + perc_etapa

            previsto_acum = 0.0
            for etapa_nome in etapas_ordem:
                if etapa_nome in porcentagens_totais and porcentagens_totais.get(etapa_nome) is not None:
                    perc = float(porcentagens_totais.get(etapa_nome) or 0.0)
                elif valor_total_crono > 0 and etapa_nome in custo_totais:
                    perc = (float(custo_totais.get(etapa_nome) or 0.0) / float(valor_total_crono)) * 100.0
                elif valor_total_crono > 0 and etapas_valor_map.get(etapa_nome, 0.0) > 0:
                    perc = (etapas_valor_map.get(etapa_nome, 0.0) / float(valor_total_crono)) * 100.0
                else:
                    perc = etapas_perc_fallback.get(etapa_nome, 0.0)

                if etapa_nome in porc_acum_totais and porc_acum_totais.get(etapa_nome) not in (None, ''):
                    previsto_acum = float(porc_acum_totais[etapa_nome] or 0.0)
                else:
                    previsto_acum += perc

                cronograma_previsto_vs_executado.append({
                    'etapa': etapa_nome,
                    'percentual_previsto': round(perc, 2),
                    'percentual_previsto_acumulado': min(round(previsto_acum, 2), 100.0),
                    'percentual_executado_acumulado': percentual_executado,
                })

        # Estatísticas de diários (dias trabalhados vs não trabalhados e condições climáticas)
        clima_labels_padrao = [
            ('seco', 'Seco'),
            ('ensolarado', 'Ensolarado'),
            ('nublado', 'Nublado'),
            ('chuvoso', 'Chuvoso'),
            ('ventoso', 'Ventoso'),
        ]
        diarios_stats_rows = list(obra.diarios.values('dia_trabalhado', 'clima')) if hasattr(obra, 'diarios') else []
        total_diarios_stats = len(diarios_stats_rows)
        dias_trabalhados = sum(1 for row in diarios_stats_rows if row.get('dia_trabalhado', True))
        dias_nao_trabalhados = total_diarios_stats - dias_trabalhados

        clima_counts = {codigo: {'quantidade': 0, 'dias_nao_trabalhados': 0} for codigo, _ in clima_labels_padrao}
        clima_labels_map = dict(clima_labels_padrao)

        for row in diarios_stats_rows:
            conds = row.get('clima') or []
            if isinstance(conds, str):
                conds = [conds]
            vistos_dia = set()
            nao_trabalhado = not bool(row.get('dia_trabalhado', True))
            for cond in conds:
                cod = str(cond or '').strip().lower()
                if not cod or cod in vistos_dia:
                    continue
                vistos_dia.add(cod)
                if cod not in clima_counts:
                    clima_counts[cod] = {'quantidade': 0, 'dias_nao_trabalhados': 0}
                    clima_labels_map[cod] = cod.capitalize()
                clima_counts[cod]['quantidade'] += 1
                if nao_trabalhado:
                    clima_counts[cod]['dias_nao_trabalhados'] += 1

        clima_stats = []
        for cod, dados_clima in clima_counts.items():
            qtd = dados_clima['quantidade']
            perc_clima = round((qtd / total_diarios_stats) * 100.0, 1) if total_diarios_stats > 0 else 0.0
            clima_stats.append({
                'codigo': cod,
                'label': clima_labels_map.get(cod, cod.capitalize()),
                'quantidade': qtd,
                'percentual': perc_clima,
                'dias_nao_trabalhados': dados_clima['dias_nao_trabalhados'],
            })

        estatisticas_diarios = {
            'total_diarios': total_diarios_stats,
            'dias_trabalhados': dias_trabalhados,
            'dias_nao_trabalhados': dias_nao_trabalhados,
            'percentual_trabalhados': round((dias_trabalhados / total_diarios_stats) * 100.0, 1) if total_diarios_stats > 0 else 0.0,
            'percentual_nao_trabalhados': round((dias_nao_trabalhados / total_diarios_stats) * 100.0, 1) if total_diarios_stats > 0 else 0.0,
            'clima': clima_stats,
        }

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
            'total_valor_aditivos': float(obra.total_valor_aditivos),
            'total_reajustes_contratuais': float(obra.total_reajustes_contratuais),
            'percentual_aditivos_valor': obra.percentual_aditivos_valor,
            'percentual_reajustes_contratuais': obra.percentual_reajustes_contratuais,
            'valor_contrato_atualizado': float(obra.valor_contrato_atualizado),
            'valor_total_orcamento': float(valor_total_orcamento),
            'data_inicio': obra.data_inicio,
            'prazo_dias': obra.prazo_dias,
            'total_dias_aditivos': obra.total_dias_aditivos,
            'prazo_total_dias': obra.prazo_total_dias,
            'previsao_termino_original': obra.previsao_termino_original,
            'previsao_termino': obra.previsao_termino,
            'aditivos_prazo': obra.get_aditivos_prazo_detalhados(),
            'aditivos_valor': obra.get_aditivos_valor_detalhados(),
            'reajustes_contratuais': obra.get_reajustes_contratuais_detalhados(),
            'historico_financeiro': obra.get_historico_financeiro_detalhado(),
            'valor_executado': float(valor_executado),
            'percentual_executado': percentual_executado,
            'num_medicoes': num_medicoes,
            'medicoes_resumo': medicoes_resumo,
            'num_diarios': num_diarios,
            'estatisticas_diarios': estatisticas_diarios,
            'num_vistorias': num_vistorias,
            'dias_de_obra': dias_de_obra,
            'dias_restantes': dias_restantes,
            'dias_sem_diario': dias_sem_diario,
            'limiar_alerta_dias': obra.limiar_alerta_dias,
            'alerta_diario_ativo': alerta_diario_ativo,
            'ultima_publicacao': ultima_publicacao,
            'medicoes_por_numero': medicoes_por_numero,
            'cronograma_previsto_vs_executado': cronograma_previsto_vs_executado,
            'empresa_detalhes': EmpresaDashboardSerializer(obra.empresa, context={'request': request}).data if obra.empresa else None,
            'preposto_nome': obra.preposto_nome or '',
            'preposto_telefone': obra.preposto_telefone or '',
            'gestor_contrato_detalhes': EngenheiroSimplesSerializer(obra.gestor_contrato).data if obra.gestor_contrato else None,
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

    @action(detail=True, methods=['post', 'patch'], url_path='foto-principal')
    def foto_principal(self, request, pk=None):
        """Define (ou limpa) a foto principal exibida no card da obra no portal público."""
        obra = self.get_object()
        user = request.user

        pode_editar = False
        if user.tipo == 'proinfra' or user.is_superuser:
            pode_editar = True
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            pode_editar = obra.engenheiros.filter(id=user.engenheiro.id).exists()

        if not pode_editar:
            raise PermissionDenied('Apenas administradores PROINFRA ou engenheiros fiscais vinculados podem definir a foto principal.')

        origem_tipo = (request.data.get('origem_tipo') or '').strip()
        anexo_id = request.data.get('anexo_id')

        if not origem_tipo or anexo_id in (None, ''):
            obra.foto_principal_tipo = ''
            obra.foto_principal_id = None
            obra.save(update_fields=['foto_principal_tipo', 'foto_principal_id', 'atualizado_em'])
            return Response({
                'mensagem': 'Foto principal removida. O portal usará a foto pública mais recente.',
                'foto_principal_tipo': '',
                'foto_principal_id': None,
                'tornou_publica': False,
            })

        try:
            anexo_id_int = int(anexo_id)
        except (TypeError, ValueError):
            return Response({'detail': 'ID de foto inválido.'}, status=status.HTTP_400_BAD_REQUEST)

        # Toggle: se já for a foto principal atual, desmarca
        if obra.foto_principal_tipo == origem_tipo and obra.foto_principal_id == anexo_id_int:
            obra.foto_principal_tipo = ''
            obra.foto_principal_id = None
            obra.save(update_fields=['foto_principal_tipo', 'foto_principal_id', 'atualizado_em'])
            return Response({
                'mensagem': 'Foto principal removida. O portal usará a foto pública mais recente.',
                'foto_principal_tipo': '',
                'foto_principal_id': None,
                'tornou_publica': False,
            })

        tornou_publica = False
        if origem_tipo == 'diario':
            from apps.diarios.models import AnexoDiario
            foto = AnexoDiario.objects.filter(
                id=anexo_id_int,
                diario__obra=obra,
                tipo=AnexoDiario.TIPO_FOTO
            ).first()
            if not foto:
                return Response({'detail': 'Foto de diário não encontrada para esta obra.'}, status=status.HTTP_404_NOT_FOUND)
            if not foto.publico:
                foto.publico = True
                foto.save(update_fields=['publico'])
                tornou_publica = True
        elif origem_tipo == 'vistoria':
            from apps.vistorias.models import FotoVistoria
            foto = FotoVistoria.objects.filter(
                id=anexo_id_int,
                vistoria__obra=obra
            ).first()
            if not foto:
                return Response({'detail': 'Foto de vistoria não encontrada para esta obra.'}, status=status.HTTP_404_NOT_FOUND)
            if not foto.publico:
                foto.publico = True
                foto.save(update_fields=['publico'])
                tornou_publica = True
        else:
            return Response({'detail': 'origem_tipo deve ser "diario" ou "vistoria".'}, status=status.HTTP_400_BAD_REQUEST)

        obra.foto_principal_tipo = origem_tipo
        obra.foto_principal_id = anexo_id_int
        obra.save(update_fields=['foto_principal_tipo', 'foto_principal_id', 'atualizado_em'])

        return Response({
            'mensagem': (
                'Foto definida como principal e marcada como pública no portal.'
                if tornou_publica
                else 'Foto definida como principal no portal público.'
            ),
            'foto_principal_tipo': obra.foto_principal_tipo,
            'foto_principal_id': obra.foto_principal_id,
            'tornou_publica': tornou_publica,
        })

    @action(detail=False, methods=['get'], url_path='dashboard-geral', permission_classes=[permissions.IsAuthenticated, IsProinfra])
    def dashboard_geral(self, request):
        hoje = datetime.date.today()
        qs = Obra.objects.select_related('empresa__usuario').prefetch_related('medicoes', 'diarios', 'aditivos_prazo', 'aditivos_valor', 'reajustes_contratuais').all()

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
            valor_ref = obra.valor_contrato_atualizado
            perc_exec = float(round((valor_aprovado / valor_ref) * Decimal('100.0'), 2)) if valor_ref > 0 else 0.0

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
                'total_valor_aditivos': float(obra.total_valor_aditivos),
                'total_reajustes_contratuais': float(obra.total_reajustes_contratuais),
                'valor_contrato_atualizado': float(obra.valor_contrato_atualizado),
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


def _verificar_permissao_escrita_documentos(user, obra):
    if user.tipo == 'proinfra' or user.is_superuser:
        return True
    if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
        if obra.engenheiros.filter(id=user.engenheiro.id).exists():
            return True
        raise PermissionDenied('Você não é fiscal vinculado a esta obra.')
    raise PermissionDenied('Apenas engenheiros fiscais vinculados e PROINFRA podem gerenciar pastas e documentos da obra.')


def _propagar_visibilidade_pasta(pasta, publico):
    """Propaga recursivamente o flag publico para subpastas e documentos internos."""
    DocumentoObra.objects.filter(pasta=pasta).update(publico=publico)
    for sub in PastaDocumento.objects.filter(pasta_pai=pasta):
        sub.publico = publico
        sub.save(update_fields=['publico', 'atualizado_em'])
        _propagar_visibilidade_pasta(sub, publico)


class PastaDocumentoViewSet(viewsets.ModelViewSet):
    """
    API de Pastas de Documentos da Obra (inclui Pastas do Google Drive).
    - PROINFRA e Engenheiro vinculado: criam, editam/movem e deletam.
    - Empresa vinculada: visualiza.
    """
    serializer_class = PastaDocumentoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = PastaDocumento.objects.select_related('obra', 'pasta_pai', 'criado_por').prefetch_related('subpastas', 'documentos').all()

        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            qs = qs.filter(obra__empresa=user.empresa)

        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if str(obra_param).isdigit():
                qs = qs.filter(obra_id=int(obra_param))
            else:
                qs = qs.filter(obra__id_obra=obra_param)

        raiz = self.request.query_params.get('raiz')
        pasta_pai = self.request.query_params.get('pasta_pai')
        if raiz and str(raiz).lower() in ['true', '1']:
            qs = qs.filter(pasta_pai__isnull=True)
        elif pasta_pai:
            if str(pasta_pai).isdigit():
                qs = qs.filter(pasta_pai_id=int(pasta_pai))

        return qs.order_by('-eh_drive', 'nome', 'id')

    def perform_create(self, serializer):
        user = self.request.user
        obra = serializer.validated_data.get('obra')
        _verificar_permissao_escrita_documentos(user, obra)
        serializer.save(criado_por=user)

    def perform_update(self, serializer):
        user = self.request.user
        obra = serializer.instance.obra
        _verificar_permissao_escrita_documentos(user, obra)
        instance = serializer.save()

        propagar = self.request.data.get('propagar_publico', True)
        if isinstance(propagar, str):
            propagar = propagar.lower() in ['true', '1', 't', 'yes']
        if 'publico' in self.request.data and propagar:
            _propagar_visibilidade_pasta(instance, instance.publico)

    def perform_destroy(self, instance):
        user = self.request.user
        _verificar_permissao_escrita_documentos(user, instance.obra)
        instance.delete()


class DocumentoObraViewSet(viewsets.ModelViewSet):
    """
    API de Documentos Gerais da Obra (Contratos, Aditivos, Projetos, Portarias, etc.).
    - PROINFRA e Engenheiro vinculado: criam, editam, movem, importam ZIP e deletam.
    - Empresa vinculada: pode visualizar e baixar.
    """
    serializer_class = DocumentoObraSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = DocumentoObra.objects.select_related('obra', 'pasta', 'criado_por').all()

        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            qs = qs.filter(obra__empresa=user.empresa)

        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if str(obra_param).isdigit():
                qs = qs.filter(obra_id=int(obra_param))
            else:
                qs = qs.filter(obra__id_obra=obra_param)

        raiz = self.request.query_params.get('raiz')
        pasta_param = self.request.query_params.get('pasta')
        if raiz and str(raiz).lower() in ['true', '1']:
            qs = qs.filter(pasta__isnull=True)
        elif pasta_param:
            if str(pasta_param).isdigit():
                qs = qs.filter(pasta_id=int(pasta_param))

        tipo = self.request.query_params.get('tipo')
        if tipo:
            qs = qs.filter(tipo=tipo)

        return qs.order_by('-criado_em')

    def create(self, request, *args, **kwargs):
        obra_id = request.data.get('obra')
        if not obra_id:
            return Response({'obra': ['Este campo é obrigatório.']}, status=status.HTTP_400_BAD_REQUEST)

        obra = get_object_or_404(Obra, pk=obra_id)
        _verificar_permissao_escrita_documentos(request.user, obra)

        arquivo = request.FILES.get('arquivo')
        modo_conflito = str(request.data.get('modo_conflito', '')).lower().strip()
        substituir_id = request.data.get('substituir_id')

        pasta_id = request.data.get('pasta') or None
        if pasta_id in ['', 'null', 'None']:
            pasta_id = None
        elif pasta_id is not None and str(pasta_id).isdigit():
            pasta_id = int(pasta_id)

        nome_arq = request.data.get('nome_arquivo') or (os.path.basename(arquivo.name) if arquivo else '')

        # Verifica se é uma atualização explícita de arquivo existente com mesmo nome
        doc_existente = None
        if substituir_id and str(substituir_id).isdigit():
            doc_existente = DocumentoObra.objects.filter(id=int(substituir_id), obra=obra).first()
        elif modo_conflito == 'atualizar' and nome_arq:
            doc_existente = DocumentoObra.objects.filter(
                obra=obra,
                pasta_id=pasta_id,
                nome_arquivo__iexact=nome_arq
            ).first()

        if doc_existente and arquivo and (modo_conflito == 'atualizar' or substituir_id):
            doc_existente.arquivo = arquivo
            doc_existente.nome_arquivo = nome_arq
            doc_existente.tamanho_bytes = getattr(arquivo, 'size', 0) or 0
            doc_existente.versao = (doc_existente.versao or 1) + 1
            doc_existente.criado_por = request.user
            if request.data.get('titulo'):
                doc_existente.titulo = request.data.get('titulo')
            if request.data.get('tipo'):
                doc_existente.tipo = request.data.get('tipo')
            if 'publico' in request.data:
                pub_val = request.data.get('publico')
                if isinstance(pub_val, str):
                    doc_existente.publico = pub_val.lower() in ['true', '1', 't', 'yes']
                else:
                    doc_existente.publico = bool(pub_val)
            doc_existente.save()
            serializer = self.get_serializer(doc_existente)
            return Response(serializer.data, status=status.HTTP_200_OK)

        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        user = self.request.user
        obra = serializer.validated_data.get('obra')
        _verificar_permissao_escrita_documentos(user, obra)
        serializer.save(criado_por=user)

    def perform_update(self, serializer):
        user = self.request.user
        _verificar_permissao_escrita_documentos(user, serializer.instance.obra)
        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        _verificar_permissao_escrita_documentos(user, instance.obra)
        instance.delete()

    @action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None):
        doc = self.get_object()
        if not doc.arquivo:
            return Response({'detail': 'Arquivo não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        nome_download = doc.nome_arquivo or os.path.basename(doc.arquivo.name) or f"documento_{doc.id}"
        content_type, _ = mimetypes.guess_type(nome_download)
        if not content_type:
            content_type = 'application/octet-stream'

        try:
            doc.arquivo.open('rb')
            conteudo = doc.arquivo.read()
            doc.arquivo.close()
        except Exception:
            return Response({'detail': 'Não foi possível ler o arquivo no armazenamento.'}, status=status.HTTP_404_NOT_FOUND)

        response = HttpResponse(conteudo, content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{nome_download}"'
        return response

    @action(detail=False, methods=['post'], url_path='importar-zip')
    def importar_zip(self, request):
        obra_id = request.data.get('obra')
        if not obra_id:
            return Response({'detail': 'Informe o ID da obra.'}, status=status.HTTP_400_BAD_REQUEST)

        obra = get_object_or_404(Obra, pk=obra_id)
        _verificar_permissao_escrita_documentos(request.user, obra)

        arquivo_zip = request.FILES.get('arquivo')
        if not arquivo_zip:
            return Response({'detail': 'Envie um arquivo .zip no campo "arquivo".'}, status=status.HTTP_400_BAD_REQUEST)

        pasta_raiz_id = request.data.get('pasta') or request.data.get('pasta_pai') or None
        pasta_raiz = None
        if pasta_raiz_id and str(pasta_raiz_id).isdigit():
            pasta_raiz = get_object_or_404(PastaDocumento, id=int(pasta_raiz_id), obra=obra)
            if pasta_raiz.eh_drive:
                return Response({'detail': 'Não é possível extrair arquivos dentro de uma Pasta do Google Drive.'}, status=status.HTTP_400_BAD_REQUEST)

        publico_padrao = request.data.get('publico', False)
        if isinstance(publico_padrao, str):
            publico_padrao = publico_padrao.lower() in ['true', '1', 't', 'yes']
        else:
            publico_padrao = bool(publico_padrao)

        tipo_padrao = request.data.get('tipo', 'outro') or 'outro'

        if not zipfile.is_zipfile(arquivo_zip):
            return Response({'detail': 'O arquivo enviado não é um arquivo ZIP válido.'}, status=status.HTTP_400_BAD_REQUEST)

        arquivo_zip.seek(0)
        pastas_criadas = 0
        arquivos_importados = 0
        arquivos_atualizados = 0
        cache_pastas = {}

        def obter_ou_criar_pasta(nome_pasta, pai_obj):
            nonlocal pastas_criadas
            chave = (pai_obj.id if pai_obj else None, nome_pasta.strip().lower())
            if chave in cache_pastas:
                return cache_pastas[chave]
            existente = PastaDocumento.objects.filter(
                obra=obra,
                pasta_pai=pai_obj,
                eh_drive=False,
                nome__iexact=nome_pasta.strip()
            ).first()
            if existente:
                cache_pastas[chave] = existente
                return existente
            nova = PastaDocumento.objects.create(
                obra=obra,
                pasta_pai=pai_obj,
                nome=nome_pasta.strip(),
                eh_drive=False,
                publico=publico_padrao,
                criado_por=request.user,
            )
            pastas_criadas += 1
            cache_pastas[chave] = nova
            return nova

        with zipfile.ZipFile(arquivo_zip, 'r') as zf:
            for info in zf.infolist():
                raw_name = info.filename.replace('\\', '/')
                norm_path = posixpath.normpath(raw_name).lstrip('/')
                if not norm_path or norm_path == '.' or norm_path.startswith('..'):
                    continue

                partes = [p for p in norm_path.split('/') if p and p != '.']
                if not partes:
                    continue

                # Ignora metadados de sistema operacional
                if any(p.startswith('__MACOSX') or p in ['.DS_Store', 'Thumbs.db'] for p in partes):
                    continue

                eh_diretorio = info.is_dir() or raw_name.endswith('/')
                pasta_atual = pasta_raiz

                partes_pastas = partes if eh_diretorio else partes[:-1]
                for nome_p in partes_pastas:
                    pasta_atual = obter_ou_criar_pasta(nome_p, pasta_atual)

                if not eh_diretorio:
                    nome_arquivo_final = partes[-1].strip()
                    if not nome_arquivo_final or nome_arquivo_final.startswith('.'):
                        continue

                    conteudo_bytes = zf.read(info.filename)
                    titulo_base = os.path.splitext(nome_arquivo_final)[0] or nome_arquivo_final

                    doc_exist = DocumentoObra.objects.filter(
                        obra=obra,
                        pasta=pasta_atual,
                        nome_arquivo__iexact=nome_arquivo_final
                    ).first()

                    content_file = ContentFile(conteudo_bytes, name=nome_arquivo_final)
                    if doc_exist:
                        doc_exist.arquivo = content_file
                        doc_exist.nome_arquivo = nome_arquivo_final
                        doc_exist.tamanho_bytes = len(conteudo_bytes)
                        doc_exist.versao = (doc_exist.versao or 1) + 1
                        doc_exist.criado_por = request.user
                        doc_exist.save()
                        arquivos_atualizados += 1
                    else:
                        DocumentoObra.objects.create(
                            obra=obra,
                            pasta=pasta_atual,
                            titulo=titulo_base[:200],
                            nome_arquivo=nome_arquivo_final[:255],
                            tipo=tipo_padrao,
                            arquivo=content_file,
                            publico=publico_padrao,
                            tamanho_bytes=len(conteudo_bytes),
                            versao=1,
                            criado_por=request.user,
                        )
                        arquivos_importados += 1

        return Response({
            'status': 'success',
            'pastas_criadas': pastas_criadas,
            'arquivos_importados': arquivos_importados,
            'arquivos_atualizados': arquivos_atualizados,
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='download-zip')
    def download_zip(self, request):
        obra_param = request.query_params.get('obra') or request.query_params.get('obra_id')
        if not obra_param:
            return Response({'detail': 'Informe o parâmetro obra.'}, status=status.HTTP_400_BAD_REQUEST)

        obra = get_object_or_404(Obra, pk=obra_param) if str(obra_param).isdigit() else get_object_or_404(Obra, id_obra=obra_param)

        user = request.user
        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            if obra.empresa_id != user.empresa.id:
                raise PermissionDenied('Permissão negada.')

        pasta_param = request.query_params.get('pasta')
        pasta_inicial = None
        if pasta_param and str(pasta_param).isdigit():
            pasta_inicial = get_object_or_404(PastaDocumento, id=int(pasta_param), obra=obra)

        buffer = _gerar_zip_documentos_obra(obra, apenas_publicos=False, pasta_raiz=pasta_inicial)
        codigo_limpo = str(obra.id_obra or obra.id).replace('/', '-')
        filename = f"documentos_obra_{codigo_limpo}.zip"

        response = HttpResponse(buffer.getvalue(), content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


def _gerar_zip_documentos_obra(obra, apenas_publicos=False, pasta_raiz=None):
    """
    Empacota documentos e pastas da obra preservando a hierarquia de pastas em memória.
    """
    buffer = io.BytesIO()
    pastas_qs = PastaDocumento.objects.filter(obra=obra)
    docs_qs = DocumentoObra.objects.filter(obra=obra).select_related('pasta')

    if apenas_publicos:
        pastas_qs = pastas_qs.filter(publico=True)
        docs_qs = docs_qs.filter(publico=True)

    pastas_map = {p.id: p for p in pastas_qs}

    def caminho_pasta_relativo(pasta_obj):
        partes = []
        atual = pasta_obj
        visitados = set()
        while atual and atual.id not in visitados:
            if pasta_raiz and atual.id == pasta_raiz.id:
                break
            if apenas_publicos and atual.id not in pastas_map:
                # Se alguma pasta ancestral for privada no modo público, ignora ou coloca na raiz
                return None
            visitados.add(atual.id)
            partes.append(atual.nome.replace('/', '_'))
            atual = pastas_map.get(atual.pasta_pai_id) if atual.pasta_pai_id else None
        partes.reverse()
        return '/'.join(partes)

    def pertence_a_subarvore(pasta_obj, raiz_alvo):
        if not raiz_alvo:
            return True
        atual = pasta_obj
        visitados = set()
        while atual and atual.id not in visitados:
            if atual.id == raiz_alvo.id:
                return True
            visitados.add(atual.id)
            atual = pastas_map.get(atual.pasta_pai_id) if atual.pasta_pai_id else None
        return False

    nomes_usados = set()

    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Cria entradas de diretórios vazios e links do Google Drive
        for p in pastas_qs:
            if pasta_raiz and not pertence_a_subarvore(p, pasta_raiz):
                continue
            rel = caminho_pasta_relativo(p)
            if rel is None:
                continue
            if p.eh_drive:
                nome_link = f"{rel + '/' if rel else ''}{p.nome.replace('/', '_')} - Google Drive.txt"
                zf.writestr(nome_link, f"Pasta do Google Drive: {p.nome}\nLink: {p.link_drive}\n")
            elif rel:
                zf.writestr(f"{rel}/", "")

        for doc in docs_qs:
            if not doc.arquivo:
                continue
            if pasta_raiz:
                if not doc.pasta or not pertence_a_subarvore(doc.pasta, pasta_raiz):
                    continue

            rel_dir = ''
            if doc.pasta_id:
                if apenas_publicos and doc.pasta_id not in pastas_map:
                    # Documento público dentro de pasta ancestral privada: verifica cadeia
                    rel_dir = ''
                else:
                    pasta_obj = pastas_map.get(doc.pasta_id)
                    rel_calc = caminho_pasta_relativo(pasta_obj) if pasta_obj else ''
                    if rel_calc is None:
                        rel_dir = ''
                    else:
                        rel_dir = rel_calc

            nome_base = (doc.nome_arquivo or os.path.basename(doc.arquivo.name) or f"documento_{doc.id}").replace('/', '_')
            caminho_zip = f"{rel_dir}/{nome_base}" if rel_dir else nome_base

            # Evita colisão de nomes no mesmo diretório do ZIP
            contador = 1
            caminho_final = caminho_zip
            while caminho_final.lower() in nomes_usados:
                base, ext = os.path.splitext(caminho_zip)
                caminho_final = f"{base} ({contador}){ext}"
                contador += 1
            nomes_usados.add(caminho_final.lower())

            try:
                doc.arquivo.open('rb')
                zf.writestr(caminho_final, doc.arquivo.read())
                doc.arquivo.close()
            except Exception:
                continue

    buffer.seek(0)
    return buffer


class MensagemObraViewSet(viewsets.ModelViewSet):
    """
    API de Mensagens e Avisos (Chat) da Obra com dois canais:
    - 'fiscais': Exclusivo para Engenheiros Fiscais e PROINFRA.
    - 'empresa': Comunicação entre Fiscais/PROINFRA e Empresa Contratada.
    """
    serializer_class = MensagemObraSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        user = self.request.user
        qs = MensagemObra.objects.select_related('obra', 'autor', 'autor__engenheiro').all()

        canal = self.request.query_params.get('canal')
        if user.tipo == 'empresa':
            if canal == MensagemObra.CANAL_FISCAIS:
                raise PermissionDenied('A empresa não possui acesso ao canal interno dos fiscais.')
            if not hasattr(user, 'empresa'):
                return MensagemObra.objects.none()
            qs = qs.filter(obra__empresa=user.empresa, canal=MensagemObra.CANAL_EMPRESA)
        elif user.tipo == 'engenheiro':
            if canal in [MensagemObra.CANAL_FISCAIS, MensagemObra.CANAL_EMPRESA]:
                qs = qs.filter(canal=canal)
        elif user.tipo == 'proinfra' or user.is_superuser:
            if canal in [MensagemObra.CANAL_FISCAIS, MensagemObra.CANAL_EMPRESA]:
                qs = qs.filter(canal=canal)
        else:
            return MensagemObra.objects.none()

        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if str(obra_param).isdigit():
                qs = qs.filter(obra_id=int(obra_param))
            else:
                qs = qs.filter(obra__id_obra=obra_param)

        return qs.order_by('criado_em', 'id')

    def perform_create(self, serializer):
        user = self.request.user
        obra = serializer.validated_data.get('obra')
        canal = serializer.validated_data.get('canal', MensagemObra.CANAL_EMPRESA)

        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa') or obra.empresa_id != user.empresa.id:
                raise PermissionDenied('A sua empresa não está vinculada a esta obra.')
            if canal != MensagemObra.CANAL_EMPRESA:
                raise PermissionDenied('Empresas só podem enviar mensagens no canal Fiscais e Empresa.')
        elif user.tipo == 'engenheiro':
            eh_vinculado = hasattr(user, 'engenheiro') and (
                obra.engenheiros.filter(id=user.engenheiro.id).exists()
                or obra.gestor_contrato_id == user.engenheiro.id
            )
            if not eh_vinculado:
                raise PermissionDenied('Apenas engenheiros fiscais vinculados ou PROINFRA podem enviar mensagens nesta obra.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        msg = serializer.save(autor=user)

        # Notificações in-app para participantes do canal
        try:
            from apps.notificacoes.services import criar_notificacao
            destinatarios = []
            for eng in obra.engenheiros.select_related('usuario').all():
                if eng.usuario and eng.usuario_id != user.id:
                    destinatarios.append((eng.usuario, f"/engenheiro/obras/{obra.id}/mensagens"))
            if obra.gestor_contrato and obra.gestor_contrato.usuario and obra.gestor_contrato.usuario_id != user.id:
                destinatarios.append((obra.gestor_contrato.usuario, f"/engenheiro/obras/{obra.id}/mensagens"))
            if canal == MensagemObra.CANAL_EMPRESA and obra.empresa and obra.empresa.usuario and obra.empresa.usuario_id != user.id:
                destinatarios.append((obra.empresa.usuario, f"/empresa/obras/{obra.id}/mensagens"))

            vistos = set()
            canal_label = 'Somente Fiscais' if canal == MensagemObra.CANAL_FISCAIS else 'Fiscais e Empresa'
            for dest, link in destinatarios:
                if dest.id not in vistos:
                    vistos.add(dest.id)
                    criar_notificacao(
                        destinatario=dest,
                        tipo='outro',
                        titulo=f"Nova Mensagem ({canal_label}) - Obra {obra.id_obra}",
                        mensagem=f"{user.nome}: {msg.texto[:120]}",
                        link=link,
                        enviar_email=False,
                    )
        except Exception:
            pass

    def perform_destroy(self, instance):
        user = self.request.user
        if user.tipo != 'proinfra' and not user.is_superuser and instance.autor_id != user.id:
            raise PermissionDenied('Você só pode excluir suas próprias mensagens.')
        instance.delete()

