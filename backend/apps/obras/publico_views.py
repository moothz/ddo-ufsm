import datetime
import mimetypes
import os
from decimal import Decimal
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework import permissions, status
from rest_framework.response import Response

from .models import Obra, PastaDocumento, DocumentoObra
from .views import _gerar_zip_documentos_obra
from apps.diarios.models import Diario, AnexoDiario
from apps.vistorias.models import FotoVistoria


class PublicoObraListView(APIView):
    """
    Endpoint público (sem autenticação) para listagem das obras cadastradas na UFSM.
    Exibe dados básicos de transparência (nome, objeto, endereço, status, % executado).
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        qs = Obra.objects.prefetch_related('medicoes', 'aditivos_prazo', 'aditivos_valor', 'reajustes_contratuais').all()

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
            vis_tabs = obra.get_visibilidade_tabs()
            if not vis_tabs.get('dashboard', False):
                continue

            medicoes_aprovadas = [m for m in obra.medicoes.all() if m.status == 'aprovada']
            total_aprovado = sum((Decimal(str(m.valor_total)) for m in medicoes_aprovadas), Decimal('0.00'))
            
            valor_orc = obra.valor_contrato_atualizado
            if hasattr(obra, 'orcamento') and obra.orcamento:
                itens_folha = obra.orcamento.itens.filter(eh_item_pai=False)
                if itens_folha.exists():
                    valor_orc = sum((i.valor_total_reajustado for i in itens_folha), Decimal('0.00'))

            perc_exec = float(round((total_aprovado / valor_orc) * Decimal('100.0'), 2)) if valor_orc > 0 else 0.0

            # Foto destaque pública (somente se a aba galeria estiver pública)
            foto_destaque = None
            if vis_tabs.get('galeria', False):
                if obra.foto_principal_tipo == 'diario' and obra.foto_principal_id:
                    foto_pref = AnexoDiario.objects.filter(
                        id=obra.foto_principal_id,
                        diario__obra=obra,
                        diario__publico=True,
                        tipo='foto',
                        publico=True
                    ).first()
                    if foto_pref and foto_pref.arquivo:
                        foto_destaque = request.build_absolute_uri(foto_pref.arquivo.url) if request else foto_pref.arquivo.url
                elif obra.foto_principal_tipo == 'vistoria' and obra.foto_principal_id:
                    foto_pref = FotoVistoria.objects.filter(
                        id=obra.foto_principal_id,
                        vistoria__obra=obra,
                        publico=True
                    ).first()
                    if foto_pref and foto_pref.arquivo:
                        foto_destaque = request.build_absolute_uri(foto_pref.arquivo.url) if request else foto_pref.arquivo.url

                if not foto_destaque:
                    primeira_foto_diario = AnexoDiario.objects.filter(
                        diario__obra=obra,
                        diario__publico=True,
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
                'numero_contrato': obra.numero_contrato,
                'nome': obra.nome or obra.objeto_contratado,
                'objeto_contratado': obra.objeto_contratado,
                'endereco': obra.endereco,
                'quantidade': float(obra.quantidade) if obra.quantidade else 0.0,
                'unidade': obra.unidade or 'm²',
                'area_total': float(obra.quantidade) if obra.quantidade else 0.0,
                'status': obra.status,
                'status_display': obra.get_status_display(),
                'data_inicio': obra.data_inicio,
                'prazo_dias': obra.prazo_dias,
                'total_dias_aditivos': obra.total_dias_aditivos,
                'prazo_total_dias': obra.prazo_total_dias,
                'previsao_termino_original': obra.previsao_termino_original,
                'previsao_termino': obra.previsao_termino,
                'percentual_executado': perc_exec,
                'foto_destaque': foto_destaque,
                'visibilidade_tabs': vis_tabs,
            })

        return Response(resultado)


class PublicoObraDetailView(APIView):
    """
    Endpoint público para detalhes de uma obra específica.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, id):
        obra = get_object_or_404(
            Obra.objects.prefetch_related('medicoes', 'engenheiros__usuario', 'aditivos_prazo', 'aditivos_valor', 'reajustes_contratuais').select_related('gestor_contrato__usuario'),
            pk=id
        )
        vis_tabs = obra.get_visibilidade_tabs()
        if not vis_tabs.get('dashboard', False):
            return Response(
                {'detail': 'Obra não disponível no painel público.'},
                status=status.HTTP_404_NOT_FOUND
            )

        hoje = datetime.date.today()

        dias_de_obra = (hoje - obra.data_inicio).days if obra.data_inicio and hoje >= obra.data_inicio else 0
        dias_restantes = (obra.previsao_termino - hoje).days if obra.previsao_termino and obra.previsao_termino >= hoje else 0

        medicoes_aprovadas = [m for m in obra.medicoes.all() if m.status == 'aprovada']
        total_aprovado = sum((Decimal(str(m.valor_total)) for m in medicoes_aprovadas), Decimal('0.00'))

        valor_orc = obra.valor_contrato_atualizado
        if hasattr(obra, 'orcamento') and obra.orcamento:
            itens_folha = obra.orcamento.itens.filter(eh_item_pai=False)
            if itens_folha.exists():
                valor_orc = sum((i.valor_total_reajustado for i in itens_folha), Decimal('0.00'))

        perc_exec = float(round((total_aprovado / valor_orc) * Decimal('100.0'), 2)) if valor_orc > 0 else 0.0

        num_diarios = obra.diarios.filter(publico=True).count() if vis_tabs.get('diarios', False) and hasattr(obra, 'diarios') else 0
        num_vistorias = obra.vistorias.count() if vis_tabs.get('vistorias', False) and hasattr(obra, 'vistorias') else 0

        engenheiros_vinculados = []
        gestor_detalhes = None
        if vis_tabs.get('engenheiros', False):
            engenheiros_vinculados = [
                {
                    'id': eng.id,
                    'siape': eng.siape,
                    'nome': eng.usuario.nome if hasattr(eng, 'usuario') and eng.usuario else '',
                    'email': eng.usuario.email if hasattr(eng, 'usuario') and eng.usuario else '',
                    'cargo': eng.cargo or (eng.usuario.cargo if hasattr(eng, 'usuario') and eng.usuario else ''),
                }
                for eng in obra.engenheiros.all()
                if hasattr(eng, 'usuario') and eng.usuario and eng.usuario.ativo
            ]

            if obra.gestor_contrato and hasattr(obra.gestor_contrato, 'usuario') and obra.gestor_contrato.usuario:
                gestor_detalhes = {
                    'id': obra.gestor_contrato.id,
                    'siape': obra.gestor_contrato.siape,
                    'nome': obra.gestor_contrato.usuario.nome,
                    'email': obra.gestor_contrato.usuario.email,
                    'cargo': obra.gestor_contrato.cargo or obra.gestor_contrato.usuario.cargo,
                }

        pastas_publicas = []
        documentos_publicos = []
        if vis_tabs.get('documentos', False):
            pastas_qs = PastaDocumento.objects.filter(obra=obra, publico=True).order_by('-eh_drive', 'nome', 'id')
            pastas_publicas_ids = {p.id for p in pastas_qs}

            pastas_publicas = [
                {
                    'id': p.id,
                    'nome': p.nome,
                    'pasta_pai': p.pasta_pai_id if p.pasta_pai_id in pastas_publicas_ids else None,
                    'eh_drive': p.eh_drive,
                    'link_drive': p.link_drive,
                    'criado_em': p.criado_em,
                }
                for p in pastas_qs
            ]

            docs_qs = DocumentoObra.objects.filter(obra=obra, publico=True).order_by('-criado_em')
            for doc in docs_qs:
                url_arq = None
                if doc.arquivo:
                    try:
                        url_arq = request.build_absolute_uri(doc.arquivo.url) if request else doc.arquivo.url
                    except Exception:
                        url_arq = None
                documentos_publicos.append({
                    'id': doc.id,
                    'titulo': doc.titulo,
                    'nome_arquivo': doc.nome_arquivo or (os.path.basename(doc.arquivo.name) if doc.arquivo else doc.titulo),
                    'tipo': doc.tipo,
                    'tipo_display': doc.get_tipo_display(),
                    'pasta': doc.pasta_id if doc.pasta_id in pastas_publicas_ids else None,
                    'tamanho_bytes': doc.tamanho_bytes,
                    'versao': doc.versao,
                    'arquivo_url': url_arq,
                    'download_url': f"/api/v1/publico/obras/{obra.id}/documentos/{doc.id}/download/",
                    'criado_em': doc.criado_em,
                })

        return Response({
            'id': obra.id,
            'id_obra': obra.id_obra,
            'numero_contrato': obra.numero_contrato,
            'nome': obra.nome or obra.objeto_contratado,
            'objeto_contratado': obra.objeto_contratado,
            'endereco': obra.endereco,
            'quantidade': float(obra.quantidade) if obra.quantidade else 0.0,
            'unidade': obra.unidade or 'm²',
            'area_total': float(obra.quantidade) if obra.quantidade else 0.0,
            'status': obra.status,
            'status_display': obra.get_status_display(),
            'data_inicio': obra.data_inicio,
            'prazo_dias': obra.prazo_dias,
            'total_dias_aditivos': obra.total_dias_aditivos,
            'prazo_total_dias': obra.prazo_total_dias,
            'previsao_termino_original': obra.previsao_termino_original,
            'previsao_termino': obra.previsao_termino,
            'dias_de_obra': dias_de_obra,
            'dias_restantes': dias_restantes,
            'percentual_executado': perc_exec,
            'num_diarios': num_diarios,
            'num_vistorias': num_vistorias,
            'gestor_contrato_detalhes': gestor_detalhes,
            'engenheiros_vinculados': engenheiros_vinculados,
            'visibilidade_tabs': vis_tabs,
            'pastas_publicas': pastas_publicas,
            'documentos_publicos': documentos_publicos,
        })


