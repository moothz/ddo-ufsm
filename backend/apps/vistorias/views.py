from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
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
from apps.medicoes.models import Medicao
from apps.medicoes.services import vincular_vistoria_medicao, validar_usuario_fiscal_obra
from apps.notificacoes.services import criar_notificacao
from apps.obras.models import Obra
from .models import Vistoria, ParecerVistoria, FotoVistoria, ProblemaObra
from .serializers import VistoriaSerializer, ParecerVistoriaSerializer, FotoVistoriaSerializer, ProblemaObraSerializer


class VistoriaViewSet(viewsets.ModelViewSet):
    serializer_class = VistoriaSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Vistoria.objects.select_related(
            'obra',
            'engenheiro__usuario',
        ).prefetch_related(
            'fotos',
            'pareceres__engenheiro__usuario',
            'pareceres__fotos',
            'obra__engenheiros__usuario',
            'medicoes_vinculadas__orcamento',
            'medicoes_vinculadas__itens__item_orcamento',
        ).all()

        # Isolamento por tipo de usuário
        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            queryset = queryset.filter(obra__empresa=user.empresa)
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            pass

        # Filtro por obra
        obra_param = self.request.query_params.get('obra') or self.request.query_params.get('obra_id')
        if obra_param:
            if obra_param.isdigit():
                queryset = queryset.filter(obra_id=int(obra_param))
            else:
                queryset = queryset.filter(obra__id_obra=obra_param)

        # Filtro por tipo
        tipo = self.request.query_params.get('tipo')
        if tipo:
            queryset = queryset.filter(tipo=tipo)

        # Filtro por status
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)

        # Filtro para vistorias disponíveis para vinculação em medição (1:N: concluídas permanecem disponíveis)
        disponivel_medicao = self.request.query_params.get('disponivel_medicao')
        if disponivel_medicao and disponivel_medicao.lower() in ['true', '1']:
            queryset = queryset.filter(
                tipo=Vistoria.TIPO_PRE_MEDICAO,
                status=Vistoria.STATUS_CONCLUIDA,
            )

        # Filtro por período
        data_inicio = self.request.query_params.get('data_inicio')
        if data_inicio:
            queryset = queryset.filter(data_vistoria__date__gte=data_inicio)

        data_fim = self.request.query_params.get('data_fim')
        if data_fim:
            queryset = queryset.filter(data_vistoria__date__lte=data_fim)

        busca = self.request.query_params.get('q') or self.request.query_params.get('busca')
        if busca:
            queryset = queryset.filter(descricao__icontains=busca)

        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        obra = serializer.validated_data.get('obra')
        tipo = serializer.validated_data.get('tipo', Vistoria.TIPO_ORDINARIA)
        medicao_id = serializer.validated_data.pop('medicao_id', None)
        medicoes_ids = serializer.validated_data.pop('medicoes_ids', None) or []

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Você não é fiscal vinculado a esta obra para publicar vistorias.')
            engenheiro = user.engenheiro
        elif user.tipo == 'proinfra' or user.is_superuser:
            if hasattr(user, 'engenheiro'):
                engenheiro = user.engenheiro
            else:
                from apps.accounts.models import Engenheiro
                engenheiro, _ = Engenheiro.objects.get_or_create(usuario=user, defaults={'siape': 'ADMIN'})
        else:
            raise PermissionDenied('Apenas engenheiros fiscais ou PROINFRA podem cadastrar vistorias.')

        if tipo == Vistoria.TIPO_PRE_MEDICAO and not obra.engenheiros.exists():
            raise ValidationError('A obra precisa ter ao menos um engenheiro fiscal vinculado para criar vistoria pré-medição.')

        ids_para_vincular = []
        if medicao_id is not None:
            ids_para_vincular.append(medicao_id)
        for mid in medicoes_ids:
            if mid is not None and mid not in ids_para_vincular:
                ids_para_vincular.append(mid)

        medicoes_vinc = []
        if ids_para_vincular:
            if tipo != Vistoria.TIPO_PRE_MEDICAO:
                raise ValidationError({'erro': 'Apenas vistorias do tipo Pré-Medição podem ser vinculadas a uma medição.'})
            meds_map = {
                m.id: m
                for m in Medicao.objects.select_related('obra', 'vistoria_pre_medicao').filter(pk__in=ids_para_vincular)
            }
            for mid in ids_para_vincular:
                if mid not in meds_map:
                    raise ValidationError({'erro': f'A medição #{mid} selecionada para vínculo não foi encontrada.'})
                medicoes_vinc.append(meds_map[mid])

        with transaction.atomic():
            vistoria = serializer.save(engenheiro=engenheiro)

            # Se for pré-medição, cria automaticamente o primeiro parecer com a descrição e clima do fiscal criador
            if tipo == Vistoria.TIPO_PRE_MEDICAO:
                ParecerVistoria.objects.create(
                    vistoria=vistoria,
                    engenheiro=engenheiro,
                    descricao=vistoria.descricao or 'Vistoria pré-medição iniciada.',
                    clima=vistoria.clima or []
                )
                vistoria.atualizar_status_conclusao()

            for med_vinc in medicoes_vinc:
                vincular_vistoria_medicao(med_vinc, vistoria, user)

        # Notificações após persistência
        if tipo == Vistoria.TIPO_PRE_MEDICAO:
            fiscais_pendentes = vistoria.obra.engenheiros.exclude(id=engenheiro.id).select_related('usuario')
            nums_label = ', '.join(f"#{m.numero}" for m in medicoes_vinc)
            ref_medicao = f" referente à(s) Medição(ões) {nums_label}" if medicoes_vinc else ""
            for f in fiscais_pendentes:
                if f.usuario:
                    criar_notificacao(
                        destinatario=f.usuario,
                        tipo='nova_vistoria',
                        titulo=f"Vistoria Pré-Medição Requer Parecer - Obra {obra.id_obra}",
                        mensagem=(
                            f"O fiscal {user.nome} iniciou uma vistoria pré-medição{ref_medicao} "
                            f"na obra {obra.id_obra}. Registre seu parecer técnico."
                        ),
                        link=f"/engenheiro/obras/{obra.id}/vistorias"
                    )

            if vistoria.status == Vistoria.STATUS_CONCLUIDA and obra.empresa and obra.empresa.usuario:
                msg_empresa = (
                    f"A vistoria pré-medição #{vistoria.id} para a(s) Medição(ões) {nums_label} foi concluída pela fiscalização."
                    if medicoes_vinc
                    else f"Uma nova vistoria pré-medição (#{vistoria.id}) foi concluída pela fiscalização na obra {obra.id_obra}."
                )
                link_empresa = (
                    f"/empresa/obras/{obra.id}/medicoes/{medicoes_vinc[0].id}"
                    if medicoes_vinc
                    else f"/empresa/obras/{obra.id}/vistorias"
                )
                criar_notificacao(
                    destinatario=obra.empresa.usuario,
                    tipo='nova_vistoria',
                    titulo=f"Vistoria Pré-Medição Concluída - Obra {obra.id_obra}",
                    mensagem=msg_empresa,
                    link=link_empresa
                )
        else:
            # Notificar empresa de vistoria ordinária
            if obra.empresa and obra.empresa.usuario:
                criar_notificacao(
                    destinatario=obra.empresa.usuario,
                    tipo='nova_vistoria',
                    titulo=f"Nova Vistoria Registrada - Obra {obra.id_obra}",
                    mensagem=f"O engenheiro fiscal {user.nome} realizou uma nova vistoria técnica na obra {obra.id_obra}.",
                    link=f"/empresa/obras/{obra.id}/vistorias"
                )

    def perform_update(self, serializer):
        user = self.request.user
        vistoria = self.get_object()

        # Se estiver vinculada a pelo menos uma medição aprovada (imutável), proíbe alteração
        if vistoria.medicoes_vinculadas.filter(status=Medicao.STATUS_APROVADA).exists():
            raise PermissionDenied('Esta vistoria está vinculada a uma medição aprovada e não pode ser editada.')

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if vistoria.engenheiro_id != user.engenheiro.id and not vistoria.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Permissão negada.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        instance = serializer.save()
        if instance.tipo == Vistoria.TIPO_PRE_MEDICAO:
            instance.atualizar_status_conclusao()

    def perform_destroy(self, instance):
        user = self.request.user

        if instance.medicoes_vinculadas.exists():
            raise PermissionDenied('Esta vistoria está vinculada a uma ou mais medições e não pode ser excluída.')

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if instance.engenheiro_id != user.engenheiro.id and not instance.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Permissão negada.')
        elif user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Permissão negada.')

        instance.delete()

    @action(detail=True, methods=['get', 'post'], url_path='fotos')
    def fotos(self, request, pk=None):
        """Lista ou faz upload de fotos para a vistoria."""
        vistoria = self.get_object()

        if request.method == 'GET':
            fotos = vistoria.fotos.all()
            serializer = FotoVistoriaSerializer(fotos, many=True, context={'request': request})
            return Response(serializer.data)

        # POST: Upload
        user = request.user
        if user.tipo != 'engenheiro' and user.tipo != 'proinfra' and not user.is_superuser:
            raise PermissionDenied('Apenas engenheiros fiscais podem anexar fotos a vistorias.')

        arquivo = request.FILES.get('arquivo')
        if not arquivo:
            return Response({'erro': 'Arquivo não fornecido.'}, status=status.HTTP_400_BAD_REQUEST)

        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if arquivo.size > max_bytes:
            return Response(
                {'erro': f'O arquivo excede o limite máximo permitido de {settings.MAX_UPLOAD_SIZE_MB}MB.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        legenda = request.data.get('legenda', '')
        publico_raw = request.data.get('publico', False)
        if isinstance(publico_raw, str):
            publico = publico_raw.lower() in ['true', '1', 't', 'yes']
        else:
            publico = bool(publico_raw)

        ordem = int(request.data.get('ordem', 0))

        foto = FotoVistoria.objects.create(
            vistoria=vistoria,
            arquivo=arquivo,
            legenda=legenda,
            publico=publico,
            ordem=ordem
        )

        serializer = FotoVistoriaSerializer(foto, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['patch', 'delete'], url_path='fotos/(?P<foto_id>[^/.]+)')
    def gerenciar_foto(self, request, foto_id=None):
        """Atualiza visibilidade/legenda ou remove uma foto de vistoria."""
        try:
            foto = FotoVistoria.objects.select_related('vistoria__obra').get(id=foto_id)
        except FotoVistoria.DoesNotExist:
            return Response({'erro': 'Foto não encontrada.'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user
        if user.tipo == 'proinfra' or user.is_superuser:
            pass
        elif user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            eh_fiscal = (
                foto.vistoria.engenheiro_id == user.engenheiro.id
                or foto.vistoria.obra.engenheiros.filter(id=user.engenheiro.id).exists()
            )
            if not eh_fiscal:
                raise PermissionDenied('Apenas engenheiros fiscais vinculados à obra podem alterar esta foto.')
        else:
            raise PermissionDenied('Permissão negada.')

        obra = foto.vistoria.obra
        if request.method == 'DELETE':
            if obra.foto_principal_tipo == 'vistoria' and obra.foto_principal_id == foto.id:
                obra.foto_principal_tipo = ''
                obra.foto_principal_id = None
                obra.save(update_fields=['foto_principal_tipo', 'foto_principal_id'])
            foto.delete()
            return Response({'mensagem': 'Foto removida com sucesso.'}, status=status.HTTP_204_NO_CONTENT)

        # PATCH: atualiza publico e/ou legenda
        campos_atualizados = []
        if 'publico' in request.data:
            pub_raw = request.data.get('publico')
            if isinstance(pub_raw, str):
                foto.publico = pub_raw.lower() in ['true', '1', 't', 'yes']
            else:
                foto.publico = bool(pub_raw)
            campos_atualizados.append('publico')

        if 'legenda' in request.data:
            foto.legenda = str(request.data.get('legenda') or '')
            campos_atualizados.append('legenda')

        if campos_atualizados:
            foto.save(update_fields=campos_atualizados)

        if not foto.publico and obra.foto_principal_tipo == 'vistoria' and obra.foto_principal_id == foto.id:
            obra.foto_principal_tipo = ''
            obra.foto_principal_id = None
            obra.save(update_fields=['foto_principal_tipo', 'foto_principal_id'])

        serializer = FotoVistoriaSerializer(foto, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='registrar-parecer')
    def registrar_parecer(self, request, pk=None):
        """
        Permite a um engenheiro fiscal vinculado à obra registrar (ou atualizar)
        seu parecer técnico em uma vistoria pré-medição.
        """
        vistoria = self.get_object()
        user = request.user

        if vistoria.tipo != Vistoria.TIPO_PRE_MEDICAO:
            return Response(
                {'erro': 'Pareceres individuais aplicam-se apenas a vistorias do tipo pré-medição.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if vistoria.medicoes_vinculadas.filter(status=Medicao.STATUS_APROVADA).exists():
            return Response(
                {'erro': 'Esta vistoria pré-medição está vinculada a uma medição já aprovada e não pode mais ser modificada.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if user.tipo == 'engenheiro' and hasattr(user, 'engenheiro'):
            if not vistoria.obra.engenheiros.filter(id=user.engenheiro.id).exists():
                raise PermissionDenied('Você não é fiscal vinculado a esta obra para emitir parecer.')
            engenheiro = user.engenheiro
        elif user.tipo == 'proinfra' or user.is_superuser:
            if hasattr(user, 'engenheiro'):
                engenheiro = user.engenheiro
            else:
                from apps.accounts.models import Engenheiro
                engenheiro, _ = Engenheiro.objects.get_or_create(usuario=user, defaults={'siape': 'ADMIN'})
        else:
            raise PermissionDenied('Apenas engenheiros fiscais ou PROINFRA podem emitir parecer.')

        descricao = request.data.get('descricao', '').strip()
        if not descricao:
            return Response({'erro': 'O parecer técnico não pode ficar em branco.'}, status=status.HTTP_400_BAD_REQUEST)

        clima = request.data.get('clima', [])
        if isinstance(clima, str):
            clima = [c.strip() for c in clima.split(',') if c.strip()]

        parecer, created = ParecerVistoria.objects.update_or_create(
            vistoria=vistoria,
            engenheiro=engenheiro,
            defaults={
                'descricao': descricao,
                'clima': clima,
            }
        )

        novo_status = vistoria.atualizar_status_conclusao()

        # Notifica fiscais e empresa quando todos os pareceres são concluídos
        if novo_status == Vistoria.STATUS_CONCLUIDA:
            medicoes_vinc = list(vistoria.medicoes_vinculadas.all().order_by('numero', 'id'))
            if medicoes_vinc:
                nums_label = ', '.join(f"#{m.numero}" for m in medicoes_vinc)
                primeira_med = medicoes_vinc[0]
                for eng in vistoria.obra.engenheiros.select_related('usuario').all():
                    if eng.usuario and eng.id != engenheiro.id:
                        criar_notificacao(
                            destinatario=eng.usuario,
                            tipo='nova_vistoria',
                            titulo=f"Vistoria Pré-Medição Concluída - Medição {nums_label}",
                            mensagem=f"Todos os pareceres da Vistoria #{vistoria.id} foram concluídos. A(s) Medição(ões) {nums_label} está(ão) pronta(s) para aprovação.",
                            link=f"/engenheiro/obras/{vistoria.obra_id}/medicoes/{primeira_med.id}"
                        )
                if vistoria.obra.empresa and vistoria.obra.empresa.usuario:
                    criar_notificacao(
                        destinatario=vistoria.obra.empresa.usuario,
                        tipo='nova_vistoria',
                        titulo=f"Vistoria Pré-Medição Concluída - Obra {vistoria.obra.id_obra}",
                        mensagem=f"Todos os fiscais concluíram seus pareceres na vistoria pré-medição referente à(s) Medição(ões) {nums_label}.",
                        link=f"/empresa/obras/{vistoria.obra_id}/medicoes/{primeira_med.id}"
                    )
            elif vistoria.obra.empresa and vistoria.obra.empresa.usuario:
                criar_notificacao(
                    destinatario=vistoria.obra.empresa.usuario,
                    tipo='nova_vistoria',
                    titulo=f"Vistoria Pré-Medição Concluída - Obra {vistoria.obra.id_obra}",
                    mensagem=f"Todos os fiscais concluíram seus pareceres na vistoria pré-medição #{vistoria.id}.",
                    link=f"/empresa/obras/{vistoria.obra_id}/vistorias"
                )

        if hasattr(vistoria, '_cached_medicoes_vinc'):
            delattr(vistoria, '_cached_medicoes_vinc')
        serializer = self.get_serializer(vistoria)
        return Response({
            'mensagem': 'Parecer registrado com sucesso!',
            'vistoria': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='vincular-medicao')
    def vincular_medicao(self, request, pk=None):
        """
        Engenheiro fiscal vinculado ou PROINFRA vincula (1 ou mais medições) ou desvincula
        uma Medição desta vistoria pré-medição.
        """
        vistoria = self.get_object()
        medicao_id = request.data.get('medicao_id')
        medicoes_ids = request.data.get('medicoes_ids')
        desvincular_raw = request.data.get('desvincular', False)
        desvincular = (
            desvincular_raw.lower() in ['true', '1', 't', 'yes']
            if isinstance(desvincular_raw, str)
            else bool(desvincular_raw)
        )

        if desvincular and medicao_id not in (None, ''):
            try:
                medicao_pk = int(medicao_id)
            except (ValueError, TypeError):
                return Response({'erro': 'Identificador de medição inválido.'}, status=status.HTTP_400_BAD_REQUEST)
            medicao = get_object_or_404(Medicao, pk=medicao_pk)
            if medicao.vistoria_pre_medicao_id != vistoria.id:
                return Response({'erro': 'Esta medição não está vinculada a esta vistoria.'}, status=status.HTTP_400_BAD_REQUEST)
            vincular_vistoria_medicao(medicao, None, request.user)
            mensagem = f'Vínculo com a Medição #{medicao.numero} removido com sucesso.'
        elif medicao_id in (None, '') and not medicoes_ids:
            meds_atuais = list(vistoria.medicoes_vinculadas.all())
            if meds_atuais:
                for med_atual in meds_atuais:
                    vincular_vistoria_medicao(med_atual, None, request.user)
                nums = ', '.join(f"#{m.numero}" for m in meds_atuais)
                mensagem = f'Vínculo com a(s) Medição(ões) {nums} removido com sucesso.'
            else:
                validar_usuario_fiscal_obra(request.user, vistoria.obra)
                mensagem = 'Nenhuma medição estava vinculada a esta vistoria.'
        else:
            ids_alvo = []
            if isinstance(medicoes_ids, list) and medicoes_ids:
                ids_alvo.extend(medicoes_ids)
            if medicao_id not in (None, '') and medicao_id not in ids_alvo:
                ids_alvo.append(medicao_id)

            medicoes_obj = []
            for raw_id in ids_alvo:
                try:
                    medicao_pk = int(raw_id)
                except (ValueError, TypeError):
                    return Response({'erro': 'Identificador de medição inválido.'}, status=status.HTTP_400_BAD_REQUEST)
                medicoes_obj.append(get_object_or_404(Medicao, pk=medicao_pk))

            with transaction.atomic():
                for med in medicoes_obj:
                    vincular_vistoria_medicao(med, vistoria, request.user)

            nums = ', '.join(f"#{m.numero}" for m in medicoes_obj)
            mensagem = f'Vistoria #{vistoria.id} vinculada à(s) Medição(ões) {nums} com sucesso!'

        vistoria.refresh_from_db()
        if hasattr(vistoria, '_cached_medicoes_vinc'):
            delattr(vistoria, '_cached_medicoes_vinc')
        serializer = self.get_serializer(vistoria)
        return Response({
            'mensagem': mensagem,
            'vistoria': serializer.data
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='problemas')
    def problemas(self, request):
        """Lista os problemas urgentes reportados para uma obra."""
        user = request.user
        qs = ProblemaObra.objects.select_related('obra', 'reportado_por').all()

        if user.tipo == 'empresa' and hasattr(user, 'empresa'):
            qs = qs.filter(obra__empresa=user.empresa)

        obra_param = request.query_params.get('obra') or request.query_params.get('obra_id')
        if obra_param:
            if str(obra_param).isdigit():
                qs = qs.filter(obra_id=int(obra_param))
            else:
                qs = qs.filter(obra__id_obra=obra_param)

        serializer = ProblemaObraSerializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='reportar-problema')
    def reportar_problema(self, request):
        """
        Registra um problema urgente na obra e dispara notificação + e-mail imediato
        para a empresa contratada e todos os fiscais cadastrados na obra.
        """
        user = request.user
        obra_id = request.data.get('obra')
        descricao = str(request.data.get('descricao') or '').strip()

        if not obra_id:
            return Response({'erro': 'Informe a obra.'}, status=status.HTTP_400_BAD_REQUEST)
        if not descricao:
            return Response({'erro': 'Descreva o problema ocorrido na obra.'}, status=status.HTTP_400_BAD_REQUEST)

        obra = get_object_or_404(Obra.objects.select_related('empresa__usuario', 'gestor_contrato__usuario').prefetch_related('engenheiros__usuario'), pk=obra_id)
        validar_usuario_fiscal_obra(user, obra)

        problema = ProblemaObra.objects.create(
            obra=obra,
            reportado_por=user,
            descricao=descricao,
        )

        titulo = f"URGENTE: Problema reportado na Obra {obra.id_obra}"
        mensagem = (
            f"Obra: [{obra.id_obra}] {obra.nome or obra.objeto_contratado[:60]}\n"
            f"Reportado por: {user.nome}\n\n"
            f"Relato da ocorrência:\n{descricao}"
        )

        notificados_ids = set()

        # Notifica e envia e-mail para a empresa (e seus e-mails adicionais)
        if obra.empresa and obra.empresa.usuario:
            criar_notificacao(
                destinatario=obra.empresa.usuario,
                tipo='problema_obra',
                titulo=titulo,
                mensagem=mensagem,
                link=f"/empresa/obras/{obra.id}/vistorias",
                enviar_email=True,
            )
            notificados_ids.add(obra.empresa.usuario.id)

        # Notifica e envia e-mail para todos os fiscais vinculados à obra
        fiscais_usuarios = [eng.usuario for eng in obra.engenheiros.all() if eng.usuario and eng.usuario.ativo]
        if obra.gestor_contrato and obra.gestor_contrato.usuario and obra.gestor_contrato.usuario.ativo:
            fiscais_usuarios.append(obra.gestor_contrato.usuario)

        for dest_user in fiscais_usuarios:
            if dest_user.id not in notificados_ids:
                notificados_ids.add(dest_user.id)
                criar_notificacao(
                    destinatario=dest_user,
                    tipo='problema_obra',
                    titulo=titulo,
                    mensagem=mensagem,
                    link=f"/engenheiro/obras/{obra.id}/vistorias",
                    enviar_email=True,
                )

        serializer = ProblemaObraSerializer(problema)
        return Response(
            {
                'mensagem': 'Problema reportado com sucesso! Notificações urgentes enviadas à empresa e aos fiscais da obra.',
                'problema': serializer.data,
                'destinatarios_notificados': len(notificados_ids),
            },
            status=status.HTTP_201_CREATED,
        )
