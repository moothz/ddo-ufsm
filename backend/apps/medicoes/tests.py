import datetime
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from apps.accounts.models import Empresa, Engenheiro
from apps.obras.models import Obra
from apps.orcamentos.models import Orcamento, ItemOrcamento
from apps.medicoes.models import Medicao, ItemMedicao

from apps.diarios.models import Diario
from apps.vistorias.models import Vistoria

User = get_user_model()


class MedicaoPeriodoETestesRelatorio(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Usuários
        self.user_empresa = User.objects.create_user(
            username='empresa_med',
            email='med@empresa.com',
            tipo='empresa',
            nome='Empresa Med'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.user_empresa,
            cnpj='12345678000199',
            razao_social='Construtora Med Ltda'
        )

        self.user_eng = User.objects.create_user(
            username='eng_med',
            email='eng@ufsm.br',
            tipo='engenheiro',
            nome='Engenheiro Fiscal'
        )
        self.engenheiro = Engenheiro.objects.create(
            usuario=self.user_eng,
            siape='9876543'
        )

        self.obra = Obra.objects.create(
            id_obra='099/2026',
            nome='Obra Teste Medição',
            empresa=self.empresa,
            valor_contrato=Decimal('100000.00'),
            quantidade=Decimal('500.00')
        )
        self.obra.engenheiros.add(self.engenheiro)

        # Orçamento da Obra
        self.orcamento = Orcamento.objects.create(
            obra=self.obra,
            reajuste_data_base=datetime.date(2026, 1, 1)
        )
        self.item_orc = ItemOrcamento.objects.create(
            orcamento=self.orcamento,
            codigo='1.1',
            descricao='Serviço de Alvenaria',
            unidade='m2',
            quantidade_contratada=Decimal('100.0000'),
            valor_unitario=Decimal('50.0000'),
            eh_item_pai=False,
            ordem=1
        )

        # Diário e Vistoria no período
        from django.utils import timezone
        d1 = Diario.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            descricao='Execução de serviços no período'
        )
        d1.data_publicacao = timezone.make_aware(datetime.datetime(2026, 5, 10, 10, 0))
        d1.save(update_fields=['data_publicacao'])

        v1 = Vistoria.objects.create(
            obra=self.obra,
            engenheiro=self.engenheiro,
            tipo=Vistoria.TIPO_PRE_MEDICAO,
            status=Vistoria.STATUS_CONCLUIDA,
            descricao='Vistoria pré-medição no período'
        )
        v1.data_vistoria = timezone.make_aware(datetime.datetime(2026, 5, 15, 14, 0))
        v1.save(update_fields=['data_vistoria'])
        self.vistoria_pre = v1

    def test_bloqueio_medicao_sem_diario_ou_vistoria(self):
        self.client.force_authenticate(user=self.user_empresa)
        # Teste 1: Sem vistoria pré-medição vinculada
        payload = {
            'obra': self.obra.id,
            'data_inicio': '2026-06-01',
            'data_fim': '2026-06-30',
            'itens_dados': [
                {
                    'item_orcamento': self.item_orc.id,
                    'quantidade': '10.0000'
                }
            ]
        }
        res = self.client.post('/api/v1/medicoes/', payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('É obrigatório selecionar uma Vistoria Pré-Medição', str(res.data))

        # Teste 2: Com vistoria pré-medição, mas período sem diário
        payload['vistoria_pre_medicao'] = self.vistoria_pre.id
        res2 = self.client.post('/api/v1/medicoes/', payload, format='json')
        self.assertEqual(res2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('nenhum diário de obra foi localizado', str(res2.data))

    def test_criar_medicao_com_periodo(self):
        self.client.force_authenticate(user=self.user_empresa)
        payload = {
            'obra': self.obra.id,
            'vistoria_pre_medicao': self.vistoria_pre.id,
            'data_inicio': '2026-05-01',
            'data_fim': '2026-05-31',
            'itens_dados': [
                {
                    'item_orcamento': self.item_orc.id,
                    'quantidade': '25.0000'
                }
            ]
        }
        res = self.client.post('/api/v1/medicoes/', payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        medicao = Medicao.objects.get(id=res.data['id'])
        self.assertEqual(medicao.data_inicio, datetime.date(2026, 5, 1))
        self.assertEqual(medicao.data_fim, datetime.date(2026, 5, 31))
        self.assertEqual(medicao.itens.count(), 1)
        self.assertEqual(medicao.valor_total, Decimal('1250.00'))

    def test_relatorio_medicoes_filtradas_pdf(self):
        med1 = Medicao.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            data_inicio=datetime.date(2026, 4, 1),
            data_fim=datetime.date(2026, 4, 30),
            status=Medicao.STATUS_APROVADA
        )
        ItemMedicao.objects.create(
            medicao=med1,
            item_orcamento=self.item_orc,
            quantidade=Decimal('10.0000')
        )

        med2 = Medicao.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            data_inicio=datetime.date(2026, 5, 1),
            data_fim=datetime.date(2026, 5, 31),
            status=Medicao.STATUS_SUBMETIDA
        )
        ItemMedicao.objects.create(
            medicao=med2,
            item_orcamento=self.item_orc,
            quantidade=Decimal('15.0000')
        )

        self.client.force_authenticate(user=self.user_eng)

        # 1. Exportação com medicao_id individual
        res_indiv = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/medicoes/?medicao_id={med2.id}')
        self.assertEqual(res_indiv.status_code, status.HTTP_200_OK)
        self.assertEqual(res_indiv['Content-Type'], 'application/pdf')

        # 2. Exportação com medicoes_ids múltiplo
        res_mult = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/medicoes/?medicoes_ids={med1.id},{med2.id}')
        self.assertEqual(res_mult.status_code, status.HTTP_200_OK)
        self.assertEqual(res_mult['Content-Type'], 'application/pdf')