class PublicoDocumentoDownloadView(APIView):
    """
    Endpoint público para download direto de um documento público da obra.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, id, doc_id):
        obra = get_object_or_404(Obra, pk=id)
        if not obra.is_tab_publica('dashboard') or not obra.is_tab_publica('documentos'):
            return Response({'detail': 'Recurso não disponível no painel público.'}, status=status.HTTP_404_NOT_FOUND)
        doc = get_object_or_404(DocumentoObra, pk=doc_id, obra=obra, publico=True)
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
            return Response({'detail': 'Não foi possível ler o arquivo.'}, status=status.HTTP_404_NOT_FOUND)

        response = HttpResponse(conteudo, content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{nome_download}"'
        return response


class PublicoDocumentosZipDownloadView(APIView):
    """
    Endpoint público para download em .zip de todos os documentos públicos da obra.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, id):
        obra = get_object_or_404(Obra, pk=id)
        if not obra.is_tab_publica('dashboard') or not obra.is_tab_publica('documentos'):
            return Response({'detail': 'Recurso não disponível no painel público.'}, status=status.HTTP_404_NOT_FOUND)
        buffer = _gerar_zip_documentos_obra(obra, apenas_publicos=True)
        codigo_limpo = str(obra.id_obra or obra.id).replace('/', '-')
        filename = f"documentos_publicos_obra_{codigo_limpo}.zip"

        response = HttpResponse(buffer.getvalue(), content_type='application/zip')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class PublicoObraFotosView(APIView):
    """
    Endpoint público para galeria de fotos de uma obra com publico=True.
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, id):
        obra = get_object_or_404(Obra, pk=id)
        if not obra.is_tab_publica('dashboard'):
            return Response({'detail': 'Obra não disponível no painel público.'}, status=status.HTTP_404_NOT_FOUND)
        if not obra.is_tab_publica('galeria'):
            return Response([])
        fotos = []

        # Fotos de Diários com publico=True (apenas de diários públicos)
        anexos_diarios = AnexoDiario.objects.filter(
            diario__obra=obra,
            diario__publico=True,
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


class PublicoObraDiariosView(APIView):
    """
    Endpoint público para listagem de diários de obra públicos (quando a aba Diários está pública).
    """
    permission_classes = [permissions.AllowAny]

    def get(self, request, id):
        obra = get_object_or_404(Obra, pk=id)
        if not obra.is_tab_publica('dashboard'):
            return Response({'detail': 'Obra não disponível no painel público.'}, status=status.HTTP_404_NOT_FOUND)
        if not obra.is_tab_publica('diarios'):
            return Response([])

        diarios_qs = (
            Diario.objects.filter(obra=obra, publico=True)
            .prefetch_related('anexos')
            .order_by('-data_publicacao', '-id')
        )

        resultado = []
        for diario in diarios_qs:
            fotos_diario = []
            for anexo in diario.anexos.all():
                if anexo.tipo == AnexoDiario.TIPO_FOTO and anexo.publico and anexo.arquivo:
                    url = request.build_absolute_uri(anexo.arquivo.url) if request else anexo.arquivo.url
                    fotos_diario.append({
                        'id': f"diario_{anexo.id}",
                        'arquivo_url': url,
                        'legenda': anexo.legenda or f"Foto do Diário #{diario.id}",
                    })

            resultado.append({
                'id': diario.id,
                'data_publicacao': diario.data_publicacao,
                'dia_trabalhado': diario.dia_trabalhado,
                'clima': diario.clima or [],
                'descricao': diario.descricao,
                'fotos': fotos_diario,
            })

        return Response(resultado)

