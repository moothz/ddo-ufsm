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

    def test_bloqueio_medicao_sem_diario(self):
        self.client.force_authenticate(user=self.user_empresa)
        # Período sem diário (junho/2026) — NÃO exige vistoria na criação pela empresa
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
        self.assertIn('nenhum diário de obra foi localizado', str(res.data))

    def test_criar_medicao_com_periodo_e_percentual_obra(self):
        self.client.force_authenticate(user=self.user_empresa)
        payload = {
            'obra': self.obra.id,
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
        self.assertIsNone(medicao.vistoria_pre_medicao)
        self.assertEqual(medicao.itens.count(), 1)
        self.assertEqual(medicao.valor_total, Decimal('1250.00'))
        # Total da obra pelo orçamento: 100 * 50 = 5000.00 -> 1250 / 5000 = 25.0%
        self.assertEqual(res.data['valor_total_obra'], '5000.00')
        self.assertEqual(res.data['percentual_obra'], 25.0)

    def test_fluxo_invertido_vinculacao_vistoria_pelo_fiscal(self):
        # Adiciona um segundo fiscal à obra para testar pareceres múltiplos
        user_eng2 = User.objects.create_user(
            username='eng_med_2',
            email='eng2@ufsm.br',
            tipo='engenheiro',
            nome='Engenheiro Fiscal 2'
        )
        eng2 = Engenheiro.objects.create(usuario=user_eng2, siape='1122334')
        self.obra.engenheiros.add(eng2)

        # 1. Empresa cria e submete medição sem precisar de vistoria prévia
        self.client.force_authenticate(user=self.user_empresa)
        res_create = self.client.post('/api/v1/medicoes/', {
            'obra': self.obra.id,
            'data_inicio': '2026-05-01',
            'data_fim': '2026-05-31',
            'itens_dados': [{'item_orcamento': self.item_orc.id, 'quantidade': '20.0000'}]
        }, format='json')
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        med_id = res_create.data['id']

        res_sub = self.client.post(f'/api/v1/medicoes/{med_id}/submeter/')
        self.assertEqual(res_sub.status_code, status.HTTP_200_OK)

        # 2. Fiscal tenta aprovar antes de vincular vistoria pré-medição -> bloqueado
        self.client.force_authenticate(user=self.user_eng)
        res_aprovar_sem_vistoria = self.client.post(f'/api/v1/medicoes/{med_id}/aprovar/')
        self.assertEqual(res_aprovar_sem_vistoria.status_code, status.HTTP_400_BAD_REQUEST)

        # 3. Empresa não pode vincular vistoria à medição -> 403
        self.client.force_authenticate(user=self.user_empresa)
        res_emp_vinc = self.client.post(f'/api/v1/medicoes/{med_id}/vincular-vistoria/', {
            'vistoria_id': self.vistoria_pre.id
        }, format='json')
        self.assertEqual(res_emp_vinc.status_code, status.HTTP_403_FORBIDDEN)

        # 4. Fiscal 1 cria Vistoria Pré-Medição vinculada diretamente à medição submetida
        self.client.force_authenticate(user=self.user_eng)
        res_vist = self.client.post('/api/v1/vistorias/', {
            'obra': self.obra.id,
            'tipo': Vistoria.TIPO_PRE_MEDICAO,
            'descricao': 'Vistoria em campo referente à pré-medição submetida.',
            'clima': ['seco'],
            'medicao_id': med_id,
        }, format='json')
        self.assertEqual(res_vist.status_code, status.HTTP_201_CREATED)
        vist_id = res_vist.data['id']
        self.assertEqual(res_vist.data['medicao_vinculada_id'], med_id)
        self.assertEqual(res_vist.data['status'], Vistoria.STATUS_AGUARDANDO_PARECERES)

        # 5. Fiscal 1 tenta aprovar antes do parecer do Fiscal 2 -> bloqueado
        res_aprovar_pendente = self.client.post(f'/api/v1/medicoes/{med_id}/aprovar/')
        self.assertEqual(res_aprovar_pendente.status_code, status.HTTP_400_BAD_REQUEST)

        # 6. Fiscal 2 registra parecer mesmo com medição já submetida -> conclui vistoria
        self.client.force_authenticate(user=user_eng2)
        res_parecer = self.client.post(f'/api/v1/vistorias/{vist_id}/registrar-parecer/', {
            'descricao': 'Instalações elétricas conferidas e conformes.'
        }, format='json')
        self.assertEqual(res_parecer.status_code, status.HTTP_200_OK)
        self.assertEqual(res_parecer.data['vistoria']['status'], Vistoria.STATUS_CONCLUIDA)

        # 7. Fiscal aprova medição agora com vistoria pré-medição concluída
        self.client.force_authenticate(user=self.user_eng)
        res_aprovar_ok = self.client.post(f'/api/v1/medicoes/{med_id}/aprovar/')
        self.assertEqual(res_aprovar_ok.status_code, status.HTTP_200_OK)

        # 8. Após aprovada, tentar desvincular vistoria ou registrar parecer deve ser bloqueado
        res_desvinc = self.client.post(f'/api/v1/medicoes/{med_id}/vincular-vistoria/', {
            'vistoria_id': None
        }, format='json')
        self.assertEqual(res_desvinc.status_code, status.HTTP_403_FORBIDDEN)

        res_parecer_pos = self.client.post(f'/api/v1/vistorias/{vist_id}/registrar-parecer/', {
            'descricao': 'Tentativa tardia'
        }, format='json')
        self.assertEqual(res_parecer_pos.status_code, status.HTTP_400_BAD_REQUEST)

        # 9. Relatório PDF da vistoria vinculada gera corretamente
        res_pdf = self.client.get(f'/api/v1/vistorias/{vist_id}/relatorios/')
        self.assertEqual(res_pdf.status_code, status.HTTP_200_OK)
        self.assertEqual(res_pdf['Content-Type'], 'application/pdf')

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

    def test_medicoes_separadas_contrato_aditivo_e_reajuste(self):
        # Configura reajuste separado na planilha original (4.31%, previsto R$ 5000.00)
        self.orcamento.reajuste_percentual = Decimal('0.0431')
        self.orcamento.reajuste_valor_previsto = Decimal('5000.00')
        self.orcamento.save()

        # Cria planilha de Aditivo 01 em separado
        aditivo1 = Orcamento.objects.create(
            obra=self.obra,
            tipo=Orcamento.TIPO_ADITIVO,
            numero_aditivo=1,
            titulo='Aditivo 01',
        )
        item_ad1 = ItemOrcamento.objects.create(
            orcamento=aditivo1,
            codigo='1.1',
            descricao='Serviço Extra Aditivo 01',
            unidade='m2',
            quantidade_contratada=Decimal('10.0000'),
            valor_unitario=Decimal('200.0000'),
            eh_item_pai=False,
            ordem=1,
        )

        # Medição de contrato aprovada (#1, R$ 1000.00 = 20 * 50)
        med_contrato = Medicao.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            tipo_medicao=Medicao.TIPO_CONTRATO,
            orcamento=self.orcamento,
            data_inicio=datetime.date(2026, 5, 1),
            data_fim=datetime.date(2026, 5, 31),
            status=Medicao.STATUS_APROVADA,
        )
        ItemMedicao.objects.create(medicao=med_contrato, item_orcamento=self.item_orc, quantidade=Decimal('20.0000'))

        # 1. Empresa não pode misturar item do orçamento original em medição de aditivo
        self.client.force_authenticate(user=self.user_empresa)
        res_err = self.client.post('/api/v1/medicoes/', {
            'obra': self.obra.id,
            'tipo_medicao': 'aditivo',
            'orcamento': aditivo1.id,
            'data_inicio': '2026-05-01',
            'data_fim': '2026-05-31',
            'itens_dados': [{'item_orcamento': self.item_orc.id, 'quantidade': '1.0000'}],
        }, format='json')
        self.assertEqual(res_err.status_code, status.HTTP_400_BAD_REQUEST)

        # 2. Empresa cria Medição do Aditivo 01 -> recebe sequencial #1 próprio do Aditivo 01
        res_ad = self.client.post('/api/v1/medicoes/', {
            'obra': self.obra.id,
            'tipo_medicao': 'aditivo',
            'orcamento': aditivo1.id,
            'data_inicio': '2026-05-01',
            'data_fim': '2026-05-31',
            'itens_dados': [{'item_orcamento': item_ad1.id, 'quantidade': '3.0000'}],
        }, format='json')
        self.assertEqual(res_ad.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_ad.data['numero'], 1)
        self.assertEqual(res_ad.data['tipo_medicao'], 'aditivo')
        self.assertEqual(Decimal(res_ad.data['valor_total']), Decimal('600.00'))

        # 3. Empresa cria Medição de Reajuste referenciando a Medição do Contrato #1 -> calcula 4.31% de 1000 = 43.10
        res_reaj = self.client.post('/api/v1/medicoes/', {
            'obra': self.obra.id,
            'tipo_medicao': 'reajuste',
            'medicao_referencia': med_contrato.id,
        }, format='json')
        self.assertEqual(res_reaj.status_code, status.HTTP_201_CREATED)
        reaj_id = res_reaj.data['id']
        self.assertEqual(res_reaj.data['numero'], 1)
        self.assertEqual(Decimal(res_reaj.data['valor_total']), Decimal('43.10'))

        # Submissão e aprovação da Medição de Reajuste vinculada à medição base já aprovada
        res_sub_r = self.client.post(f'/api/v1/medicoes/{reaj_id}/submeter/')
        self.assertEqual(res_sub_r.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.user_eng)
        res_apr_r = self.client.post(f'/api/v1/medicoes/{reaj_id}/aprovar/')
        self.assertEqual(res_apr_r.status_code, status.HTTP_200_OK)

        # Verifica Demonstrativo de Reajustes e todos os PDFs separados
        res_demo = self.client.get(f'/api/v1/obras/{self.obra.id}/orcamento/reajuste-demonstrativo/')
        self.assertEqual(res_demo.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_demo.data['linhas']), 1)
        self.assertEqual(Decimal(str(res_demo.data['linhas'][0]['valor_reajuste'])), Decimal('43.10'))
        self.assertEqual(Decimal(str(res_demo.data['saldo_reajuste'])), Decimal('4956.90'))

        for pdf_url in [
            f'/api/v1/obras/{self.obra.id}/relatorios/orcamento/?orcamento_id={aditivo1.id}',
            f'/api/v1/obras/{self.obra.id}/relatorios/medicoes/?medicao_id={res_ad.data["id"]}',
            f'/api/v1/obras/{self.obra.id}/relatorios/medicoes/?medicao_id={reaj_id}',
            f'/api/v1/obras/{self.obra.id}/relatorios/reajuste/?medicao_id={reaj_id}',
        ]:
            r_pdf = self.client.get(pdf_url)
            self.assertEqual(r_pdf.status_code, status.HTTP_200_OK, msg=pdf_url)
            self.assertEqual(r_pdf['Content-Type'], 'application/pdf')

