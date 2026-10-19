import datetime
from decimal import Decimal
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework import permissions, status
from rest_framework.response import Response

from .models import Obra
from apps.diarios.models import AnexoDiario
from apps.vistorias.models import FotoVistoria


class PublicoObraListView(APIView):
    """
    Endpoint público (sem autenticação) para listagem das obras cadastradas na UFSM.
    Exibe dados básicos de transparência (nome, objeto, endereço, status, % executado).
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = Obra.objects.prefetch_related('medicoes').all()

        status_param = request.query_params.get('status')
        if status_param and status_param != 'Todos':
            qs = qs.filter(status=status_param.lower())

        q = request.query_params.get('q')
        if q:
            termo = q.strip()
            qs = qs.filter(
                Q(nome__icontains=termo) |
                Q(objeto_contratado__icontains=termo) |
                Q(endereco__icontains=termo) |
                Q(id_obra__icontains=termo)
            )

        resultado = []
        for obra in qs.order_by('-criado_em'):
            medicoes_aprovadas = [m for m in obra.medicoes.all() if m.status == 'aprovada']
            total_aprovado = sum((Decimal(str(m.valor_total)) for m in medicoes_aprovadas), Decimal('0.00'))
            
            valor_orc = obra.valor_contrato
            if hasattr(obra, 'orcamento') and obra.orcamento:
                itens_folha = obra.orcamento.itens.filter(eh_item_pai=False)
                if itens_folha.exists():
                    valor_orc = sum((i.valor_total_reajustado for i in itens_folha), Decimal('0.00'))

            perc_exec = float(round((total_aprovado / valor_orc) * Decimal('100.0'), 2)) if valor_orc > 0 else 0.0

            # Foto destaque pública
            foto_destaque = None
            primeira_foto_diario = AnexoDiario.objects.filter(
                diario__obra=obra,
                tipo='foto',
                publico=True
            ).order_by('-criado_em').first()

            if primeira_foto_diario and primeira_foto_diario.arquivo:
                foto_destaque = request.build_absolute_uri(primeira_foto_diario.arquivo.url) if request else primeira_foto_diario.arquivo.url
            else:
                primeira_foto_vistoria = FotoVistoria.objects.filter(
                    vistoria__obra=obra,
                    publico=True
                ).order_by('-criado_em').first()
                if primeira_foto_vistoria and primeira_foto_vistoria.arquivo:
                    foto_destaque = request.build_absolute_uri(primeira_foto_vistoria.arquivo.url) if request else primeira_foto_vistoria.arquivo.url

            resultado.append({
                'id': obra.id,
                'id_obra': obra.id_obra,
                'nome': obra.nome or obra.objeto_contratado,
                'objeto_contratado': obra.objeto_contratado,
                'endereco': obra.endereco,
                'area_total': float(obra.area_total) if obra.area_total else 0.0,
                'status': obra.status,
                'status_display': obra.get_status_display(),
                'data_inicio': obra.data_inicio,
                'previsao_termino': obra.previsao_termino,
                'percentual_executado': perc_exec,
                'foto_destaque': foto_destaque,
            })

        return Response(resultado)


class PublicoObraDetailView(APIView):
    """
    Endpoint público para detalhes de uma obra específica.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, id):
        obra = get_object_or_404(
            Obra.objects.prefetch_related('medicoes', 'engenheiros__usuario'),
            pk=id
        )
        hoje = datetime.date.today()

        dias_de_obra = (hoje - obra.data_inicio).days if obra.data_inicio and hoje >= obra.data_inicio else 0
        dias_restantes = (obra.previsao_termino - hoje).days if obra.previsao_termino and obra.previsao_termino >= hoje else 0

        medicoes_aprovadas = [m for m in obra.medicoes.all() if m.status == 'aprovada']
        total_aprovado = sum((Decimal(str(m.valor_total)) for m in medicoes_aprovadas), Decimal('0.00'))

        valor_orc = obra.valor_contrato
        if hasattr(obra, 'orcamento') and obra.orcamento:
            itens_folha = obra.orcamento.itens.filter(eh_item_pai=False)
            if itens_folha.exists():
                valor_orc = sum((i.valor_total_reajustado for i in itens_folha), Decimal('0.00'))

        perc_exec = float(round((total_aprovado / valor_orc) * Decimal('100.0'), 2)) if valor_orc > 0 else 0.0

        num_diarios = obra.diarios.count() if hasattr(obra, 'diarios') else 0
        num_vistorias = obra.vistorias.count() if hasattr(obra, 'vistorias') else 0

        engenheiros_vinculados = [
            {
                'id': eng.id,
                'siape': eng.siape,
                'nome': eng.usuario.nome if hasattr(eng, 'usuario') and eng.usuario else '',
                'email': eng.usuario.email if hasattr(eng, 'usuario') and eng.usuario else '',
            }
            for eng in obra.engenheiros.all()
            if hasattr(eng, 'usuario') and eng.usuario and eng.usuario.ativo
        ]

        return Response({
            'id': obra.id,
            'id_obra': obra.id_obra,
            'nome': obra.nome or obra.objeto_contratado,
            'objeto_contratado': obra.objeto_contratado,
            'endereco': obra.endereco,
            'area_total': float(obra.area_total) if obra.area_total else 0.0,
            'status': obra.status,
            'status_display': obra.get_status_display(),
            'data_inicio': obra.data_inicio,
            'previsao_termino': obra.previsao_termino,
            'dias_de_obra': dias_de_obra,
            'dias_restantes': dias_restantes,
            'percentual_executado': perc_exec,
            'num_diarios': num_diarios,
            'num_vistorias': num_vistorias,
            'engenheiros_vinculados': engenheiros_vinculados,
            'visibilidade_tabs': obra.get_visibilidade_tabs(),
        })


class PublicoObraFotosView(APIView):
    """
    Endpoint público para galeria de fotos de uma obra com publico=True.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, id):
        obra = get_object_or_404(Obra, pk=id)
        fotos = []

        # Fotos de Diários com publico=True
        anexos_diarios = AnexoDiario.objects.filter(
            diario__obra=obra,
            tipo='foto',
            publico=True
        ).select_related('diario').order_by('-diario__data_publicacao', 'ordem')

        for anexo in anexos_diarios:
            if anexo.arquivo:
                url = request.build_absolute_uri(anexo.arquivo.url) if request else anexo.arquivo.url
                fotos.append({
                    'id': f"diario_{anexo.id}",
                    'origem': 'Diário de Obra',
                    'origem_id': anexo.diario_id,
                    'data': anexo.diario.data_publicacao,
                    'arquivo_url': url,
                    'legenda': anexo.legenda or f"Foto do Diário #{anexo.diario_id}",
                })

        # Fotos de Vistorias com publico=True
        fotos_vistorias = FotoVistoria.objects.filter(
            vistoria__obra=obra,
            publico=True
        ).select_related('vistoria').order_by('-vistoria__data_vistoria', 'ordem')

        for fv in fotos_vistorias:
            if fv.arquivo:
                url = request.build_absolute_uri(fv.arquivo.url) if request else fv.arquivo.url
                fotos.append({
                    'id': f"vistoria_{fv.id}",
                    'origem': 'Vistoria Técnica',
                    'origem_id': fv.vistoria_id,
                    'data': fv.vistoria.data_vistoria,
                    'arquivo_url': url,
                    'legenda': fv.legenda or f"Foto da Vistoria #{fv.vistoria_id}",
                })

        fotos.sort(key=lambda x: x['data'] if x['data'] else datetime.datetime.min, reverse=True)
        return Response(fotos)
