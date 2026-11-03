import re
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from apps.accounts.models import Engenheiro, Empresa


class MultiLoginBackend(ModelBackend):
    """
    Autentica por SIAPE (engenheiro), CNPJ (empresa) ou username/email (proinfra).
    Suporta inferência automática do tipo ou validação explícita se informado.
    """

    def authenticate(self, request, username=None, password=None, login=None, senha=None, tipo=None, **kwargs):
        user_identifier = login or username or kwargs.get('login') or kwargs.get('username')
        user_password = senha or password or kwargs.get('senha') or kwargs.get('password')

        if not user_identifier or not user_password:
            return None

        user_identifier = str(user_identifier).strip()
        user = None

        if tipo == 'engenheiro':
            try:
                eng = Engenheiro.objects.select_related('usuario').get(siape=user_identifier)
                user = eng.usuario
            except Engenheiro.DoesNotExist:
                return None
        elif tipo == 'empresa':
            digits_clean = re.sub(r'\D', '', user_identifier)
            Usuario = get_user_model()
            if len(digits_clean) == 14:
                try:
                    emp = Empresa.objects.select_related('usuario').get(cnpj=digits_clean)
                    user = emp.usuario
                except Empresa.DoesNotExist:
                    return None
            elif len(digits_clean) == 11:
                try:
                    user = Usuario.objects.get(cpf=digits_clean, tipo='empresa')
                except Usuario.DoesNotExist:
                    return None
            else:
                return None
        elif tipo == 'proinfra':
            Usuario = get_user_model()
            try:
                user = Usuario.objects.get(username__iexact=user_identifier, tipo='proinfra')
            except Usuario.DoesNotExist:
                try:
                    user = Usuario.objects.get(email__iexact=user_identifier, tipo='proinfra')
                except Usuario.DoesNotExist:
                    return None
        else:
            # Inferir tipo de usuário automaticamente
            Usuario = get_user_model()
            digits_clean = re.sub(r'\D', '', user_identifier)

            # 1. Tentar Empresa se for CNPJ (14 dígitos)
            if len(digits_clean) == 14:
                try:
                    emp = Empresa.objects.select_related('usuario').get(cnpj=digits_clean)
                    user = emp.usuario
                except Empresa.DoesNotExist:
                    pass

            # 2. Tentar membro da Empresa por CPF (11 dígitos)
            if not user and len(digits_clean) == 11:
                try:
                    user = Usuario.objects.get(cpf=digits_clean, tipo='empresa')
                except Usuario.DoesNotExist:
                    pass

            # 2. Tentar Engenheiro por SIAPE
            if not user:
                try:
                    eng = Engenheiro.objects.select_related('usuario').get(siape=user_identifier)
                    user = eng.usuario
                except Engenheiro.DoesNotExist:
                    pass

            # 3. Tentar por username
            if not user:
                try:
                    user = Usuario.objects.get(username__iexact=user_identifier)
                except Usuario.DoesNotExist:
                    # 4. Tentar por e-mail
                    try:
                        user = Usuario.objects.get(email__iexact=user_identifier)
                    except Usuario.DoesNotExist:
                        return None

        if user and user.check_password(user_password) and self.user_can_authenticate(user):
            return user

        return None

    def user_can_authenticate(self, user):
        is_active = getattr(user, 'is_active', None)
        return is_active or is_active is None
