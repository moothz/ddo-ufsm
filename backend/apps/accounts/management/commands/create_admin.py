from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from decouple import config

Usuario = get_user_model()


class Command(BaseCommand):
    help = 'Cria o superusuário administrador PROINFRA com base nas variáveis do .env'

    def handle(self, *args, **options):
        username = config('ADMIN_USERNAME', default='admin')
        password = config('ADMIN_PASSWORD', default='admin123')
        email = config('ADMIN_EMAIL', default='admin@ufsm.br')
        nome = 'Administrador PROINFRA'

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
        if not user.email and email:
            user.email = email
        if not user.nome:
            user.nome = nome
        user.save()

        if created:
            self.stdout.write(self.style.SUCCESS(f'Superusuário PROINFRA "{username}" criado com sucesso!'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Superusuário PROINFRA "{username}" atualizado com sucesso!'))
