from decimal import Decimal
from django.conf import settings
from django.utils import timezone
from rest_framework import viewsets, permissions, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError

from django.shortcuts import get_object_or_404
from apps.accounts.permissions import (
    IsProinfra,
    IsEngenheiro,
    IsEmpresa,
    IsEngenheiroVinculado,
    IsEmpresaVinculada
)
from apps.notificacoes.services import criar_notificacao
from apps.obras.models import Obra
from apps.orcamentos.models import Orcamento
from apps.vistorias.models import Vistoria
from .models import Medicao, ItemMedicao, DocumentoMedicao
from .services import (
    vincular_vistoria_medicao,
    build_boletim_medicao,
    build_resumo_quantidades_medicoes,
)
from .serializers import (
    MedicaoSerializer,
    ItemMedicaoSerializer,
    DocumentoMedicaoSerializer
)


class MedicaoViewSet(viewsets.ModelViewSet):
    serializer_class = MedicaoSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Medicao.objects.select_related(
            'obra',
            'orcamento',
            'medicao_referencia',
            'empresa__usuario',
            'aprovada_por__usuario',
            'vistoria_pre_medicao__engenheiro__usuario'
        ).prefetch_related(
            'itens__item_orcamento__orcamento',
            'documentos',
            'obra__orcamentos__itens',
            'obra__engenheiros__usuario',
            'vistoria_pre_medicao__pareceres__engenheiro__usuario',
            'vistoria_pre_medicao__medicoes_vinculadas__orcamento',
        ).all()

        # Isolamento por perfil
        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            queryset = queryset.filter(empresa=user.empresa)
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            pass

        # Filtro por obra
        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if obra_param.isdigit():
                queryset = queryset.filter(obra_id=int(obra_param))
            else:
                queryset = queryset.filter(obra__id_obra=obra_param)

        # Filtro por tipo de medição (contrato, aditivo, reajuste)
        tipo_param = self.request.query_params.get('tipo_medicao')
        if tipo_param:
            queryset = queryset.filter(tipo_medicao=tipo_param)

        # Filtro por planilha orçamentária
        orcamento_param = self.request.query_params.get('orcamento') or self.request.query_params.get('orcamento_id')
        if orcamento_param and str(orcamento_param).isdigit():
            queryset = queryset.filter(orcamento_id=int(orcamento_param))

        # Filtro por status
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)

        # Filtro para medições ainda sem vistoria pré-medição vinculada
        sem_vistoria = self.request.query_params.get('sem_vistoria')
        if sem_vistoria and sem_vistoria.lower() in ['true', '1']:
            queryset = queryset.filter(vistoria_pre_medicao__isnull=True)

        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        obra = serializer.validated_data.get('obra')
        tipo_medicao = serializer.validated_data.get('tipo_medicao', Medicao.TIPO_CONTRATO)
        medicao_referencia = serializer.validated_data.get('medicao_referencia')

        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa') or obra.empresa_id != user.empresa.id:
                raise PermissionDenied('A sua empresa não está vinculada a esta obra.')
            empresa = user.empresa
        elif user.tipo == 'proinfra' or user.is_superuser:
            empresa = obra.empresa
        else:
            raise PermissionDenied('Apenas a empresa contratada ou o PROINFRA podem criar medições.')

        data_inicio = serializer.validated_data.get('data_inicio')
        data_fim = serializer.validated_data.get('data_fim')

        exige_diario = not (tipo_medicao == Medicao.TIPO_REAJUSTE and medicao_referencia is not None)
        if exige_diario:
            if not data_inicio or not data_fim:
                raise serializers.ValidationError({
                    'erro': 'Informe as datas de início e fim do período para cadastrar a medição.'
                })

            if data_inicio > data_fim:
                raise serializers.ValidationError({
                    'erro': 'A data de início do período não pode ser posterior à data de término.'
                })

            from apps.diarios.models import Diario

            tem_diario = Diario.objects.filter(
                obra=obra,
                data_publicacao__date__gte=data_inicio,
                data_publicacao__date__lte=data_fim
            ).exists()

            if not tem_diario:
                dt_ini = data_inicio.strftime('%d/%m/%Y')
                dt_fim = data_fim.strftime('%d/%m/%Y')
                raise serializers.ValidationError({
                    'erro': f'Não é possível iniciar a medição: nenhum diário de obra foi localizado no período de {dt_ini} a {dt_fim}. Cadastre os diários de obra antes de lançar a medição.'
                })

        serializer.save(empresa=empresa, status=Medicao.STATUS_RASCUNHO)

    def perform_update(self, serializer):
        medicao = self.get_object()
        user = self.request.user

        # Regra de Imutabilidade: medição aprovada NÃO pode ser editada
        if medicao.status == Medicao.STATUS_APROVADA:
            raise PermissionDenied('Medições aprovadas são imutáveis e não podem ser alteradas. Solicite a reabertura ao engenheiro fiscal.')

        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa') or medicao.empresa_id != user.empresa.id:
                raise PermissionDenied('Permissão negada.')
            if medicao.status not in [Medicao.STATUS_RASCUNHO, Medicao.STATUS_RETORNADA]:
                raise PermissionDenied('Medições submetidas para aprovação não podem ser alteradas.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user

        # Regra de Imutabilidade
        if instance.status == Medicao.STATUS_APROVADA:
            raise PermissionDenied('Medições aprovadas são imutáveis e não podem ser excluídas.')

        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa') or instance.empresa_id != user.empresa.id:
                raise PermissionDenied('Permissão negada.')
            if instance.status != Medicao.STATUS_RASCUNHO:
                raise PermissionDenied('Apenas medições em rascunho podem ser excluídas.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        instance.delete()

    @action(detail=True, methods=['post'], url_path='submeter')
    def submeter(self, request, pk=None):
        """Empresa submete medição em rascunho ou retornada para aprovação do fiscal."""
        medicao = self.get_object()
        user = request.user

        if user.tipo == 'empresa' and (not hasattr(user, 'empresa') or medicao.empresa_id != user.empresa.id):
            raise PermissionDenied('Permissão negada.')

        if medicao.status == Medicao.STATUS_APROVADA:
            return Response({'erro': 'Medição já se encontra aprovada.'}, status=status.HTTP_400_BAD_REQUEST)

        if medicao.tipo_medicao == Medicao.TIPO_REAJUSTE:
            if Decimal(str(medicao.valor_total or '0.00')) <= Decimal('0.00'):
                return Response({'erro': 'Informe um valor de reajuste válido maior que zero.'}, status=status.HTTP_400_BAD_REQUEST)
        elif not medicao.itens.exists():
            return Response({'erro': 'A medição precisa conter ao menos um item com quantidade informada.'}, status=status.HTTP_400_BAD_REQUEST)

        medicao.status = Medicao.STATUS_SUBMETIDA
        medicao.flag_retorno = False
        medicao.save(update_fields=['status', 'flag_retorno', 'atualizado_em'])

        # Dispara notificação para todos os engenheiros fiscais vinculados
        for eng in medicao.obra.engenheiros.select_related('usuario').all():
            if eng.usuario:
                criar_notificacao(
                    destinatario=eng.usuario,
                    tipo='nova_medicao',
                    titulo=f"Medição #{medicao.numero} Submetida - Obra {medicao.obra.id_obra}",
                    mensagem=f"A medição #{medicao.numero} da obra {medicao.obra.id_obra} foi submetida pela empresa no valor de R$ {medicao.valor_total}.",
                    link=f"/engenheiro/obras/{medicao.obra_id}/medicoes/{medicao.id}"
                )

        serializer = self.get_serializer(medicao)
        return Response({
            'mensagem': f'Medição #{medicao.numero} submetida para aprovação com sucesso!',
            'medicao': serializer.data
        })

    @action(detail=True, methods=['post'], url_path='aprovar')
    def aprovar(self, request, pk=None):
        """Engenheiro fiscal vinculado ou PROINFRA aprova a medição, tornando-a imutável."""
        medicao = self.get_object()
        user = request.user

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not medicao.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Você não é o fiscal vinculado a esta obra.')
            aprovador = user.engenheiro
        elif user.tipo == 'proinfra' or user.is_superuser:
            aprovador = getattr(user, 'engenheiro', None)
        else:
            raise PermissionDenied('Apenas engenheiros fiscais ou PROINFRA podem aprovar medições.')

        if medicao.status == Medicao.STATUS_APROVADA:
            return Response({'erro': 'Esta medição já foi aprovada.'}, status=status.HTTP_400_BAD_REQUEST)

        vistoria = medicao.vistoria_pre_medicao
        if medicao.tipo_medicao == Medicao.TIPO_REAJUSTE and not vistoria:
            if not medicao.medicao_referencia or medicao.medicao_referencia.status != Medicao.STATUS_APROVADA:
                return Response(
                    {'erro': 'Para aprovar uma medição de reajuste, vincule uma medição base já aprovada ou uma Vistoria Pré-Medição concluída.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            if not vistoria:
                return Response(
                    {'erro': 'É obrigatório vincular uma Vistoria Pré-Medição concluída pelos fiscais antes de aprovar esta medição.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if vistoria.tipo != Vistoria.TIPO_PRE_MEDICAO:
                return Response(
                    {'erro': 'A vistoria vinculada deve ser do tipo Pré-Medição.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            vistoria.atualizar_status_conclusao()
            if vistoria.status != Vistoria.STATUS_CONCLUIDA:
                return Response(
                    {'erro': 'A Vistoria Pré-Medição vinculada ainda aguarda o parecer técnico de todos os fiscais da obra.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        medicao.status = Medicao.STATUS_APROVADA
        medicao.aprovada_por = aprovador
        medicao.data_aprovacao = timezone.now()
        medicao.flag_retorno = False
        medicao.save(update_fields=['status', 'aprovada_por', 'data_aprovacao', 'flag_retorno', 'atualizado_em'])

        # Dispara notificação para a empresa
        if medicao.empresa and medicao.empresa.usuario:
            criar_notificacao(
                destinatario=medicao.empresa.usuario,
                tipo='medicao_aprovada',
                titulo=f"Medição #{medicao.numero} Aprovada - Obra {medicao.obra.id_obra}",
                mensagem=f"A medição #{medicao.numero} (R$ {medicao.valor_total}) da obra {medicao.obra.id_obra} foi aprovada.",
                link=f"/empresa/obras/{medicao.obra_id}/medicoes/{medicao.id}"
            )

        serializer = self.get_serializer(medicao)
        return Response({
            'mensagem': f'Medição #{medicao.numero} aprovada com sucesso!',
            'medicao': serializer.data
        })

    @action(detail=True, methods=['post'], url_path='retornar')
    def retornar(self, request, pk=None):
        """Engenheiro fiscal devolve a medição com justificativa obrigatória."""
        medicao = self.get_object()
        user = request.user

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not medicao.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Você não é o fiscal vinculado a esta obra.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Apenas engenheiros fiscais ou PROINFRA podem retornar medições.')

        justificativa = request.data.get('justificativa', '').strip()
        if not justificativa:
            return Response(
                {'erro': 'O campo justificativa é obrigatório ao retornar uma medição.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        medicao.status = Medicao.STATUS_RETORNADA
        medicao.flag_retorno = True
        medicao.justificativa_retorno = justificativa
        medicao.aprovada_por = None
        medicao.data_aprovacao = None
        medicao.save(update_fields=['status', 'flag_retorno', 'justificativa_retorno', 'aprovada_por', 'data_aprovacao', 'atualizado_em'])

        # Dispara notificação para a empresa
        if medicao.empresa and medicao.empresa.usuario:
            criar_notificacao(
                destinatario=medicao.empresa.usuario,
                tipo='medicao_retornada',
                titulo=f"Medição #{medicao.numero} Retornada - Obra {medicao.obra.id_obra}",
                mensagem=f"A medição #{medicao.numero} foi retornada com a seguinte justificativa: {justificativa}",
                link=f"/empresa/obras/{medicao.obra_id}/medicoes/{medicao.id}"
            )

        serializer = self.get_serializer(medicao)
        return Response({
            'mensagem': f'Medição #{medicao.numero} retornada para a empresa com sucesso.',
            'medicao': serializer.data
        })

    @action(detail=True, methods=['post'], url_path='reabrir')
    def reabrir(self, request, pk=None):
        """Engenheiro fiscal reabre uma medição aprovada para o status submetida."""
        medicao = self.get_object()
        user = request.user

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not medicao.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Você não é o fiscal vinculado a esta obra.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Apenas engenheiros fiscais ou PROINFRA podem reabrir medições aprovadas.')

        if medicao.status != Medicao.STATUS_APROVADA:
            return Response({'erro': 'Apenas medições aprovadas podem ser reabertas.'}, status=status.HTTP_400_BAD_REQUEST)

        medicao.status = Medicao.STATUS_SUBMETIDA
        medicao.aprovada_por = None
        medicao.data_aprovacao = None
        medicao.flag_retorno = False
        medicao.save(update_fields=['status', 'aprovada_por', 'data_aprovacao', 'flag_retorno', 'atualizado_em'])

        serializer = self.get_serializer(medicao)
        return Response({
            'mensagem': f'Medição #{medicao.numero} reaberta com sucesso!',
            'medicao': serializer.data
        })

    @action(detail=True, methods=['post'], url_path='vincular-vistoria')
    def vincular_vistoria(self, request, pk=None):
        """Engenheiro fiscal vinculado ou PROINFRA vincula ou desvincula uma Vistoria Pré-Medição a esta medição."""
        medicao = self.get_object()
        vistoria_id = request.data.get('vistoria_id')

        if vistoria_id in (None, ''):
            vistoria = None
            mensagem = f'Vínculo de vistoria removido da Medição #{medicao.numero}.'
        else:
            try:
                vistoria_pk = int(vistoria_id)
            except (ValueError, TypeError):
                return Response({'erro': 'Identificador de vistoria inválido.'}, status=status.HTTP_400_BAD_REQUEST)
            vistoria = get_object_or_404(Vistoria, pk=vistoria_pk)
            mensagem = f'Vistoria Pré-Medição #{vistoria.id} vinculada à Medição #{medicao.numero} com sucesso!'

        vincular_vistoria_medicao(medicao, vistoria, request.user)
        medicao.refresh_from_db()
        serializer = self.get_serializer(medicao)
        return Response({
            'mensagem': mensagem,
            'medicao': serializer.data
        })

    @action(detail=True, methods=['get', 'post'], url_path='documentos')
    def documentos(self, request, pk=None):
        """Lista ou faz upload de documentos (NF, boleto, etc.) para a medição."""
        medicao = self.get_object()

        if request.method == 'GET':
            docs = medicao.documentos.all()
            serializer = DocumentoMedicaoSerializer(docs, many=True, context={'request': request})
            return Response(serializer.data)

        # POST: Upload
        if medicao.status == Medicao.STATUS_APROVADA:
            raise PermissionDenied('Não é possível adicionar documentos a uma medição já aprovada.')

        arquivo = request.FILES.get('arquivo')
        if not arquivo:
            return Response({'erro': 'Arquivo não fornecido.'}, status=status.HTTP_400_BAD_REQUEST)

        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if arquivo.size > max_bytes:
            return Response(
                {'erro': f'O arquivo excede o limite máximo permitido de {settings.MAX_UPLOAD_SIZE_MB}MB.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        descricao = request.data.get('descricao', '')

        doc = DocumentoMedicao.objects.create(
            medicao=medicao,
            arquivo=arquivo,
            descricao=descricao
        )

        serializer = DocumentoMedicaoSerializer(doc, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['delete'], url_path='documentos/(?P<doc_id>[^/.]+)')
    def remover_documento(self, request, doc_id=None):
        """Remove um documento de medição."""
        try:
            doc = DocumentoMedicao.objects.select_related('medicao').get(id=doc_id)
        except DocumentoMedicao.DoesNotExist:
            return Response({'erro': 'Documento não encontrado.'}, status=status.HTTP_404_NOT_FOUND)

        if doc.medicao.status == Medicao.STATUS_APROVADA:
            raise PermissionDenied('Não é possível remover documentos de uma medição já aprovada.')

        user = request.user
        if user.tipo == 'empresa' and (not hasattr(user, 'empresa') or doc.medicao.empresa_id != user.empresa.id):
            raise PermissionDenied('Permissão negada.')

        doc.delete()
        return Response({'mensagem': 'Documento removido com sucesso.'}, status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'], url_path='boletim')
    def boletim(self, request, pk=None):
        """
        Retorna a planilha completa do Boletim de Medição (padrão TCU):
        Acumulado Anterior, Medição Atual, Acumulado Total e Saldo a Medir
        com percentuais ponderados nas linhas de grupo e totais gerais.
        """
        medicao = self.get_object()
        if medicao.tipo_medicao == Medicao.TIPO_REAJUSTE:
            return Response({
                'tipo_medicao': medicao.tipo_medicao,
                'orcamento_id': None,
                'orcamento_titulo': 'Demonstrativo de Reajuste',
                'itens': [],
                'totais': None,
            })

        orcamento = medicao.orcamento or getattr(medicao.obra, 'orcamento', None)
        dados = build_boletim_medicao(
            obra=medicao.obra,
            orcamento=orcamento,
            medicoes_selecionadas=[medicao],
            as_float=True,
        )
        return Response(dados)

    @action(detail=False, methods=['get'], url_path='resumo-quantidades')
    def resumo_quantidades(self, request):
        """
        Retorna a matriz 'Resumo Quantidades' com todas as medições da planilha lado a lado,
        total medido, percentual acumulado, saldo e alerta de quantidade acima do contratado.
        """
        obra_param = request.query_params.get('obra') or request.query_params.get('obra_id')
        if not obra_param:
            return Response({'erro': 'Informe o parâmetro obra.'}, status=status.HTTP_400_BAD_REQUEST)

        if str(obra_param).isdigit():
            obra = get_object_or_404(Obra, pk=int(obra_param))
        else:
            obra = get_object_or_404(Obra, id_obra=obra_param)

        user = request.user
        if user.tipo == 'empresa':
            if not hasattr(user, 'empresa') or obra.empresa_id != user.empresa.id:
                raise PermissionDenied('Permissão negada.')

        orcamento_id = request.query_params.get('orcamento') or request.query_params.get('orcamento_id')
        if orcamento_id and str(orcamento_id).isdigit():
            orcamento = get_object_or_404(Orcamento, pk=int(orcamento_id), obra=obra)
        else:
            orcamento = getattr(obra, 'orcamento', None)

        incluir_nao_aprovadas = str(request.query_params.get('incluir_nao_aprovadas', 'true')).lower() in ['true', '1', 't', 'yes']
        dados = build_resumo_quantidades_medicoes(
            obra=obra,
            orcamento=orcamento,
            incluir_nao_aprovadas=incluir_nao_aprovadas,
        )
        return Response(dados)
