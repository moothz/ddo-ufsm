import io
from PIL import Image
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import Empresa
from apps.notificacoes.models import ConfiguracaoSistema
from apps.notificacoes.tasks import enviar_email_notificacao, enviar_email_boas_vindas_empresa
from apps.relatorios.utils import obter_logo_instituicao_base64

Usuario = get_user_model()


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class NotificacoesMultiEmailTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.proinfra = Usuario.objects.create_superuser(
            username='admin_notif',
            password='AdminPassword123!',
            email='admin_notif@ufsm.br',
            nome='Admin Notif',
        )
        self.emp_user = Usuario.objects.create_user(
            username='55666777000188',
            password='EmpPassword123!',
            email='contato@construtora.com',
            nome='Construtora Multi',
            tipo='empresa',
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user,
            cnpj='55666777000188',
            razao_social='Construtora Multi LTDA',
            emails_adicionais=['obras@construtora.com', 'contato@construtora.com', 'diretoria@construtora.com'],
        )

    def test_enviar_email_notificacao_para_todos_emails_empresa(self):
        mail.outbox.clear()
        enviar_email_notificacao(
            self.emp_user.id,
            'Medição Aprovada',
            'notificacoes/emails/medicao_aprovada.html',
            {'titulo': 'Medição Aprovada', 'mensagem': 'Sua medição foi aprovada.', 'link': '/empresa/obras'},
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].to,
            ['contato@construtora.com', 'obras@construtora.com', 'diretoria@construtora.com'],
        )

    def test_enviar_email_boas_vindas_multi_emails(self):
        mail.outbox.clear()
        enviar_email_boas_vindas_empresa(self.empresa.id, 'Senha123!')
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].to,
            ['contato@construtora.com', 'obras@construtora.com', 'diretoria@construtora.com'],
        )

    def test_proinfra_pode_testar_envio_email(self):
        mail.outbox.clear()
        self.client.force_authenticate(user=self.proinfra)
        res = self.client.post('/api/v1/configuracoes/testar-email/', {'email': 'teste@ufsm.br'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['teste@ufsm.br'])

    def test_configuracao_respostas_rapidas_diario_padrao_e_personalizacao(self):
        self.client.force_authenticate(user=self.proinfra)

        # Padrão inicial deve ser ['De Acordo']
        res_get = self.client.get('/api/v1/configuracoes/')
        self.assertEqual(res_get.status_code, status.HTTP_200_OK)
        self.assertEqual(res_get.data['respostas_rapidas_diario'], ['De Acordo'])

        # PROINFRA personaliza botões (deduplica e remove espaços extras)
        res_patch = self.client.patch('/api/v1/configuracoes/', {
            'respostas_rapidas_diario': ['  De Acordo  ', 'Ciente', 'de acordo', 'Favor anexar fotos'],
        }, format='json')
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(
            res_patch.data['respostas_rapidas_diario'],
            ['De Acordo', 'Ciente', 'Favor anexar fotos'],
        )

        # Empresa não pode alterar nem ler configurações gerais
        self.client.force_authenticate(user=self.emp_user)
        res_emp = self.client.get('/api/v1/configuracoes/')
        self.assertEqual(res_emp.status_code, status.HTTP_403_FORBIDDEN)

    def test_identidade_publica_e_edicao_logo_institucional(self):
        # Endpoint público acessível sem autenticação
        res_pub = self.client.get('/api/v1/publico/identidade/')
        self.assertEqual(res_pub.status_code, status.HTTP_200_OK)
        self.assertIn('instituicao_nome', res_pub.data)
        self.assertIn('cor_primaria', res_pub.data)

        # Admin atualiza identidade + logo via multipart
        buf = io.BytesIO()
        Image.new('RGB', (120, 60), (10, 90, 60)).save(buf, format='PNG')
        buf.seek(0)
        logo_file = SimpleUploadedFile('brasao_teste.png', buf.read(), content_type='image/png')

        self.client.force_authenticate(user=self.proinfra)
        res_patch = self.client.patch(
            '/api/v1/configuracoes/',
            {
                'instituicao_nome': 'Universidade Federal de Exemplo',
                'instituicao_sigla': 'UFEX',
                'orgao_nome': 'Pró-Reitoria de Obras',
                'orgao_sigla': 'PROOBRAS',
                'setor_nome': 'Divisão de Fiscalização',
                'campus_padrao': 'Campus Central',
                'cor_primaria': '#1a5e3a',
                'respostas_rapidas_diario': '["De Acordo", "Ciente"]',
                'logo': logo_file,
            },
            format='multipart',
        )
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_patch.data['instituicao_sigla'], 'UFEX')
        self.assertEqual(res_patch.data['cor_primaria'], '#1a5e3a')
        self.assertIsNotNone(res_patch.data['logo_url'])
        self.assertEqual(res_patch.data['respostas_rapidas_diario'], ['De Acordo', 'Ciente'])

        # Verifica logo em PDF (base64 a partir da logo cadastrada)
        config = ConfiguracaoSistema.get_solo()
        self.assertTrue(obter_logo_instituicao_base64(config).startswith('data:image/'))

        # E-mail usa nova identidade no assunto e corpo
        mail.outbox.clear()
        enviar_email_boas_vindas_empresa(self.empresa.id, 'Senha123!')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('[DDO PROOBRAS UFEX]', mail.outbox[0].subject)
        self.assertIn('Universidade Federal de Exemplo', mail.outbox[0].body)

        # Remoção da logo faz fallback para vazio (monograma) quando instituição != UFSM
        res_rem = self.client.patch(
            '/api/v1/configuracoes/',
            {'remover_logo': 'true'},
            format='multipart',
        )
        self.assertEqual(res_rem.status_code, status.HTTP_200_OK)
        self.assertIsNone(res_rem.data['logo_url'])
        config.refresh_from_db()
        self.assertEqual(obter_logo_instituicao_base64(config), '')

        # Cor inválida deve retornar 400
        res_bad = self.client.patch('/api/v1/configuracoes/', {'cor_primaria': 'azul'}, format='json')
        self.assertEqual(res_bad.status_code, status.HTTP_400_BAD_REQUEST)
