from django.db import IntegrityError
from django.db.models.deletion import ProtectedError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """
    Handler global de exceções do Django REST Framework.
    Trata erros de banco como ProtectedError e IntegrityError, convertendo respostas
    500 HTML em respostas 400 Bad Request JSON claras.
    """
    response = exception_handler(exc, context)

    if response is None:
        if isinstance(exc, ProtectedError):
            return Response(
                {
                    'detail': 'Não é possível excluir este registro porque existem outros dados vinculados a ele.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if isinstance(exc, IntegrityError):
            err_str = str(exc)
            if 'accounts_usuario_username_key' in err_str:
                detail = 'Já existe um usuário cadastrado com este identificador (CNPJ/SIAPE/username).'
            elif 'accounts_usuario_email_key' in err_str:
                detail = 'Já existe um usuário cadastrado com este e-mail.'
            elif 'accounts_empresa_cnpj_key' in err_str:
                detail = 'Já existe uma empresa cadastrada com este CNPJ.'
            elif 'accounts_engenheiro_siape_key' in err_str:
                detail = 'Já existe um fiscal/engenheiro cadastrado com este SIAPE.'
            else:
                detail = 'Erro de integridade no banco de dados. Um registro com esses dados já existe ou está em conflito.'

            return Response(
                {'detail': detail},
                status=status.HTTP_400_BAD_REQUEST
            )

    return response
