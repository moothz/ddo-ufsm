import io
from PIL import Image
from django.conf import settings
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
        self.assertEqual(res_pub.data['sistema_nome'], getattr(settings, 'SISTEMA_NOME', 'Controle de Obras'))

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

    def test_notif_somente_obras_vinculadas(self):
        """Usuário fiscal/PROINFRA com notif_somente_obras_vinculadas só recebe e vê notificações das obras em que é fiscal."""
        from datetime import timedelta
        from django.utils import timezone
        from apps.accounts.models import Engenheiro
        from apps.obras.models import Obra
        from apps.notificacoes.models import Notificacao
        from apps.notificacoes.services import criar_notificacao
        from apps.notificacoes.tasks import verificar_diarios_atrasados

        eng_proinfra = Engenheiro.objects.create(
            usuario=self.proinfra,
            siape='9998887',
            cargo='Engenheiro Civil',
        )
        data_antiga = timezone.now().date() - timedelta(days=15)

        obra_vinculada = Obra.objects.create(
            id_obra='101/2026',
            nome='Obra Vinculada',
            objeto_contratado='Reforma bloco A',
            empresa=self.empresa,
            quantidade=100,
            valor_contrato=10000,
            status=Obra.STATUS_ATIVA,
            data_inicio=data_antiga,
            limiar_alerta_dias=5,
        )
        obra_vinculada.engenheiros.add(eng_proinfra)

        obra_alheia = Obra.objects.create(
            id_obra='102/2026',
            nome='Obra Alheia',
            objeto_contratado='Reforma bloco B',
            empresa=self.empresa,
            quantidade=100,
            valor_contrato=10000,
            status=Obra.STATUS_ATIVA,
            data_inicio=data_antiga,
            limiar_alerta_dias=5,
        )

        # Ativa preferência via endpoint /api/auth/me/
        self.client.force_authenticate(user=self.proinfra)
        res_me = self.client.patch(
            '/api/auth/me/',
            {'notif_somente_obras_vinculadas': True},
            format='json',
        )
        self.assertEqual(res_me.status_code, status.HTTP_200_OK)
        self.proinfra.refresh_from_db()
        self.assertTrue(self.proinfra.notif_somente_obras_vinculadas)

        # criar_notificacao para obra alheia deve ser ignorada
        n_alheia = criar_notificacao(
            destinatario=self.proinfra,
            tipo='novo_diario',
            titulo='Diário obra alheia',
            mensagem='Teste',
            link=f'/admin/obras/{obra_alheia.id}/diarios',
            enviar_email=False,
            obra=obra_alheia,
        )
        self.assertIsNone(n_alheia)

        # verificar_diarios_atrasados deve notificar apenas a obra vinculada (sem duplicidade)
        verificar_diarios_atrasados()
        notifs_proinfra = Notificacao.objects.filter(destinatario=self.proinfra)
        self.assertEqual(notifs_proinfra.count(), 1)
        self.assertEqual(notifs_proinfra.first().obra_id, obra_vinculada.id)

        # Cria notificação antiga de obra alheia diretamente no banco e confirma filtro na listagem/contador
        Notificacao.objects.create(
            destinatario=self.proinfra,
            obra=obra_alheia,
            tipo='alerta_diario',
            titulo='Antiga obra alheia',
            mensagem='Mensagem antiga',
            link=f'/admin/obras/{obra_alheia.id}/diarios',
        )
        res_list = self.client.get('/api/v1/notificacoes/')
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        itens = res_list.data.get('results', res_list.data)
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]['obra'], obra_vinculada.id)

        res_cnt = self.client.get('/api/v1/notificacoes/contador/')
        self.assertEqual(res_cnt.status_code, status.HTTP_200_OK)
        self.assertEqual(res_cnt.data['total_nao_lidas'], 1)

        # Desativando a preferência, ambas aparecem
        self.client.patch('/api/auth/me/', {'notif_somente_obras_vinculadas': False}, format='json')
        res_cnt_all = self.client.get('/api/v1/notificacoes/contador/')
        self.assertEqual(res_cnt_all.data['total_nao_lidas'], 2)
