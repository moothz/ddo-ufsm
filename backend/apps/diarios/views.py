from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.permissions import (
    IsProinfra,
    IsEngenheiro,
    IsEmpresa,
    IsEngenheiroVinculado,
    IsEmpresaVinculada
)
from apps.notificacoes.services import criar_notificacao
from .models import Diario, AnexoDiario, ComentarioDiario
from .serializers import (
    DiarioSerializer,
    AnexoDiarioSerializer,
    ComentarioDiarioSerializer
)


class DiarioViewSet(viewsets.ModelViewSet):
    serializer_class = DiarioSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Diario.objects.select_related(
            'obra',
            'empresa__usuario',
            'visto_por__usuario'
        ).prefetch_related(
            'colaboradores',
            'anexos',
            'comentarios__engenheiro__usuario',
            'obra__engenheiros',
        ).all()

        # Isolamento por tipo de usuário
        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            queryset = queryset.filter(empresa=user.empresa)
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            # Engenheiro pode visualizar diários de todas as obras ou das suas vinculadas
            pass

        # Filtro por obra (id ou id_obra)
        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if obra_param.isdigit():
                queryset = queryset.filter(obra_id=int(obra_param))
            else:
                queryset = queryset.filter(obra__id_obra=obra_param)

        # Filtros adicionais: período e status visto
        data_inicio = self.request.query_params.get('data_inicio')
        if data_inicio:
            queryset = queryset.filter(data_publicacao__date__gte=data_inicio)

        data_fim = self.request.query_params.get('data_fim')
        if data_fim:
            queryset = queryset.filter(data_publicacao__date__lte=data_fim)

        visto = self.request.query_params.get('visto')
        if visto is not None:
            if visto.lower() in ['true', '1']:
                queryset = queryset.filter(visto_por__isnull=False)
            elif visto.lower() in ['false', '0']:
                queryset = queryset.filter(visto_por__isnull=True)

        dia_trabalhado = self.request.query_params.get('dia_trabalhado')
        if dia_trabalhado is not None:
            if dia_trabalhado.lower() in ['true', '1']:
                queryset = queryset.filter(dia_trabalhado=True)
            elif dia_trabalhado.lower() in ['false', '0']:
                queryset = queryset.filter(dia_trabalhado=False)

        # Busca por texto na descrição
        busca = self.request.query_params.get('q') or self.request.query_params.get('busca')
        if busca:
            queryset = queryset.filter(descricao__icontains=busca)

        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        obra = serializer.validated_data.get('obra')

        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa') or obra.empresa_id != user.empresa.id:
                raise PermissionDenied('A sua empresa não tem permissão para publicar diários nesta obra.')
            empresa = user.empresa
        elif user.tipo == 'proinfra' or user.is_superuser:
            empresa = obra.empresa
            if not empresa:
                raise ValidationError({'obra': 'A obra selecionada não possui uma empresa contratada vinculada.'})
        else:
            raise PermissionDenied('Apenas a empresa contratada ou o PROINFRA podem publicar diários.')

        diario = serializer.save(empresa=empresa)

        # Processar uploads de arquivos se enviados diretamente no form multipart
        arquivos = self.request.FILES.getlist('arquivos')
        for idx, arq in enumerate(arquivos):
            # Determinar tipo
            content_type = arq.content_type.lower() if arq.content_type else ''
            if content_type.startswith('video'):
                tipo = AnexoDiario.TIPO_VIDEO
            elif content_type.startswith('audio'):
                tipo = AnexoDiario.TIPO_AUDIO
            else:
                tipo = AnexoDiario.TIPO_FOTO

            AnexoDiario.objects.create(
                diario=diario,
                arquivo=arq,
                tipo=tipo,
                publico=True,
                ordem=idx
            )

        # Notificar engenheiros fiscais vinculados
        for eng in obra.engenheiros.select_related('usuario').all():
            if eng.usuario:
                criar_notificacao(
                    destinatario=eng.usuario,
                    tipo='novo_diario',
                    titulo=f"Novo Diário Publicado - Obra {obra.id_obra}",
                    mensagem=f"A empresa {empresa.razao_social or empresa.usuario.nome} publicou um novo diário na obra {obra.id_obra}.",
                    link=f"/engenheiro/obras/{obra.id}/diarios/{diario.id}"
                )

    def perform_update(self, serializer):
        diario = self.get_object()
        user = self.request.user

        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa') or diario.empresa_id != user.empresa.id:
                raise PermissionDenied('Permissão negada.')
            if diario.visto_por is not None:
                raise PermissionDenied('Diários que já receberam visto da fiscalização não podem ser alterados.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user
        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa') or instance.empresa_id != user.empresa.id:
                raise PermissionDenied('Permissão negada.')
            if instance.visto_por is not None:
                raise PermissionDenied('Diários que já receberam visto da fiscalização não podem ser descartados.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        instance.delete()

    @action(detail=False, methods=['get'], url_path='respostas-rapidas')
    def respostas_rapidas(self, request):
        """Retorna os botões de resposta rápida configurados pelo PROINFRA para comentários de diários."""
        user = request.user
        if user.tipo not in ['engenheiro', 'proinfra'] and not user.is_superuser:
            raise PermissionDenied('Apenas engenheiros fiscais ou PROINFRA podem consultar respostas rápidas.')

        from apps.notificacoes.models import ConfiguracaoSistema
        config = ConfiguracaoSistema.get_solo()
        return Response({
            'respostas_rapidas': config.get_respostas_rapidas_diario()
        })

    @action(detail=True, methods=['post'], url_path='marcar-visto')
    def marcar_visto(self, request, pk=None):
        """Marca o diário como visto pelo Engenheiro fiscal ou PROINFRA."""
        diario = self.get_object()
        user = request.user

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            # Verifica vínculo com a obra
            if not diario.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Você não é fiscal vinculado a esta obra.')
            diario.visto_por = user.engenheiro
        elif user.tipo == 'proinfra' or user.is_superuser:
            # Se proinfra, se tiver perfil engenheiro associa, senão mantém
            if hasattr(user, 'engenheiro'):
                diario.visto_por = user.engenheiro
        else:
            raise PermissionDenied('Apenas engenheiros fiscais ou PROINFRA podem marcar visto.')

        diario.data_visto = timezone.now()
        diario.save(update_fields=['visto_por', 'data_visto'])

        # Dispara notificação para a empresa
        if diario.empresa and diario.empresa.usuario:
            eng_nome = user.nome
            criar_notificacao(
                destinatario=diario.empresa.usuario,
                tipo='diario_visto',
                titulo=f"Diário Visto - Obra {diario.obra.id_obra}",
                mensagem=f"O engenheiro {eng_nome} marcou como visto o diário #{diario.id} da obra {diario.obra.id_obra}.",
                link=f"/empresa/obras/{diario.obra.id}/diarios/{diario.id}"
            )

        serializer = self.get_serializer(diario)
        return Response({
            'mensagem': 'Diário marcado como visto com sucesso.',
            'diario': serializer.data
        })

    @action(detail=True, methods=['patch', 'post'], url_path='visibilidade')
    def visibilidade(self, request, pk=None):
        """Alterna ou define a visibilidade pública de um diário específico."""
        diario = self.get_object()
        user = request.user

        if user.tipo == 'proinfra' or user.is_superuser:
            pass
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not diario.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Apenas engenheiros fiscais vinculados à obra podem alterar a visibilidade do diário.')
        else:
            raise PermissionDenied('Permissão negada.')

        if 'publico' in request.data:
            pub_raw = request.data.get('publico')
            if isinstance(pub_raw, str):
                diario.publico = pub_raw.lower() in ['true', '1', 't', 'yes']
            else:
                diario.publico = bool(pub_raw)
        else:
            diario.publico = not diario.publico

        diario.save(update_fields=['publico'])

        serializer = self.get_serializer(diario)
        return Response({
            'mensagem': 'Diário definido como público.' if diario.publico else 'Diário ocultado do portal público.',
            'diario': serializer.data,
        })

    @action(detail=True, methods=['post'], url_path='comentar')
    def comentar(self, request, pk=None):
        """Adiciona um comentário de fiscalização no diário."""
        diario = self.get_object()
        user = request.user

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not diario.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Apenas fiscais técnicos vinculados a esta obra podem comentar neste diário.')
        elif user.tipo == 'proinfra' or user.is_superuser:
            pass
        else:
            raise PermissionDenied('Apenas fiscais técnicos vinculados à obra ou PROINFRA podem comentar em diários de obra.')

        texto = request.data.get('texto', '').strip()
        if not texto:
            return Response({'erro': 'O texto do comentário é obrigatório.'}, status=status.HTTP_400_BAD_REQUEST)

        # Identifica o engenheiro
        if hasattr(user, 'engenheiro'):
            engenheiro = user.engenheiro
        else:
            # Se for superuser sem engenheiro, obtém ou cria engenheiro admin
            from apps.accounts.models import Engenheiro
            engenheiro, _ = Engenheiro.objects.get_or_create(usuario=user, defaults={'siape': 'ADMIN'})

        comentario = ComentarioDiario.objects.create(
            diario=diario,
            engenheiro=engenheiro,
            texto=texto
        )

        # Dispara notificação para a empresa
        if diario.empresa and diario.empresa.usuario:
            criar_notificacao(
                destinatario=diario.empresa.usuario,
                tipo='diario_comentado',
                titulo=f"Novo Comentário no Diário - Obra {diario.obra.id_obra}",
                mensagem=f"O engenheiro {user.nome} adicionou um comentário no diário #{diario.id} da obra {diario.obra.id_obra}.",
                link=f"/empresa/obras/{diario.obra.id}/diarios/{diario.id}"
            )

        comentario_serializer = ComentarioDiarioSerializer(comentario, context={'request': request})
        return Response({
            'mensagem': 'Comentário adicionado com sucesso.',
            'comentario': comentario_serializer.data
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'], url_path='anexos')
    def anexos(self, request, pk=None):
        """Lista ou faz upload de anexos para o diário."""
        diario = self.get_object()

        if request.method == 'GET':
            anexos = diario.anexos.all()
            serializer = AnexoDiarioSerializer(anexos, many=True, context={'request': request})
            return Response(serializer.data)

        # POST: Upload de anexo
        user = request.user
        if user.tipo == 'empresa' and (not hasattr(user, 'empresa') or diario.empresa_id != user.empresa.id):
            raise PermissionDenied('Permissão negada para adicionar anexos a este diário.')

        arquivo = request.FILES.get('arquivo')
        if not arquivo:
            return Response({'erro': 'Arquivo não fornecido.'}, status=status.HTTP_400_BAD_REQUEST)

        # Validação de tamanho máximo
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if arquivo.size > max_bytes:
            return Response(
                {'erro': f'O arquivo excede o limite máximo permitido de {settings.MAX_UPLOAD_SIZE_MB}MB.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        tipo = request.data.get('tipo')
        if not tipo:
            content_type = arquivo.content_type.lower() if arquivo.content_type else ''
            if content_type.startswith('video'):
                tipo = AnexoDiario.TIPO_VIDEO
            elif content_type.startswith('audio'):
                tipo = AnexoDiario.TIPO_AUDIO
            else:
                tipo = AnexoDiario.TIPO_FOTO

        publico_raw = request.data.get('publico', True)
        if isinstance(publico_raw, str):
            publico = publico_raw.lower() in ['true', '1', 't']
        else:
            publico = bool(publico_raw)

        legenda = request.data.get('legenda', '')
        ordem = int(request.data.get('ordem', 0))

        anexo = AnexoDiario.objects.create(
            diario=diario,
            arquivo=arquivo,
            tipo=tipo,
            publico=publico,
            legenda=legenda,
            ordem=ordem
        )

        serializer = AnexoDiarioSerializer(anexo, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['patch', 'delete'], url_path='anexos/(?P<anexo_id>[^/.]+)')
    def remover_anexo(self, request, anexo_id=None):
        """Atualiza visibilidade/legenda ou remove um anexo de diário específico."""
        try:
            anexo = AnexoDiario.objects.select_related('diario__obra').get(id=anexo_id)
        except AnexoDiario.DoesNotExist:
            return Response({'erro': 'Anexo não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        obra = anexo.diario.obra

        if request.method == 'DELETE':
            if user.tipo == 'empresa' and (not hasattr(user, 'empresa') or anexo.diario.empresa_id != user.empresa.id):
                raise PermissionDenied('Permissão negada.')
            elif user.tipo not in ['empresa', 'proinfra'] and not user.is_superuser:
                raise PermissionDenied('Permissão negada.')

            if obra.foto_principal_tipo == 'diario' and obra.foto_principal_id == anexo.id:
                obra.foto_principal_tipo = ''
                obra.foto_principal_id = None
                obra.save(update_fields=['foto_principal_tipo', 'foto_principal_id'])

            anexo.delete()
            return Response({'mensagem': 'Anexo removido com sucesso.'}, status=status.HTTP_204_NO_CONTENT)

        # PATCH: atualiza publico e/ou legenda (PROINFRA ou engenheiro fiscal vinculado à obra)
        if user.tipo == 'proinfra' or user.is_superuser:
            pass
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Apenas engenheiros fiscais vinculados à obra podem alterar este anexo.')
        else:
            raise PermissionDenied('Permissão negada.')

        campos_atualizados = []
        if 'publico' in request.data:
            pub_raw = request.data.get('publico')
            if isinstance(pub_raw, str):
                anexo.publico = pub_raw.lower() in ['true', '1', 't', 'yes']
            else:
                anexo.publico = bool(pub_raw)
            campos_atualizados.append('publico')

        if 'legenda' in request.data:
            anexo.legenda = str(request.data.get('legenda') or '')
            campos_atualizados.append('legenda')

        if campos_atualizados:
            anexo.save(update_fields=campos_atualizados)

        if not anexo.publico and obra.foto_principal_tipo == 'diario' and obra.foto_principal_id == anexo.id:
            obra.foto_principal_tipo = ''
            obra.foto_principal_id = None
            obra.save(update_fields=['foto_principal_tipo', 'foto_principal_id'])

        serializer = AnexoDiarioSerializer(anexo, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class GaleriaObraViewSet(viewsets.ViewSet):
    """
    Retorna fotos e vídeos (públicos e privados) de diários e vistorias da obra especificada.
    Endpoint: GET /api/v1/obras/{id}/galeria/
    """
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request, obra_id=None):
        from apps.obras.models import Obra
        try:
            if str(obra_id).isdigit():
                obra = Obra.objects.get(id=int(obra_id))
            else:
                obra = Obra.objects.get(id_obra=obra_id)
        except Obra.DoesNotExist:
            return Response({'erro': 'Obra não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        itens_galeria = []

        # 1. Anexos de Diários (públicos e privados para gestão na galeria)
        anexos_diario = AnexoDiario.objects.filter(
            diario__obra=obra,
            tipo__in=[AnexoDiario.TIPO_FOTO, AnexoDiario.TIPO_VIDEO]
        ).select_related('diario')

        for anexo in anexos_diario:
            url = request.build_absolute_uri(anexo.arquivo.url) if anexo.arquivo else ''
            itens_galeria.append({
                'id': f"diario_{anexo.id}",
                'anexo_id': anexo.id,
                'tipo': anexo.tipo,
                'arquivo_url': url,
                'legenda': anexo.legenda,
                'publico': anexo.publico,
                'eh_principal': (
                    anexo.tipo == AnexoDiario.TIPO_FOTO
                    and obra.foto_principal_tipo == 'diario'
                    and obra.foto_principal_id == anexo.id
                ),
                'data': anexo.criado_em.strftime('%d/%m/%Y %H:%M'),
                'origem': 'Diário de Obra',
                'origem_tipo': 'diario',
                'origem_id': anexo.diario_id,
                'timestamp': anexo.criado_em.timestamp(),
            })

        # 2. Fotos de Vistorias (públicas e privadas para gestão na galeria)
        try:
            from apps.vistorias.models import FotoVistoria
            fotos_vistoria = FotoVistoria.objects.filter(
                vistoria__obra=obra,
            ).select_related('vistoria')

            for fv in fotos_vistoria:
                url = request.build_absolute_uri(fv.arquivo.url) if fv.arquivo else ''
                itens_galeria.append({
                    'id': f"vistoria_{fv.id}",
                    'anexo_id': fv.id,
                    'tipo': 'foto',
                    'arquivo_url': url,
                    'legenda': fv.legenda,
                    'publico': fv.publico,
                    'eh_principal': (
                        obra.foto_principal_tipo == 'vistoria'
                        and obra.foto_principal_id == fv.id
                    ),
                    'data': fv.criado_em.strftime('%d/%m/%Y %H:%M'),
                    'origem': 'Vistoria Técnica',
                    'origem_tipo': 'vistoria',
                    'origem_id': fv.vistoria_id,
                    'timestamp': fv.criado_em.timestamp(),
                })
        except Exception:
            pass

        # Ordenar por timestamp desc
        itens_galeria.sort(key=lambda x: x['timestamp'], reverse=True)

        return Response(itens_galeria)
