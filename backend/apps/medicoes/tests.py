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

    def test_boletim_tcu_encadeado_grupos_ponderados_e_resumo_quantidades(self):
        # Monta hierarquia multinível estilo Obra da Arena (1 -> 1.1, 1.2 e 3 -> 3.1 -> 3.1.4)
        self.orcamento.itens.all().delete()
        g1 = ItemOrcamento.objects.create(
            orcamento=self.orcamento, codigo='1', descricao='ADMINISTRAÇÃO LOCAL E CANTEIRO',
            eh_item_pai=True, ordem=1,
        )
        it_1_1 = ItemOrcamento.objects.create(
            orcamento=self.orcamento, codigo='1.1', codigo_composicao='CPU 02 PJ', banco='Próprio',
            descricao='ADMINISTRAÇÃO DO CANTEIRO', unidade='UN',
            quantidade_contratada=Decimal('1.0000'), valor_unitario=Decimal('411022.1400'),
            eh_item_pai=False, item_pai=g1, ordem=2,
        )
        it_1_2 = ItemOrcamento.objects.create(
            orcamento=self.orcamento, codigo='1.2', codigo_composicao='CPU 03 PJ', banco='Próprio',
            descricao='CANTEIRO DE OBRAS', unidade='UN',
            quantidade_contratada=Decimal('1.0000'), valor_unitario=Decimal('47557.4900'),
            eh_item_pai=False, item_pai=g1, ordem=3,
        )
        g3 = ItemOrcamento.objects.create(
            orcamento=self.orcamento, codigo='3', descricao='DEMOLIÇÕES/MOVIMENTAÇÃO DE TERRA',
            eh_item_pai=True, ordem=4,
        )
        g3_1 = ItemOrcamento.objects.create(
            orcamento=self.orcamento, codigo='3.1', descricao='DEMOLIÇÕES',
            eh_item_pai=True, item_pai=g3, ordem=5,
        )
        it_3_1_4 = ItemOrcamento.objects.create(
            orcamento=self.orcamento, codigo='3.1.4', codigo_composicao='97644', banco='SINAPI',
            descricao='REMOÇÃO DE PORTAS', unidade='m²',
            quantidade_contratada=Decimal('16.0000'), valor_unitario=Decimal('10.6600'),
            eh_item_pai=False, item_pai=g3_1, ordem=6,
        )

        # Medição #01 (Aprovada): 1.1 = 0.03, 1.2 = 0.038, 3.1.4 = 14.4016 (sem arredondar por item)
        med1 = Medicao.objects.create(
            obra=self.obra, empresa=self.empresa, orcamento=self.orcamento,
            data_inicio=datetime.date(2026, 5, 1), data_fim=datetime.date(2026, 5, 31),
            status=Medicao.STATUS_APROVADA,
        )
        ItemMedicao.objects.create(medicao=med1, item_orcamento=it_1_1, quantidade=Decimal('0.0300'))
        ItemMedicao.objects.create(medicao=med1, item_orcamento=it_1_2, quantidade=Decimal('0.0380'))
        ItemMedicao.objects.create(medicao=med1, item_orcamento=it_3_1_4, quantidade=Decimal('14.4016'))

        # Medição #02 (Aprovada): 1.1 = 0.03, 1.2 = 0.03, 3.1.4 = 1.5984 (fecha 100% do item 3.1.4)
        med2 = Medicao.objects.create(
            obra=self.obra, empresa=self.empresa, orcamento=self.orcamento,
            data_inicio=datetime.date(2026, 6, 1), data_fim=datetime.date(2026, 6, 30),
            status=Medicao.STATUS_APROVADA,
        )
        ItemMedicao.objects.create(medicao=med2, item_orcamento=it_1_1, quantidade=Decimal('0.0300'))
        ItemMedicao.objects.create(medicao=med2, item_orcamento=it_1_2, quantidade=Decimal('0.0300'))
        ItemMedicao.objects.create(medicao=med2, item_orcamento=it_3_1_4, quantidade=Decimal('1.5984'))

        self.client.force_authenticate(user=self.user_eng)

        # 1. Consultar Boletim #01 mesmo com #02 já aprovada -> Acumulado Anterior DEVE ser zero!
        res_b1 = self.client.get(f'/api/v1/medicoes/{med1.id}/boletim/')
        self.assertEqual(res_b1.status_code, status.HTTP_200_OK)
        self.assertAlmostEqual(res_b1.data['totais']['valor_anterior'], 0.0, places=4)
        # 12330.6642 + 1807.18462 + 153.521056 = 14291.369876
        self.assertAlmostEqual(res_b1.data['totais']['valor_atual'], 14291.369876, places=4)
        self.assertAlmostEqual(res_b1.data['totais']['valor_acumulado'], 14291.369876, places=4)

        # 2. Consultar Boletim #02 -> Acumulado Anterior = Acumulado Total da #01
        res_b2 = self.client.get(f'/api/v1/medicoes/{med2.id}/boletim/')
        self.assertEqual(res_b2.status_code, status.HTTP_200_OK)
        self.assertAlmostEqual(res_b2.data['totais']['valor_anterior'], 14291.369876, places=4)

        # Grupo 1 na própria linha do título: total contratado = 458579.63; anterior = 14137.84882 (3.08296%)
        linha_g1 = next(i for i in res_b2.data['itens'] if i['codigo'] == '1')
        self.assertTrue(linha_g1['eh_item_pai'])
        self.assertAlmostEqual(linha_g1['valor_total_contratado'], 458579.63, places=2)
        self.assertAlmostEqual(linha_g1['valor_anterior'], 14137.84882, places=4)
        self.assertAlmostEqual(linha_g1['pct_anterior'], (14137.84882 / 458579.63) * 100, places=4)
        self.assertAlmostEqual(linha_g1['valor_atual'], 13757.3889, places=4)
        self.assertAlmostEqual(linha_g1['valor_acumulado'], 27895.23772, places=4)

        # Item 3.1.4 na Medição #02 fechou 100% (16.0000), saldo = 0
        linha_314 = next(i for i in res_b2.data['itens'] if i['codigo'] == '3.1.4')
        self.assertAlmostEqual(linha_314['qtd_anterior'], 14.4016, places=4)
        self.assertAlmostEqual(linha_314['qtd_atual'], 1.5984, places=4)
        self.assertAlmostEqual(linha_314['qtd_acumulada'], 16.0, places=4)
        self.assertAlmostEqual(linha_314['pct_acumulado'], 100.0, places=4)
        self.assertAlmostEqual(linha_314['qtd_saldo'], 0.0, places=4)
        self.assertFalse(linha_314['acima_contratado'])

        # 3. Resumo de Quantidades lado a lado
        res_matriz = self.client.get(f'/api/v1/medicoes/resumo-quantidades/?obra={self.obra.id}')
        self.assertEqual(res_matriz.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_matriz.data['medicoes']), 2)
        m_314 = next(i for i in res_matriz.data['itens'] if i['codigo'] == '3.1.4')
        self.assertAlmostEqual(m_314['total_medido_aprovado'], 16.0, places=4)
        self.assertAlmostEqual(m_314['saldo_quantidade'], 0.0, places=4)

        # 4. PDF do Boletim #02 gera com sucesso no layout TCU paisagem
        res_pdf = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/medicoes/?medicao_id={med2.id}')
        self.assertEqual(res_pdf.status_code, status.HTTP_200_OK)
        self.assertEqual(res_pdf['Content-Type'], 'application/pdf')

    def test_mesma_vistoria_pre_medicao_vinculada_em_multiplos_boletins(self):
        # Cria parecer do fiscal na vistoria pré-medição para deixá-la concluída
        from apps.vistorias.models import ParecerVistoria
        ParecerVistoria.objects.create(
            vistoria=self.vistoria_pre,
            engenheiro=self.engenheiro,
            descricao='Serviços do mês e reajuste conferidos em campo.',
        )
        self.vistoria_pre.atualizar_status_conclusao()

        self.orcamento.reajuste_percentual = Decimal('0.0500')
        self.orcamento.save()

        # Medição #01 do Contrato (submetida) + Medição #01 de Reajuste (submetida)
        med_contrato = Medicao.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            tipo_medicao=Medicao.TIPO_CONTRATO,
            orcamento=self.orcamento,
            data_inicio=datetime.date(2026, 5, 1),
            data_fim=datetime.date(2026, 5, 31),
            status=Medicao.STATUS_SUBMETIDA,
        )
        ItemMedicao.objects.create(medicao=med_contrato, item_orcamento=self.item_orc, quantidade=Decimal('20.0000'))

        med_reajuste = Medicao.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            tipo_medicao=Medicao.TIPO_REAJUSTE,
            medicao_referencia=med_contrato,
            reajuste_percentual_aplicado=Decimal('0.0500'),
            valor_reajuste=Decimal('50.00'),
            data_inicio=datetime.date(2026, 5, 1),
            data_fim=datetime.date(2026, 5, 31),
            status=Medicao.STATUS_SUBMETIDA,
        )

        self.client.force_authenticate(user=self.user_eng)

        # 1. Fiscal vincula a Vistoria Pré-Medição à Medição do Contrato E aprova a Medição do Contrato
        res_v1 = self.client.post(f'/api/v1/medicoes/{med_contrato.id}/vincular-vistoria/', {
            'vistoria_id': self.vistoria_pre.id,
        }, format='json')
        self.assertEqual(res_v1.status_code, status.HTTP_200_OK)

        res_apr1 = self.client.post(f'/api/v1/medicoes/{med_contrato.id}/aprovar/')
        self.assertEqual(res_apr1.status_code, status.HTTP_200_OK)

        # 2. Fiscal vincula O MESMO relatório de Vistoria Pré-Medição ao Boletim de Reajuste (mesmo com med_contrato já aprovada!)
        res_v2 = self.client.post(f'/api/v1/medicoes/{med_reajuste.id}/vincular-vistoria/', {
            'vistoria_id': self.vistoria_pre.id,
        }, format='json')
        self.assertEqual(res_v2.status_code, status.HTTP_200_OK)
        self.assertEqual(res_v2.data['medicao']['vistoria_pre_medicao'], self.vistoria_pre.id)
        self.assertEqual(len(res_v2.data['medicao']['vistoria_pre_medicao_data']['medicoes_vinculadas']), 2)

        # 3. Vistoria lista ambos os boletins em medicoes_vinculadas
        res_vist_det = self.client.get(f'/api/v1/vistorias/{self.vistoria_pre.id}/')
        self.assertEqual(res_vist_det.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_vist_det.data['medicoes_vinculadas']), 2)
        self.assertTrue(res_vist_det.data['tem_medicao_aprovada'])

        # 4. Edição da vistoria continua bloqueada pois med_contrato está aprovada, mas desvincular med_reajuste (ainda não aprovada) é permitido
        res_edit_block = self.client.patch(f'/api/v1/vistorias/{self.vistoria_pre.id}/', {
            'descricao': 'Tentativa de editar vistoria de medição aprovada',
        }, format='json')
        self.assertEqual(res_edit_block.status_code, status.HTTP_403_FORBIDDEN)

        res_desvinc_reaj = self.client.post(f'/api/v1/vistorias/{self.vistoria_pre.id}/vincular-medicao/', {
            'medicao_id': med_reajuste.id,
            'desvincular': True,
        }, format='json')
        self.assertEqual(res_desvinc_reaj.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_desvinc_reaj.data['vistoria']['medicoes_vinculadas']), 1)

        # 5. Re-vincula via endpoint da vistoria com medicoes_ids e aprova também o Boletim de Reajuste + gera PDFs
        res_revinc = self.client.post(f'/api/v1/vistorias/{self.vistoria_pre.id}/vincular-medicao/', {
            'medicoes_ids': [med_reajuste.id],
        }, format='json')
        self.assertEqual(res_revinc.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_revinc.data['vistoria']['medicoes_vinculadas']), 2)

        res_apr2 = self.client.post(f'/api/v1/medicoes/{med_reajuste.id}/aprovar/')
        self.assertEqual(res_apr2.status_code, status.HTTP_200_OK)

        res_pdf_vist = self.client.get(f'/api/v1/vistorias/{self.vistoria_pre.id}/relatorios/')
        self.assertEqual(res_pdf_vist.status_code, status.HTTP_200_OK)
        self.assertEqual(res_pdf_vist['Content-Type'], 'application/pdf')

