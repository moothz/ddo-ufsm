from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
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

    def get(self, request, *args, **kwargs):
        serializer = UsuarioSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request, *args, **kwargs):
        serializer = UsuarioMeUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UsuarioSerializer(request.user).data)


class EngenheiroViewSet(viewsets.ModelViewSet):
    """
    CRUD de Engenheiros gerenciado exclusivamente por administradores PROINFRA.
    """
    queryset = Engenheiro.objects.select_related('usuario').all()
    serializer_class = EngenheiroSerializer
    permission_classes = [permissions.IsAuthenticated, IsProinfra]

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
            'mensagem': f'Engenheiro {"ativado" if usuario.ativo else "desativado"} com sucesso.'
        })


class EmpresaViewSet(viewsets.ModelViewSet):
    """
    CRUD de Empresas gerenciado exclusivamente por administradores PROINFRA.
    """
    queryset = Empresa.objects.select_related('usuario').all()
    serializer_class = EmpresaSerializer
    permission_classes = [permissions.IsAuthenticated, IsProinfra]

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
