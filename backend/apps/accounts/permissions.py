from rest_framework.permissions import BasePermission


class IsProinfra(BasePermission):
    """
    Permite acesso apenas a usuários administradores do PROINFRA (superadmin).
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.tipo == 'proinfra' or request.user.is_superuser)
        )


class IsEngenheiro(BasePermission):
    """
    Permite acesso a usuários do tipo Engenheiro.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.tipo == 'engenheiro'
        )


class IsEmpresa(BasePermission):
    """
    Permite acesso a usuários do tipo Empresa.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.tipo == 'empresa'
        )


class IsEngenheiroVinculado(BasePermission):
    """
    Permite acesso se o usuário for PROINFRA ou um Engenheiro vinculado à Obra do objeto.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.tipo in ['proinfra', 'engenheiro']
        )

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.tipo == 'proinfra' or request.user.is_superuser:
            return True

        if request.user.tipo != 'engenheiro' or not hasattr(request.user, 'engenheiro'):
            return False

        # Verifica se o objeto é uma Obra ou possui FK para Obra
        obra = obj if hasattr(obj, 'engenheiros') else getattr(obj, 'obra', None)
        if obra and hasattr(obra, 'engenheiros'):
            return obra.engenheiros.filter(id=request.user.engenheiro.id).exists()

        return False


class IsEmpresaVinculada(BasePermission):
    """
    Permite acesso se o usuário for PROINFRA ou a Empresa vinculada à Obra do objeto.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.tipo in ['proinfra', 'empresa']
        )

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.tipo == 'proinfra' or request.user.is_superuser:
            return True

        if request.user.tipo != 'empresa' or not hasattr(request.user, 'empresa'):
            return False

        # Verifica se o objeto é uma Obra ou possui FK para Obra/Empresa
        if hasattr(obj, 'empresa'):
            return obj.empresa == request.user.empresa
        obra = getattr(obj, 'obra', None)
        if obra and hasattr(obra, 'empresa'):
            return obra.empresa == request.user.empresa

        return False
