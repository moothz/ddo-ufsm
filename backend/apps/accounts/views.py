from django.db import transaction
from rest_framework import viewsets, permissions, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Engenheiro, Empresa, Usuario
from .serializers import (
    UsuarioSerializer,
    UsuarioMeUpdateSerializer,
    CustomTokenObtainPairSerializer,
    LogoutSerializer,
    EngenheiroSerializer,
    EmpresaSerializer,
    EmpresaMembroSerializer,
)
from .permissions import IsProinfra


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Endpoint customizado para login com suporte a SIAPE, CNPJ ou Usuário PROINFRA.
    """
    serializer_class = CustomTokenObtainPairSerializer


class LogoutView(APIView):
    """
    Endpoint para logout e blacklist do refresh token JWT.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Logout realizado com sucesso.'}, status=status.HTTP_200_OK)


class MeView(APIView):
    """
    Endpoint para obter e atualizar os dados e preferências do usuário autenticado.
    """
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request, *args, **kwargs):
        serializer = UsuarioSerializer(request.user, context={'request': request})
        return Response(serializer.data)

    def patch(self, request, *args, **kwargs):
        serializer = UsuarioMeUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UsuarioSerializer(request.user, context={'request': request}).data)


from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import PermissionDenied


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 1000

    def paginate_queryset(self, queryset, request, view=None):
        if request.query_params.get('sem_paginacao') == 'true' or request.query_params.get('todos') == 'true':
            return None
        return super().paginate_queryset(queryset, request, view)


class EngenheiroViewSet(viewsets.ModelViewSet):
    """
    CRUD de Fiscais / Engenheiros gerenciado exclusivamente por administradores PROINFRA.
    """
    queryset = Engenheiro.objects.select_related('usuario').all()
    serializer_class = EngenheiroSerializer
    permission_classes = [permissions.IsAuthenticated, IsProinfra]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['siape', 'usuario__nome', 'usuario__email', 'cargo']
    ordering_fields = ['siape', 'usuario__nome', 'criado_em']

    @action(detail=True, methods=['post'], url_path='impersonate')
    def impersonate(self, request, pk=None):
        """
        Permite a administradores PROINFRA logar como o Engenheiro Fiscal para testes/auditoria.
        Retorna tokens JWT válidos para o usuário do engenheiro.
        """
        engenheiro = self.get_object()
        usuario = engenheiro.usuario

        refresh = RefreshToken.for_user(usuario)
        refresh['tipo'] = usuario.tipo
        refresh['nome'] = usuario.nome
        refresh['siape'] = engenheiro.siape

        user_data = UsuarioSerializer(usuario, context={'request': request}).data

        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': user_data,
            'mensagem': f'Acesso assumido como {usuario.nome} ({engenheiro.siape}).'
        })

    @action(detail=True, methods=['post'], url_path='toggle-ativo')
    def toggle_ativo(self, request, pk=None):
        engenheiro = self.get_object()
        usuario = engenheiro.usuario
        usuario.ativo = not usuario.ativo
        usuario.save(update_fields=['ativo'])
        return Response({
            'id': engenheiro.id,
            'siape': engenheiro.siape,
            'nome': usuario.nome,
            'ativo': usuario.ativo,
            'mensagem': f'Fiscal {"ativado" if usuario.ativo else "desativado"} com sucesso.'
        })

    @transaction.atomic
    def perform_destroy(self, instance):
        usuario = instance.usuario
        instance.delete()
        if usuario:
            usuario.delete()


class EmpresaViewSet(viewsets.ModelViewSet):
    """
    CRUD de Empresas gerenciado exclusivamente por administradores PROINFRA.
    """
    queryset = Empresa.objects.select_related('usuario').all()
    serializer_class = EmpresaSerializer
    permission_classes = [permissions.IsAuthenticated, IsProinfra]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['cnpj', 'razao_social', 'usuario__nome', 'usuario__email']
    ordering_fields = ['cnpj', 'razao_social', 'usuario__nome', 'criado_em']

    @action(detail=True, methods=['post'], url_path='impersonate')
    def impersonate(self, request, pk=None):
        """
        Permite a administradores PROINFRA logar como a Empresa para testes/auditoria.
        Retorna tokens JWT válidos para o usuário da empresa.
        """
        empresa = self.get_object()
        usuario = empresa.usuario

        refresh = RefreshToken.for_user(usuario)
        refresh['tipo'] = usuario.tipo
        refresh['nome'] = usuario.nome
        refresh['cnpj'] = empresa.cnpj

        user_data = UsuarioSerializer(usuario, context={'request': request}).data

        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': user_data,
            'mensagem': f'Acesso assumido como {empresa.razao_social} ({empresa.cnpj}).'
        })

    @action(detail=True, methods=['post'], url_path='toggle-ativo')
    def toggle_ativo(self, request, pk=None):
        empresa = self.get_object()
        usuario = empresa.usuario
        usuario.ativo = not usuario.ativo
        usuario.save(update_fields=['ativo'])
        return Response({
            'id': empresa.id,
            'cnpj': empresa.cnpj,
            'nome': usuario.nome,
            'ativo': usuario.ativo,
            'mensagem': f'Empresa {"ativada" if usuario.ativo else "desativada"} com sucesso.'
        })

    @transaction.atomic
    def perform_destroy(self, instance):
        usuario = instance.usuario
        instance.delete()
        if usuario:
            usuario.delete()


class EmpresaMembroViewSet(viewsets.ModelViewSet):
    """
    Gerenciamento de membros da equipe da Empresa contratada (acesso por CPF).
    """
    serializer_class = EmpresaMembroSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        user = self.request.user
        if user.tipo == 'proinfra':
            empresa_id = self.request.query_params.get('empresa_id')
            if empresa_id:
                return Usuario.objects.filter(empresa_vinculada_id=empresa_id, tipo='empresa')
            return Usuario.objects.filter(empresa_vinculada__isnull=False, tipo='empresa')
        if hasattr(user, 'empresa') and user.empresa:
            return Usuario.objects.filter(empresa_vinculada=user.empresa, tipo='empresa')
        return Usuario.objects.none()

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        user = self.request.user
        if hasattr(user, 'empresa'):
            ctx['empresa'] = user.empresa
        return ctx

    def perform_create(self, serializer):
        user = self.request.user
        if not hasattr(user, 'empresa') or not user.empresa:
            raise PermissionDenied('Apenas usuários vinculados a empresas podem cadastrar membros.')
        serializer.save(empresa_vinculada=user.empresa)

    def perform_destroy(self, instance):
        user = self.request.user
        if user.tipo != 'proinfra':
            if not hasattr(user, 'empresa') or instance.empresa_vinculada_id != user.empresa.id:
                raise PermissionDenied('Você não tem permissão para excluir este usuário.')
        instance.delete()
