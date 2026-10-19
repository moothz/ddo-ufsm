import datetime
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from apps.accounts.models import Engenheiro, Empresa
from apps.obras.models import Obra

Usuario = get_user_model()


class ObraModelTests(TestCase):
    def setUp(self):
        self.emp_user = Usuario.objects.create_user(
            username='11222333000199',
            password='Password123!',
            nome='Construtora Delta',
            tipo='empresa'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user,
            cnpj='11222333000199',
            razao_social='Delta Construtora LTDA'
        )

    def test_auto_generate_id_obra(self):
        ano_atual = datetime.date.today().year
        obra1 = Obra.objects.create(
            nome='Reforma do Prédio 10',
            numero_contrato='001/2026',
            numero_processo='23081.000001/2026-10',
            objeto_contratado='Reforma geral do prédio 10',
            endereco='Campus Camobi, Santa Maria - RS',
            area_total=Decimal('1500.00'),
            valor_contrato=Decimal('500000.00'),
            data_inicio=datetime.date.today(),
            previsao_termino=datetime.date.today() + datetime.timedelta(days=180),
            empresa=self.empresa
        )
        self.assertEqual(obra1.id_obra, f'001/{ano_atual}')
        self.assertEqual(obra1.cnpj_empresa, '11222333000199')

        obra2 = Obra.objects.create(
            nome='Construção do Bloco C',
            numero_contrato='002/2026',
            numero_processo='23081.000002/2026-20',
            objeto_contratado='Construção de novo bloco',
            endereco='Campus Camobi, Santa Maria - RS',
            area_total=Decimal('3000.00'),
            valor_contrato=Decimal('1200000.00'),
            empresa=self.empresa
        )
        self.assertEqual(obra2.id_obra, f'002/{ano_atual}')

    def test_manual_id_obra_is_respected(self):
        obra_manual = Obra.objects.create(
            id_obra='079/2025',
            nome='Obra Histórica',
            numero_contrato='079/2025',
            numero_processo='23081.079000/2025-00',
            objeto_contratado='Pintura externa',
            endereco='Campus Camobi',
            area_total=Decimal('500.00'),
            valor_contrato=Decimal('80000.00'),
            empresa=self.empresa
        )
        self.assertEqual(obra_manual.id_obra, '079/2025')


class ObraAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()

        # 1. Usuário PROINFRA
        self.proinfra = Usuario.objects.create_superuser(
            username='admin_obras',
            password='AdminPassword123!',
            nome='Admin Obras'
        )

        # 2. Engenheiros
        self.eng_user1 = Usuario.objects.create_user(
            username='1111111',
            password='EngPassword123!',
            nome='Engenheiro Vinculado',
            tipo='engenheiro'
        )
        self.engenheiro1 = Engenheiro.objects.create(usuario=self.eng_user1, siape='1111111')

        self.eng_user2 = Usuario.objects.create_user(
            username='2222222',
            password='EngPassword123!',
            nome='Engenheiro Outro',
            tipo='engenheiro'
        )
        self.engenheiro2 = Engenheiro.objects.create(usuario=self.eng_user2, siape='2222222')

        # 3. Empresas
        self.emp_user1 = Usuario.objects.create_user(
            username='11111111000111',
            password='EmpPassword123!',
            nome='Empresa Alfa',
            tipo='empresa'
        )
        self.empresa1 = Empresa.objects.create(
            usuario=self.emp_user1,
            cnpj='11111111000111',
            razao_social='Empresa Alfa LTDA'
        )

        self.emp_user2 = Usuario.objects.create_user(
            username='22222222000122',
            password='EmpPassword123!',
            nome='Empresa Beta',
            tipo='empresa'
        )
        self.empresa2 = Empresa.objects.create(
            usuario=self.emp_user2,
            cnpj='22222222000122',
            razao_social='Empresa Beta LTDA'
        )

        # 4. Obras
        self.obra1 = Obra.objects.create(
            nome='Obra 1 - Alfa',
            numero_contrato='01/2026',
            numero_processo='23081.01/2026',
            objeto_contratado='Construção Alfa',
            endereco='Campus UFSM',
            area_total=Decimal('1000.00'),
            valor_contrato=Decimal('1000000.00'),
            data_inicio=datetime.date.today(),
            previsao_termino=datetime.date.today() + datetime.timedelta(days=100),
            empresa=self.empresa1
        )
        self.obra1.engenheiros.add(self.engenheiro1)

        self.obra2 = Obra.objects.create(
            nome='Obra 2 - Beta',
            numero_contrato='02/2026',
            numero_processo='23081.02/2026',
            objeto_contratado='Construção Beta',
            endereco='Campus UFSM',
            area_total=Decimal('2000.00'),
            valor_contrato=Decimal('2000000.00'),
            empresa=self.empresa2
        )

    def test_proinfra_can_create_obra(self):
        self.client.force_authenticate(user=self.proinfra)
        response = self.client.post('/api/v1/obras/', {
            'nome': 'Nova Obra Gama',
            'numero_contrato': '03/2026',
            'numero_processo': '23081.03/2026',
            'objeto_contratado': 'Construção Gama',
            'endereco': 'Centro, Santa Maria',
            'area_total': '850.50',
            'valor_contrato': '750000.00',
            'data_inicio': '2026-03-01',
            'previsao_termino': '2026-09-01',
            'empresa': self.empresa1.id,
            'engenheiros': [self.engenheiro1.id]
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['nome'], 'Nova Obra Gama')
        self.assertTrue(Obra.objects.filter(nome='Nova Obra Gama').exists())

    def test_non_proinfra_cannot_create_obra(self):
        self.client.force_authenticate(user=self.eng_user1)
        response = self.client.post('/api/v1/obras/', {
            'nome': 'Obra Proibida',
            'numero_contrato': '99/2026',
            'numero_processo': '23081.99/2026',
            'objeto_contratado': 'Teste',
            'endereco': 'UFSM',
            'area_total': '100.00',
            'valor_contrato': '10000.00',
            'empresa': self.empresa1.id
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_empresa_sees_only_linked_obras(self):
        self.client.force_authenticate(user=self.emp_user1)
        response = self.client.get('/api/v1/obras/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Empresa 1 deve ver apenas Obra 1
        ids = [item['id'] for item in response.data['results']] if 'results' in response.data else [item['id'] for item in response.data]
        self.assertIn(self.obra1.id, ids)
        self.assertNotIn(self.obra2.id, ids)

    def test_engenheiro_sees_all_and_filters_minhas(self):
        self.client.force_authenticate(user=self.eng_user1)

        # Sem filtro: vê todas
        res_all = self.client.get('/api/v1/obras/')
        self.assertEqual(res_all.status_code, status.HTTP_200_OK)
        ids_all = [item['id'] for item in res_all.data['results']] if 'results' in res_all.data else [item['id'] for item in res_all.data]
        self.assertIn(self.obra1.id, ids_all)
        self.assertIn(self.obra2.id, ids_all)

        # Com ?minhas=true: vê apenas vinculadas
        res_minhas = self.client.get('/api/v1/obras/?minhas=true')
        self.assertEqual(res_minhas.status_code, status.HTTP_200_OK)
        ids_minhas = [item['id'] for item in res_minhas.data['results']] if 'results' in res_minhas.data else [item['id'] for item in res_minhas.data]
        self.assertIn(self.obra1.id, ids_minhas)
        self.assertNotIn(self.obra2.id, ids_minhas)

    def test_vincular_desvincular_engenheiro(self):
        self.client.force_authenticate(user=self.proinfra)

        # Vincular engenheiro 2 à obra 1
        response_vincular = self.client.post(f'/api/v1/obras/{self.obra1.id}/vincular-engenheiro/', {
            'engenheiro_id': self.engenheiro2.id
        })
        self.assertEqual(response_vincular.status_code, status.HTTP_200_OK)
        self.assertTrue(self.obra1.engenheiros.filter(id=self.engenheiro2.id).exists())

        # Desvincular engenheiro 2 da obra 1
        response_desvincular = self.client.post(f'/api/v1/obras/{self.obra1.id}/desvincular-engenheiro/', {
            'engenheiro_id': self.engenheiro2.id
        })
        self.assertEqual(response_desvincular.status_code, status.HTTP_200_OK)
        self.assertFalse(self.obra1.engenheiros.filter(id=self.engenheiro2.id).exists())

    def test_dashboard_and_dashboard_geral(self):
        self.client.force_authenticate(user=self.proinfra)

        # Obra Dashboard
        res_dash = self.client.get(f'/api/v1/obras/{self.obra1.id}/dashboard/')
        self.assertEqual(res_dash.status_code, status.HTTP_200_OK)
        self.assertIn('percentual_executado', res_dash.data)
        self.assertIn('dias_de_obra', res_dash.data)

        # PROINFRA Dashboard Geral
        res_geral = self.client.get('/api/v1/obras/dashboard-geral/')
        self.assertEqual(res_geral.status_code, status.HTTP_200_OK)
        self.assertEqual(res_geral.data['total_obras'], 2)
        self.assertEqual(res_geral.data['ativas'], 2)

    def test_obra_list_serializer_fields(self):
        self.client.force_authenticate(user=self.proinfra)
        response = self.client.get('/api/v1/obras/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data['results'] if 'results' in response.data else response.data
        obra_data = next((o for o in data if o['id'] == self.obra1.id), None)
        self.assertIsNotNone(obra_data)
        self.assertEqual(obra_data['empresa_nome'], 'Empresa Alfa LTDA')
        self.assertIsNotNone(obra_data['empresa_detalhes'])
        self.assertEqual(obra_data['empresa_detalhes']['razao_social'], 'Empresa Alfa LTDA')
        self.assertIn('valor_executado', obra_data)
        self.assertIn('dias_de_obra', obra_data)
        self.assertIn('dias_restantes', obra_data)
        self.assertIn('has_orcamento', obra_data)
        self.assertIn('has_cronograma', obra_data)
        self.assertIn('total_diarios', obra_data)
        self.assertIn('diarios_pendentes', obra_data)
        self.assertIn('total_medicoes', obra_data)
        self.assertIn('medicoes_pendentes', obra_data)
        self.assertIn('total_vistorias', obra_data)
        self.assertIn('total_fotos', obra_data)
        self.assertIn('total_documentos', obra_data)
        self.assertIn('visibilidade_tabs', obra_data)
        self.assertIn('engenheiros_detalhes', obra_data)

    def test_visibilidade_tabs_e_engenheiros_painel_publico(self):
        # Empresa não pode alterar visibilidade das abas
        self.client.force_authenticate(user=self.emp_user1)
        res_emp = self.client.patch(f'/api/v1/obras/{self.obra1.id}/visibilidade-tabs/', {
            'tab': 'orcamento',
            'publico': True
        })
        self.assertEqual(res_emp.status_code, status.HTTP_403_FORBIDDEN)

        # Engenheiro vinculado pode alterar visibilidade das abas
        self.client.force_authenticate(user=self.eng_user1)
        res_eng = self.client.patch(f'/api/v1/obras/{self.obra1.id}/visibilidade-tabs/', {
            'tab': 'orcamento',
            'publico': True
        })
        self.assertEqual(res_eng.status_code, status.HTTP_200_OK)
        self.assertTrue(res_eng.data['visibilidade_tabs']['orcamento'])
        self.assertFalse(res_eng.data['visibilidade_tabs']['diarios'])

        # Painel público retorna engenheiros_vinculados e visibilidade_tabs
        self.client.logout()
        res_pub = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/')
        self.assertEqual(res_pub.status_code, status.HTTP_200_OK)
        self.assertIn('engenheiros_vinculados', res_pub.data)
        self.assertEqual(len(res_pub.data['engenheiros_vinculados']), 1)
        self.assertEqual(res_pub.data['engenheiros_vinculados'][0]['siape'], '1111111')
        self.assertTrue(res_pub.data['visibilidade_tabs']['orcamento'])


