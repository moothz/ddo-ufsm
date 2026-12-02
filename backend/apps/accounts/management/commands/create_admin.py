from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from decouple import config

Usuario = get_user_model()


class Command(BaseCommand):
    help = 'Cria ou atualiza o superusuário administrador inicial com base nas variáveis do .env'

    def handle(self, *args, **options):
        orgao_sigla = config('ORGAO_SIGLA', default='PROINFRA').strip() or 'PROINFRA'
        username = config('ADMIN_USERNAME', default='proinfra').strip() or 'proinfra'
        password = config('ADMIN_PASSWORD', default='changeme123')
        email = config('ADMIN_EMAIL', default='admin@instituicao.gov.br').strip()
        nome = config('ADMIN_NAME', default=f'Administrador {orgao_sigla}').strip() or f'Administrador {orgao_sigla}'

        user, created = Usuario.objects.get_or_create(
            username=username,
            defaults={
                'email': email,
                'nome': nome,
                'tipo': 'proinfra',
                'is_staff': True,
                'is_superuser': True,
                'ativo': True,
            }
        )

        user.set_password(password)
        user.tipo = 'proinfra'
        user.is_staff = True
        user.is_superuser = True
        user.ativo = True
        if email:
            user.email = email
        if nome:
            user.nome = nome
        user.save()

        # Garante que a configuração inicial do sistema exista com os defaults do .env
        try:
            from apps.notificacoes.models import ConfiguracaoSistema
            ConfiguracaoSistema.get_solo()
        except Exception:
            pass

        if created:
            self.stdout.write(self.style.SUCCESS(f'Superusuário "{username}" ({nome}) criado com sucesso!'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Superusuário "{username}" ({nome}) atualizado com sucesso!'))
