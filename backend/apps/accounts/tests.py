from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from apps.accounts.models import Engenheiro, Empresa
from apps.accounts.backends import MultiLoginBackend

Usuario = get_user_model()


class AccountsModelTests(TestCase):
    def setUp(self):
        self.proinfra_user = Usuario.objects.create_superuser(
            username='admin_test',
            password='Password123!',
            email='admin@ufsm.br',
            nome='Admin Teste'
        )

    def test_create_engenheiro(self):
        eng_user = Usuario.objects.create_user(
            username='1234567',
            password='EngPassword123!',
            email='eng@ufsm.br',
            nome='Engenheiro Teste',
            tipo='engenheiro'
        )
        engenheiro = Engenheiro.objects.create(
            usuario=eng_user,
            siape='1234567'
        )
        self.assertEqual(engenheiro.siape, '1234567')
        self.assertEqual(engenheiro.usuario.nome, 'Engenheiro Teste')
        self.assertEqual(str(engenheiro), 'Engenheiro Teste - SIAPE: 1234567')

    def test_create_empresa(self):
        emp_user = Usuario.objects.create_user(
            username='12345678000199',
            password='EmpPassword123!',
            email='emp@construtora.com',
            nome='Construtora Teste',
            tipo='empresa'
        )
        empresa = Empresa.objects.create(
            usuario=emp_user,
            cnpj='12345678000199',
            razao_social='Construtora Teste LTDA'
        )
        self.assertEqual(empresa.cnpj, '12345678000199')
        self.assertEqual(str(empresa), 'Construtora Teste LTDA - CNPJ: 12345678000199')


class MultiLoginBackendTests(TestCase):
    def setUp(self):
        self.backend = MultiLoginBackend()

        self.proinfra = Usuario.objects.create_superuser(
            username='proinfra_user',
            password='AdminPassword123!',
            email='proinfra@ufsm.br',
            nome='PROINFRA User'
        )

        self.eng_user = Usuario.objects.create_user(
            username='9876543',
            password='EngPassword123!',
            email='eng@ufsm.br',
            nome='Engenheiro Silva',
            tipo='engenheiro'
        )
        self.engenheiro = Engenheiro.objects.create(
            usuario=self.eng_user,
            siape='9876543'
        )

        self.emp_user = Usuario.objects.create_user(
            username='11222333000144',
            password='EmpPassword123!',
            email='contato@empresa.com',
            nome='Empresa Beta',
            tipo='empresa'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user,
            cnpj='11222333000144',
            razao_social='Empresa Beta LTDA'
        )

    def test_auth_proinfra(self):
        user = self.backend.authenticate(None, login='proinfra_user', senha='AdminPassword123!')
        self.assertIsNotNone(user)
        self.assertEqual(user.username, 'proinfra_user')

        user_email = self.backend.authenticate(None, login='proinfra@ufsm.br', senha='AdminPassword123!')
        self.assertIsNotNone(user_email)
        self.assertEqual(user_email.username, 'proinfra_user')

    def test_auth_engenheiro(self):
        user = self.backend.authenticate(None, login='9876543', senha='EngPassword123!', tipo='engenheiro')
        self.assertIsNotNone(user)
        self.assertEqual(user.nome, 'Engenheiro Silva')

    def test_auth_empresa(self):
        # Teste com CNPJ formatado
        user = self.backend.authenticate(None, login='11.222.333/0001-44', senha='EmpPassword123!', tipo='empresa')
        self.assertIsNotNone(user)
        self.assertEqual(user.nome, 'Empresa Beta')

        # Teste com CNPJ sem formatação e sem tipo
        user_auto = self.backend.authenticate(None, login='11222333000144', senha='EmpPassword123!')
        self.assertIsNotNone(user_auto)
        self.assertEqual(user_auto.nome, 'Empresa Beta')

    def test_auth_invalid_password(self):
        user = self.backend.authenticate(None, login='9876543', senha='wrongpassword')
        self.assertIsNone(user)

    def test_auth_inactive_user(self):
        self.eng_user.ativo = False
        self.eng_user.save()
        user = self.backend.authenticate(None, login='9876543', senha='EngPassword123!')
        self.assertIsNone(user)


class AuthAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()

        self.proinfra = Usuario.objects.create_superuser(
            username='admin_api',
            password='AdminPassword123!',
            email='admin_api@ufsm.br',
            nome='Admin API'
        )

        self.eng_user = Usuario.objects.create_user(
            username='7778889',
            password='EngPassword123!',
            email='eng_api@ufsm.br',
            nome='Engenheiro API',
            tipo='engenheiro'
        )
        self.engenheiro = Engenheiro.objects.create(
            usuario=self.eng_user,
            siape='7778889'
        )

    def test_login_success(self):
        response = self.client.post('/api/auth/login/', {
            'login': 'admin_api',
            'senha': 'AdminPassword123!',
            'tipo': 'proinfra'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['tipo'], 'proinfra')

    def test_login_engenheiro(self):
        response = self.client.post('/api/auth/login/', {
            'login': '7778889',
            'senha': 'EngPassword123!',
            'tipo': 'engenheiro'
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['siape'], '7778889')

    def test_token_refresh(self):
        login_res = self.client.post('/api/auth/login/', {
            'login': 'admin_api',
            'senha': 'AdminPassword123!'
        })
        refresh_token = login_res.data['refresh']

        refresh_res = self.client.post('/api/auth/token/refresh/', {
            'refresh': refresh_token
        })
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn('access', refresh_res.data)

    def test_logout_blacklist(self):
        login_res = self.client.post('/api/auth/login/', {
            'login': 'admin_api',
            'senha': 'AdminPassword123!'
        })
        access_token = login_res.data['access']
        refresh_token = login_res.data['refresh']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        logout_res = self.client.post('/api/auth/logout/', {
            'refresh': refresh_token
        })
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        # Tentativa de reusar o refresh token deve falhar
        refresh_res = self.client.post('/api/auth/token/refresh/', {
            'refresh': refresh_token
        })
        self.assertEqual(refresh_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_endpoint(self):
        self.client.force_authenticate(user=self.eng_user)
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nome'], 'Engenheiro API')
        self.assertEqual(response.data['siape'], '7778889')

    def test_me_update(self):
        self.client.force_authenticate(user=self.eng_user)
        response = self.client.patch('/api/auth/me/', {
            'nome': 'Engenheiro Nome Atualizado',
            'notif_nova_vistoria': False
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nome'], 'Engenheiro Nome Atualizado')
        self.assertFalse(response.data['notif_nova_vistoria'])


class UsersCRUDAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()

        self.proinfra = Usuario.objects.create_superuser(
            username='admin_crud',
            password='AdminPassword123!',
            nome='Admin CRUD'
        )

        self.eng_user = Usuario.objects.create_user(
            username='1112223',
            password='EngPassword123!',
            nome='Eng Comum',
            tipo='engenheiro'
        )

    def test_proinfra_can_create_engenheiro(self):
        self.client.force_authenticate(user=self.proinfra)
        response = self.client.post('/api/v1/engenheiros/', {
            'nome': 'Novo Engenheiro',
            'email': 'novoeng@ufsm.br',
            'siape': '5556667',
            'senha': 'SenhaSegura123!',
            'ativo': True
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['siape'], '5556667')
        self.assertTrue(Engenheiro.objects.filter(siape='5556667').exists())

    def test_proinfra_can_create_empresa(self):
        self.client.force_authenticate(user=self.proinfra)
        response = self.client.post('/api/v1/empresas/', {
            'nome': 'Construtora Nova',
            'razao_social': 'Construtora Nova LTDA',
            'email': 'contato@novaconstrutora.com',
            'cnpj': '99.888.777/0001-66',
            'senha': 'SenhaSegura123!',
            'ativo': True
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['cnpj'], '99888777000166')
        self.assertTrue(Empresa.objects.filter(cnpj='99888777000166').exists())

    def test_toggle_ativo_engenheiro(self):
        self.client.force_authenticate(user=self.proinfra)
        eng = Engenheiro.objects.create(
            usuario=self.eng_user,
            siape='1112223'
        )
        response = self.client.post(f'/api/v1/engenheiros/{eng.id}/toggle-ativo/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['ativo'])

        self.eng_user.refresh_from_db()
        self.assertFalse(self.eng_user.ativo)

    def test_non_proinfra_cannot_access_engenheiros_crud(self):
        self.client.force_authenticate(user=self.eng_user)
        response = self.client.get('/api/v1/engenheiros/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class PermissionsClassTests(TestCase):
    def setUp(self):
        self.proinfra = Usuario.objects.create_superuser(
            username='admin_perm',
            password='AdminPassword123!',
            nome='Admin Perm'
        )

        self.eng_user1 = Usuario.objects.create_user(
            username='eng1',
            password='Password123!',
            nome='Engenheiro 1',
            tipo='engenheiro'
        )
        self.engenheiro1 = Engenheiro.objects.create(usuario=self.eng_user1, siape='1001')

        self.eng_user2 = Usuario.objects.create_user(
            username='eng2',
            password='Password123!',
            nome='Engenheiro 2',
            tipo='engenheiro'
        )
        self.engenheiro2 = Engenheiro.objects.create(usuario=self.eng_user2, siape='1002')

        self.emp_user1 = Usuario.objects.create_user(
            username='emp1',
            password='Password123!',
            nome='Empresa 1',
            tipo='empresa'
        )
        self.empresa1 = Empresa.objects.create(usuario=self.emp_user1, cnpj='11111111000111')

        self.emp_user2 = Usuario.objects.create_user(
            username='emp2',
            password='Password123!',
            nome='Empresa 2',
            tipo='empresa'
        )
        self.empresa2 = Empresa.objects.create(usuario=self.emp_user2, cnpj='22222222000122')

    def test_permissions_classes(self):
        from apps.accounts.permissions import (
            IsProinfra, IsEngenheiro, IsEmpresa, IsEngenheiroVinculado, IsEmpresaVinculada
        )
        from unittest.mock import MagicMock

        req_proinfra = MagicMock(user=self.proinfra)
        req_eng1 = MagicMock(user=self.eng_user1)
        req_emp1 = MagicMock(user=self.emp_user1)

        self.assertTrue(IsProinfra().has_permission(req_proinfra, None))
        self.assertFalse(IsProinfra().has_permission(req_eng1, None))
        self.assertFalse(IsProinfra().has_permission(req_emp1, None))

        self.assertTrue(IsEngenheiro().has_permission(req_eng1, None))
        self.assertFalse(IsEngenheiro().has_permission(req_emp1, None))

        self.assertTrue(IsEmpresa().has_permission(req_emp1, None))
        self.assertFalse(IsEmpresa().has_permission(req_eng1, None))

        # Objeto Obra mockado
        mock_obra = MagicMock()
        mock_obra.engenheiros.filter.side_effect = lambda id: MagicMock(exists=lambda: id == self.engenheiro1.id)
        mock_obra.empresa = self.empresa1

        # IsEngenheiroVinculado
        self.assertTrue(IsEngenheiroVinculado().has_object_permission(req_proinfra, None, mock_obra))
        self.assertTrue(IsEngenheiroVinculado().has_object_permission(req_eng1, None, mock_obra))
        req_eng2 = MagicMock(user=self.eng_user2)
        self.assertFalse(IsEngenheiroVinculado().has_object_permission(req_eng2, None, mock_obra))

        # IsEmpresaVinculada
        self.assertTrue(IsEmpresaVinculada().has_object_permission(req_proinfra, None, mock_obra))
        self.assertTrue(IsEmpresaVinculada().has_object_permission(req_emp1, None, mock_obra))
        req_emp2 = MagicMock(user=self.emp_user2)
        self.assertFalse(IsEmpresaVinculada().has_object_permission(req_emp2, None, mock_obra))


class AccountsOrphanAndCascadeTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = Usuario.objects.create_superuser(
            username='admin_cascade',
            password='AdminPassword123!',
            email='admin_cascade@ufsm.br',
            nome='Admin Cascade'
        )
        self.client.force_authenticate(user=self.admin)

    def test_delete_empresa_cascades_usuario(self):
        emp_user = Usuario.objects.create_user(
            username='35132037000199',
            password='Password123!',
            email='teste@empresa.com',
            nome='Empresa Teste',
            tipo='empresa'
        )
        empresa = Empresa.objects.create(
            usuario=emp_user,
            cnpj='35132037000199',
            razao_social='Empresa Teste LTDA'
        )
        user_id = emp_user.id
        empresa_id = empresa.id

        # Excluir via endpoint DRF
        response = self.client.delete(f'/api/v1/empresas/{empresa_id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(Empresa.objects.filter(id=empresa_id).exists())
        self.assertFalse(Usuario.objects.filter(id=user_id).exists())

    def test_delete_engenheiro_cascades_usuario(self):
        eng_user = Usuario.objects.create_user(
            username='7778889',
            password='Password123!',
            email='eng777@ufsm.br',
            nome='Engenheiro 777',
            tipo='engenheiro'
        )
        engenheiro = Engenheiro.objects.create(
            usuario=eng_user,
            siape='7778889'
        )
        user_id = eng_user.id
        eng_id = engenheiro.id

        response = self.client.delete(f'/api/v1/engenheiros/{eng_id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(Engenheiro.objects.filter(id=eng_id).exists())
        self.assertFalse(Usuario.objects.filter(id=user_id).exists())

    def test_create_empresa_with_existing_orphan_user(self):
        # Simula usuário órfão pré-existente
        Usuario.objects.create_user(
            username='35132037000158',
            nome='Nome Antigo',
            tipo='empresa'
        )

        payload = {
            'cnpj': '35132037000158',
            'nome': 'SL ENGENHARIA',
            'razao_social': 'L-SOUZA LEÕES ENGENHARIA LTDA',
            'email': 'novo@empresa.com',
            'senha': 'novasenha123',
            'ativo': True
        }

        response = self.client.post('/api/v1/empresas/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['cnpj'], '35132037000158')
        self.assertEqual(response.data['nome'], 'SL ENGENHARIA')

        # Usuário deve ter sido atualizado e associado à nova empresa
        usuario = Usuario.objects.get(username='35132037000158')
        self.assertEqual(usuario.nome, 'SL ENGENHARIA')
        self.assertEqual(usuario.email, 'novo@empresa.com')
        self.assertTrue(hasattr(usuario, 'empresa_perfil'))

    def test_create_empresa_duplicate_email(self):
        Usuario.objects.create_user(
            username='outro_user',
            email='usuario@exemplo.com',
            nome='Outro',
            tipo='proinfra'
        )

        payload = {
            'cnpj': '99888777000111',
            'nome': 'Empresa Nova',
            'razao_social': 'Empresa Nova LTDA',
            'email': 'usuario@exemplo.com',
            'ativo': True
        }

        response = self.client.post('/api/v1/empresas/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)


class EmpresaLogoEMultiplosEmailsTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.emp_user = Usuario.objects.create_user(
            username='44333222000155',
            password='EmpPassword123!',
            email='principal@empresa.com',
            nome='Construtora Logo',
            tipo='empresa',
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user,
            cnpj='44333222000155',
            razao_social='Construtora Logo LTDA',
        )

    def test_empresa_atualiza_logo_e_emails_adicionais_no_perfil(self):
        import io
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile

        buf = io.BytesIO()
        Image.new('RGB', (120, 60), (20, 60, 120)).save(buf, format='PNG')
        buf.seek(0)
        logo_file = SimpleUploadedFile('logo.png', buf.read(), content_type='image/png')

        self.client.force_authenticate(user=self.emp_user)
        res = self.client.patch(
            '/api/auth/me/',
            {
                'logo': logo_file,
                'emails_adicionais': '["engenharia@empresa.com", "financeiro@empresa.com"]',
            },
            format='multipart',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(res.data['logo_url'])
        self.assertEqual(res.data['emails_adicionais'], ['engenharia@empresa.com', 'financeiro@empresa.com'])

        self.empresa.refresh_from_db()
        self.assertEqual(
            self.empresa.get_emails_notificacao(),
            ['principal@empresa.com', 'engenharia@empresa.com', 'financeiro@empresa.com'],
        )



