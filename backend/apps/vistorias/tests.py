from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import Empresa, Engenheiro
from apps.obras.models import Obra
from apps.vistorias.models import FotoVistoria, Vistoria

Usuario = get_user_model()


class VistoriaFotosPrivacidadeTests(APITestCase):
    def setUp(self):
        self.client = APIClient()

        self.eng_user = Usuario.objects.create_user(
            username='5551111',
            password='Password123!',
            nome='Fiscal Vistoria',
            tipo='engenheiro',
        )
        self.engenheiro = Engenheiro.objects.create(usuario=self.eng_user, siape='5551111')

        self.eng_outro_user = Usuario.objects.create_user(
            username='5552222',
            password='Password123!',
            nome='Fiscal Outro',
            tipo='engenheiro',
        )
        self.eng_outro = Engenheiro.objects.create(usuario=self.eng_outro_user, siape='5552222')

        self.emp_user = Usuario.objects.create_user(
            username='33444555000166',
            password='Password123!',
            nome='Empresa Vistoria',
            tipo='empresa',
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user,
            cnpj='33444555000166',
            razao_social='Empresa Vistoria LTDA',
        )

        self.obra = Obra.objects.create(
            nome='Obra Vistoria Teste',
            numero_contrato='020/2026',
            numero_processo='23081.0020/2026',
            objeto_contratado='Construção civil',
            endereco='Campus Camobi',
            area_total=Decimal('400.00'),
            valor_contrato=Decimal('250000.00'),
            empresa=self.empresa,
            visibilidade_tabs={'dashboard': True, 'galeria': True},
        )
        self.obra.engenheiros.add(self.engenheiro)

        self.vistoria = Vistoria.objects.create(
            obra=self.obra,
            engenheiro=self.engenheiro,
            tipo=Vistoria.TIPO_ORDINARIA,
            descricao='Vistoria de campo inicial para testes.',
        )

    def test_foto_vistoria_privada_por_padrao_e_alternancia_pelo_fiscal(self):
        # 1. Upload sem especificar 'publico' -> deve iniciar como privada (False)
        self.client.force_authenticate(user=self.eng_user)
        img = SimpleUploadedFile('foto_obra.jpg', b'\xff\xd8\xff\xe0fakejpeg', content_type='image/jpeg')
        res_upload = self.client.post(
            f'/api/v1/vistorias/{self.vistoria.id}/fotos/',
            {'arquivo': img, 'legenda': 'Fachada norte'},
            format='multipart',
        )
        self.assertEqual(res_upload.status_code, status.HTTP_201_CREATED)
        self.assertFalse(res_upload.data['publico'])
        foto_id = res_upload.data['id']

        foto = FotoVistoria.objects.get(id=foto_id)
        self.assertFalse(foto.publico)

        # 2. Foto privada não aparece no endpoint público
        self.client.logout()
        res_pub1 = self.client.get(f'/api/v1/publico/obras/{self.obra.id}/fotos/')
        self.assertEqual(res_pub1.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_pub1.data), 0)

        # 3. Empresa e fiscal não vinculado não podem alterar visibilidade
        self.client.force_authenticate(user=self.emp_user)
        res_emp = self.client.patch(f'/api/v1/vistorias/fotos/{foto_id}/', {'publico': True}, format='json')
        self.assertEqual(res_emp.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.eng_outro_user)
        res_outro = self.client.patch(f'/api/v1/vistorias/fotos/{foto_id}/', {'publico': True}, format='json')
        self.assertEqual(res_outro.status_code, status.HTTP_403_FORBIDDEN)

        # 4. Fiscal vinculado altera para pública
        self.client.force_authenticate(user=self.eng_user)
        res_pub_on = self.client.patch(f'/api/v1/vistorias/fotos/{foto_id}/', {'publico': True}, format='json')
        self.assertEqual(res_pub_on.status_code, status.HTTP_200_OK)
        self.assertTrue(res_pub_on.data['publico'])

        # 5. Agora aparece na galeria pública
        self.client.logout()
        res_pub2 = self.client.get(f'/api/v1/publico/obras/{self.obra.id}/fotos/')
        self.assertEqual(res_pub2.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_pub2.data), 1)

    def test_reportar_problema_obra_envia_notificacoes_e_emails(self):
        from unittest.mock import patch
        from django.core import mail
        from django.test import override_settings
        from apps.notificacoes.models import Notificacao
        from apps.notificacoes.tasks import enviar_email_notificacao

        self.eng_user.email = 'fiscal1@ufsm.br'
        self.eng_user.save()
        self.emp_user.email = 'empresa@obra.com'
        self.emp_user.save()
        self.empresa.emails_adicionais = ['eng@obra.com']
        self.empresa.save()

        # Segundo fiscal vinculado à obra
        eng2_user = Usuario.objects.create_user(
            username='5553333',
            password='Password123!',
            email='fiscal2@ufsm.br',
            nome='Fiscal Dois',
            tipo='engenheiro',
        )
        eng2 = Engenheiro.objects.create(usuario=eng2_user, siape='5553333')
        self.obra.engenheiros.add(eng2)

        # Empresa e fiscal não vinculado não podem reportar problema nesta endpoint
        self.client.force_authenticate(user=self.emp_user)
        res_emp = self.client.post('/api/v1/vistorias/reportar-problema/', {
            'obra': self.obra.id,
            'descricao': 'Tentativa empresa',
        }, format='json')
        self.assertEqual(res_emp.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.eng_outro_user)
        res_outro = self.client.post('/api/v1/vistorias/reportar-problema/', {
            'obra': self.obra.id,
            'descricao': 'Tentativa não vinculado',
        }, format='json')
        self.assertEqual(res_outro.status_code, status.HTTP_403_FORBIDDEN)

        # Fiscal vinculado reporta problema urgente e dispara e-mails para empresa + fiscais
        self.client.force_authenticate(user=self.eng_user)
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'):
            mail.outbox.clear()
            with patch(
                'apps.notificacoes.services.enviar_email_notificacao.delay',
                side_effect=lambda *args, **kwargs: enviar_email_notificacao(*args, **kwargs),
            ):
                res_ok = self.client.post('/api/v1/vistorias/reportar-problema/', {
                    'obra': self.obra.id,
                    'descricao': 'Infiltração grave detectada na laje de cobertura.',
                }, format='json')

        self.assertEqual(res_ok.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_ok.data['destinatarios_notificados'], 3)
        self.assertEqual(Notificacao.objects.filter(tipo='problema_obra').count(), 3)

        todos_destinatarios_email = [addr for m in mail.outbox for addr in m.to]
        self.assertIn('empresa@obra.com', todos_destinatarios_email)
        self.assertIn('eng@obra.com', todos_destinatarios_email)
        self.assertIn('fiscal1@ufsm.br', todos_destinatarios_email)
        self.assertIn('fiscal2@ufsm.br', todos_destinatarios_email)

        # Empresa vinculada pode listar os problemas reportados da sua obra
        self.client.force_authenticate(user=self.emp_user)
        res_list = self.client.get(f'/api/v1/vistorias/problemas/?obra={self.obra.id}')
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_list.data), 1)
        self.assertIn('Infiltração grave', res_list.data[0]['descricao'])

