import io
import datetime
from decimal import Decimal
import openpyxl
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from apps.accounts.models import Engenheiro, Empresa
from apps.obras.models import Obra
from apps.orcamentos.models import Orcamento, ItemOrcamento
from apps.orcamentos.importers import OrcamentoImporter

Usuario = get_user_model()


def _create_sample_excel_bytes():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sintético c MO MAT"

    # Header / Meta
    ws.cell(row=1, column=1, value="Obra")
    ws.cell(row=1, column=3, value="B.D.I.")
    ws.cell(row=2, column=1, value="PAVILHÃO TESTE")
    ws.cell(row=2, column=3, value="20,0%")

    # Headers table
    ws.cell(row=4, column=1, value="Item")
    ws.cell(row=4, column=2, value="Código")
    ws.cell(row=4, column=3, value="Banco")
    ws.cell(row=4, column=4, value="Descrição")
    ws.cell(row=4, column=5, value="Und")
    ws.cell(row=4, column=6, value="Quant.")
    ws.cell(row=4, column=7, value="Valor Unit")
    ws.cell(row=4, column=8, value="Valor Unit com BDI")
    ws.cell(row=4, column=11, value="Total")

    ws.cell(row=5, column=8, value="M. O.")
    ws.cell(row=5, column=9, value="MAT.")
    ws.cell(row=5, column=10, value="Total")
    ws.cell(row=5, column=11, value="M. O.")
    ws.cell(row=5, column=12, value="MAT.")
    ws.cell(row=5, column=13, value="Total")

    # Item 1 (Pai)
    ws.cell(row=6, column=1, value=" 1 ")
    ws.cell(row=6, column=4, value="ADMINISTRAÇÃO DA OBRA")
    ws.cell(row=6, column=13, value=15000.00)

    # Item 1.1 (Filho)
    ws.cell(row=7, column=1, value=" 1.1 ")
    ws.cell(row=7, column=2, value="CPU 01")
    ws.cell(row=7, column=3, value="Próprio")
    ws.cell(row=7, column=4, value="Engenheiro Fiscal")
    ws.cell(row=7, column=5, value="UN")
    ws.cell(row=7, column=6, value=1)
    ws.cell(row=7, column=7, value=10000.00)
    ws.cell(row=7, column=8, value=12000.00) # MO
    ws.cell(row=7, column=9, value=0.00)     # MAT
    ws.cell(row=7, column=10, value=12000.00) # Unit com BDI
    ws.cell(row=7, column=13, value=12000.00)

    # Item 1.2 (Filho)
    ws.cell(row=8, column=1, value=" 1.2 ")
    ws.cell(row=8, column=2, value="CPU 02")
    ws.cell(row=8, column=3, value="Próprio")
    ws.cell(row=8, column=4, value="Placa de Obra")
    ws.cell(row=8, column=5, value="m²")
    ws.cell(row=8, column=6, value=3)
    ws.cell(row=8, column=7, value=800.00)
    ws.cell(row=8, column=8, value=200.00)
    ws.cell(row=8, column=9, value=800.00)
    ws.cell(row=8, column=10, value=1000.00) # Unit com BDI
    ws.cell(row=8, column=13, value=3000.00)

    # Item 2 (Pai)
    ws.cell(row=9, column=1, value=" 2 ")
    ws.cell(row=9, column=4, value="FUNDAÇÕES")
    ws.cell(row=9, column=13, value=50000.00)

    # Item 2.1 (Filho)
    ws.cell(row=10, column=1, value=" 2.1 ")
    ws.cell(row=10, column=2, value="98525")
    ws.cell(row=10, column=3, value="SINAPI")
    ws.cell(row=10, column=4, value="Escavação mecânica")
    ws.cell(row=10, column=5, value="m³")
    ws.cell(row=10, column=6, value=500)
    ws.cell(row=10, column=10, value=100.00)
    ws.cell(row=10, column=13, value=50000.00)

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream.getvalue()


class OrcamentoImporterTests(TestCase):
    def setUp(self):
        self.emp_user = Usuario.objects.create_user(
            username='11222333000199', password='Password123!', nome='Construtora Delta', tipo='empresa'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user, cnpj='11222333000199', razao_social='Delta LTDA'
        )
        self.obra = Obra.objects.create(
            nome='Obra Teste Orçamento',
            numero_contrato='001/2026',
            numero_processo='23081.0001/2026',
            objeto_contratado='Reforma geral',
            endereco='Campus UFSM',
            area_total=Decimal('1000.00'),
            valor_contrato=Decimal('65000.00'),
            empresa=self.empresa
        )

    def test_importar_orcamento_excel(self):
        excel_bytes = _create_sample_excel_bytes()
        importer = OrcamentoImporter(io.BytesIO(excel_bytes))
        relatorio = importer.importar(self.obra, 'orcamento_teste.xlsx')

        self.assertEqual(relatorio['itens_importados'], 5)
        self.assertEqual(relatorio['bdi'], 0.20)

        orcamento = self.obra.orcamento
        self.assertIsNotNone(orcamento)
        self.assertEqual(orcamento.itens.count(), 5)

        # Verifica hierarquia
        item_pai_1 = orcamento.itens.get(codigo='1')
        self.assertTrue(item_pai_1.eh_item_pai)
        self.assertIsNone(item_pai_1.item_pai)

        item_filho_11 = orcamento.itens.get(codigo='1.1')
        self.assertFalse(item_filho_11.eh_item_pai)
        self.assertEqual(item_filho_11.item_pai, item_pai_1)
        self.assertEqual(item_filho_11.quantidade_contratada, Decimal('1.0000'))
        self.assertEqual(item_filho_11.valor_unitario, Decimal('12000.0000'))

        item_filho_12 = orcamento.itens.get(codigo='1.2')
        self.assertEqual(item_filho_12.item_pai, item_pai_1)
        self.assertEqual(item_filho_12.quantidade_contratada, Decimal('3.0000'))
        self.assertEqual(item_filho_12.valor_unitario, Decimal('1000.0000'))

        item_pai_2 = orcamento.itens.get(codigo='2')
        item_filho_21 = orcamento.itens.get(codigo='2.1')
        self.assertEqual(item_filho_21.item_pai, item_pai_2)

    def test_substituicao_orcamento(self):
        excel_bytes = _create_sample_excel_bytes()
        importer1 = OrcamentoImporter(io.BytesIO(excel_bytes))
        importer1.importar(self.obra, 'primeiro.xlsx')

        # Sem substituir=True deve gerar erro
        importer2 = OrcamentoImporter(io.BytesIO(excel_bytes))
        with self.assertRaises(ValueError):
            importer2.importar(self.obra, 'segundo.xlsx', substituir=False)

        # Com substituir=True deve recriar
        relatorio = importer2.importar(self.obra, 'segundo.xlsx', substituir=True)
        self.assertEqual(relatorio['itens_importados'], 5)


class OrcamentoAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()

        self.proinfra = Usuario.objects.create_superuser(
            username='admin_orc', password='AdminPassword123!', nome='Admin Orçamentos'
        )

        self.eng_user = Usuario.objects.create_user(
            username='3333333', password='EngPassword123!', nome='Fiscal Vinculado', tipo='engenheiro'
        )
        self.engenheiro = Engenheiro.objects.create(usuario=self.eng_user, siape='3333333')

        self.emp_user = Usuario.objects.create_user(
            username='99999999000199', password='EmpPassword123!', nome='Empresa Beta', tipo='empresa'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user, cnpj='99999999000199', razao_social='Empresa Beta LTDA'
        )

        self.obra = Obra.objects.create(
            nome='Obra API Orçamento',
            numero_contrato='002/2026',
            numero_processo='23081.0002/2026',
            objeto_contratado='Reforma',
            endereco='Campus UFSM',
            area_total=Decimal('500.00'),
            valor_contrato=Decimal('100000.00'),
            empresa=self.empresa
        )
        self.obra.engenheiros.add(self.engenheiro)

    def test_importar_orcamento_api(self):
        self.client.force_authenticate(user=self.proinfra)
        excel_content = _create_sample_excel_bytes()
        file = SimpleUploadedFile("orcamento.xlsx", excel_content, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        response = self.client.post(f'/api/v1/obras/{self.obra.id}/orcamento/importar/', {
            'arquivo': file
        }, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'success')
        self.assertEqual(response.data['relatorio']['itens_importados'], 5)

    def test_reajuste_calculo_dinamico(self):
        self.client.force_authenticate(user=self.proinfra)
        excel_content = _create_sample_excel_bytes()
        file = SimpleUploadedFile("orcamento.xlsx", excel_content, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.client.post(f'/api/v1/obras/{self.obra.id}/orcamento/importar/', {'arquivo': file}, format='multipart')

        orcamento = self.obra.orcamento
        item_12 = orcamento.itens.get(codigo='1.2')
        self.assertEqual(item_12.valor_unitario, Decimal('1000.0000'))
        self.assertEqual(item_12.valor_unitario_reajustado, Decimal('1000.0000'))

        # Configura reajuste de 10% (em separado, sem alterar preços unitários da planilha inicial)
        ontem = datetime.date.today() - datetime.timedelta(days=1)
        response_reajuste = self.client.patch(f'/api/v1/obras/{self.obra.id}/orcamento/reajuste/', {
            'reajuste_percentual': '0.1000',
            'reajuste_data_base': str(ontem),
            'reajuste_valor_previsto': '5000.00',
        })
        self.assertEqual(response_reajuste.status_code, status.HTTP_200_OK)

        item_12.refresh_from_db()
        # Regra UFSM: reajuste NÃO incide sobre a planilha inicialmente importada
        self.assertEqual(item_12.valor_unitario, Decimal('1000.0000'))
        self.assertEqual(item_12.valor_unitario_reajustado, Decimal('1000.0000'))

        # Demonstrativo em separado retorna os parâmetros configurados
        res_demo = self.client.get(f'/api/v1/obras/{self.obra.id}/orcamento/reajuste-demonstrativo/')
        self.assertEqual(res_demo.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(res_demo.data['reajuste_percentual'])), Decimal('0.1000'))
        self.assertEqual(Decimal(str(res_demo.data['reajuste_valor_previsto'])), Decimal('5000.00'))

    def test_resumo_orcamento(self):
        self.client.force_authenticate(user=self.eng_user)
        excel_content = _create_sample_excel_bytes()
        file = SimpleUploadedFile("orcamento.xlsx", excel_content, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.client.post(f'/api/v1/obras/{self.obra.id}/orcamento/importar/', {'arquivo': file}, format='multipart')

        res_resumo = self.client.get(f'/api/v1/obras/{self.obra.id}/orcamento/resumo/')
        self.assertEqual(res_resumo.status_code, status.HTTP_200_OK)
        # Resumo deve conter apenas itens folha (1.1, 1.2, 2.1)
        codigos = [it['codigo'] for it in res_resumo.data]
        self.assertEqual(codigos, ['1.1', '1.2', '2.1'])

    def test_excluir_orcamento_e_protecao_medicao_aprovada(self):
        from apps.medicoes.models import Medicao, ItemMedicao
        self.client.force_authenticate(user=self.eng_user)
        excel_content = _create_sample_excel_bytes()
        file = SimpleUploadedFile("orcamento.xlsx", excel_content, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.client.post(f'/api/v1/obras/{self.obra.id}/orcamento/importar/', {'arquivo': file}, format='multipart')

        # Com medição aprovada, deve bloquear a exclusão
        orcamento = self.obra.orcamento
        item_folha = orcamento.itens.filter(eh_item_pai=False).first()
        medicao = Medicao.objects.create(obra=self.obra, empresa=self.empresa, numero=1, status='aprovada')
        ItemMedicao.objects.create(medicao=medicao, item_orcamento=item_folha, quantidade=Decimal('1.0000'))

        res_block = self.client.delete(f'/api/v1/obras/{self.obra.id}/orcamento/')
        self.assertEqual(res_block.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Orcamento.objects.filter(obra=self.obra).exists())

        # Mudando medição para rascunho, engenheiro vinculado deve conseguir excluir o orçamento
        medicao.status = 'rascunho'
        medicao.save()
        res_del = self.client.delete(f'/api/v1/obras/{self.obra.id}/orcamento/')
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Orcamento.objects.filter(obra=self.obra).exists())

    def test_importar_orcamento_multinivel_subtitulos_12col_e_rodape_bdi(self):
        """
        Testa planilha no layout de 12 colunas (sem 'Valor Unit' sem BDI separado),
        com subtítulos de 2º nível (15.1 PINTURA INTERNA, 15.2 PINTURA EXTERNA),
        células multilinhas ('4161\\n(16.8%)'), BDI numérico 0.2236 ao lado de Encargos 112,88%,
        e quadro de Composição de BDI no rodapé que NÃO deve ser importado.
        """
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "ORÇAMENTO SINTÉTICO"

        # Metadados com Encargos Sociais antes do BDI
        ws.cell(row=1, column=1, value="Obra")
        ws.cell(row=1, column=5, value="B.D.I.")
        ws.cell(row=1, column=9, value="Encargos Sociais")
        ws.cell(row=2, column=1, value="PAVILHÃO 62")
        ws.cell(row=2, column=5, value=0.2236)
        ws.cell(row=2, column=9, value="Não Desonerado: Horista: 112,88%\nMensalista: 70,24%")

        # Cabeçalho de 12 colunas (igual debug_orc_Orçamento sintético e bdi discriminado.xlsx)
        ws.cell(row=4, column=1, value="Item")
        ws.cell(row=4, column=2, value="Código")
        ws.cell(row=4, column=3, value="Banco")
        ws.cell(row=4, column=4, value="Descrição")
        ws.cell(row=4, column=5, value="Und")
        ws.cell(row=4, column=6, value="Quant.")
        ws.cell(row=4, column=7, value="Valor Unit com BDI")
        ws.cell(row=4, column=10, value="Total")

        ws.cell(row=5, column=7, value="M. O.")
        ws.cell(row=5, column=8, value="MAT.")
        ws.cell(row=5, column=9, value="Total")
        ws.cell(row=5, column=10, value="M. O.")
        ws.cell(row=5, column=11, value="MAT.")
        ws.cell(row=5, column=12, value="Total")

        # Item 2 com subitem 2.6 contendo string multilinha
        ws.cell(row=6, column=1, value="2")
        ws.cell(row=6, column=4, value="SERVIÇOS INICIAIS")
        ws.cell(row=6, column=12, value=4161.00)

        ws.cell(row=7, column=1, value="2.6")
        ws.cell(row=7, column=2, value="103689")
        ws.cell(row=7, column=3, value="SINAPI")
        ws.cell(row=7, column=4, value="FORNECIMENTO E INSTALAÇÃO DE PLACA DE OBRA")
        ws.cell(row=7, column=5, value="m²")
        ws.cell(row=7, column=6, value=1)
        ws.cell(row=7, column=7, value=161.00)
        ws.cell(row=7, column=8, value=4000.00)
        ws.cell(row=7, column=9, value="4161\n(16.8%)")
        ws.cell(row=7, column=12, value=4161.00)

        # Item 15 (Pai nível 1)
        ws.cell(row=8, column=1, value="15")
        ws.cell(row=8, column=4, value="PINTURA")
        ws.cell(row=8, column=12, value=4854.40)

        # Subtítulo 15.1 (Pai nível 2 - subtítulo sem valores unitários)
        ws.cell(row=9, column=1, value="15.1")
        ws.cell(row=9, column=4, value="PINTURA INTERNA")
        ws.cell(row=9, column=12, value=3854.40)

        # Sub-subitem 15.1.1 (Folha nível 3)
        ws.cell(row=10, column=1, value="15.1.1")
        ws.cell(row=10, column=2, value="88485")
        ws.cell(row=10, column=3, value="SINAPI")
        ws.cell(row=10, column=4, value="FUNDO SELADOR ACRÍLICO AMBIENTES INTERNOS")
        ws.cell(row=10, column=5, value="m²")
        ws.cell(row=10, column=6, value=214.28)
        ws.cell(row=10, column=7, value=2.00)
        ws.cell(row=10, column=8, value=2.00)
        ws.cell(row=10, column=9, value=4.00)
        ws.cell(row=10, column=12, value=857.12)

        # Sub-subitem 15.1.2 (Folha nível 3)
        ws.cell(row=11, column=1, value="15.1.2")
        ws.cell(row=11, column=2, value="104641")
        ws.cell(row=11, column=3, value="SINAPI")
        ws.cell(row=11, column=4, value="PINTURA LÁTEX ACRÍLICA PREMIUM AMBIENTES INTERNOS")
        ws.cell(row=11, column=5, value="m²")
        ws.cell(row=11, column=6, value=149.864)
        ws.cell(row=11, column=7, value=10.00)
        ws.cell(row=11, column=8, value=10.00)
        ws.cell(row=11, column=9, value=20.00)
        ws.cell(row=11, column=12, value=2997.28)

        # Subtítulo 15.2 (Pai nível 2)
        ws.cell(row=12, column=1, value="15.2")
        ws.cell(row=12, column=4, value="PINTURA EXTERNA")
        ws.cell(row=12, column=12, value=1000.00)

        # Sub-subitem 15.2.1 (Folha nível 3)
        ws.cell(row=13, column=1, value="15.2.1")
        ws.cell(row=13, column=2, value="88484")
        ws.cell(row=13, column=3, value="SINAPI")
        ws.cell(row=13, column=4, value="PINTURA EXTERNA ACRÍLICA")
        ws.cell(row=13, column=5, value="m²")
        ws.cell(row=13, column=6, value=50.0)
        ws.cell(row=13, column=7, value=10.00)
        ws.cell(row=13, column=8, value=10.00)
        ws.cell(row=13, column=9, value=20.00)
        ws.cell(row=13, column=12, value=1000.00)

        # Rodapé de Totais e Quadro de Composição de BDI (NÃO deve ser importado como itens 1..3)
        ws.cell(row=14, column=9, value="Totais ->")
        ws.cell(row=14, column=12, value=9015.40)
        ws.cell(row=16, column=1, value="COMPOSIÇÃO DA TAXA DE BENEFÍCIOS E DESPESAS INDIRETAS - BDI")
        ws.cell(row=17, column=1, value="1")
        ws.cell(row=17, column=4, value="Administração Central")
        ws.cell(row=18, column=1, value="2")
        ws.cell(row=18, column=4, value="Seguro e Garantia")

        stream = io.BytesIO()
        wb.save(stream)
        stream.seek(0)

        self.client.force_authenticate(user=self.eng_user)
        file = SimpleUploadedFile(
            "orcamento_multinivel.xlsx",
            stream.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        res = self.client.post(f'/api/v1/obras/{self.obra.id}/orcamento/importar/', {'arquivo': file}, format='multipart')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertAlmostEqual(res.data['relatorio']['bdi'], 0.2236, places=4)
        # Apenas 8 linhas do orçamento real (2, 2.6, 15, 15.1, 15.1.1, 15.1.2, 15.2, 15.2.1)
        self.assertEqual(res.data['relatorio']['itens_importados'], 8)

        orcamento = self.obra.orcamento
        item_26 = orcamento.itens.get(codigo='2.6')
        self.assertFalse(item_26.eh_item_pai)
        self.assertEqual(item_26.valor_unitario, Decimal('4161.0000'))
        self.assertEqual(item_26.valor_unitario_mo, Decimal('161.0000'))
        self.assertEqual(item_26.valor_unitario_mat, Decimal('4000.0000'))

        item_15 = orcamento.itens.get(codigo='15')
        item_15_1 = orcamento.itens.get(codigo='15.1')
        item_15_1_1 = orcamento.itens.get(codigo='15.1.1')
        item_15_1_2 = orcamento.itens.get(codigo='15.1.2')
        item_15_2 = orcamento.itens.get(codigo='15.2')

        # 15, 15.1 e 15.2 devem ser itens pai (título e subtítulos)
        self.assertTrue(item_15.eh_item_pai)
        self.assertTrue(item_15_1.eh_item_pai)
        self.assertTrue(item_15_2.eh_item_pai)
        self.assertFalse(item_15_1_1.eh_item_pai)
        self.assertFalse(item_15_1_2.eh_item_pai)

        # Hierarquia de FKs
        self.assertEqual(item_15_1.item_pai, item_15)
        self.assertEqual(item_15_1_1.item_pai, item_15_1)
        self.assertEqual(item_15_1_2.item_pai, item_15_1)

        # Somatórios exatos recursivos em qualquer nível
        self.assertEqual(item_15_1.valor_total_base, Decimal('3854.4000'))
        self.assertEqual(item_15_2.valor_total_base, Decimal('1000.0000'))
        self.assertEqual(item_15.valor_total_base, Decimal('4854.4000'))

        # Total geral do orçamento (sem duplicar pais e subtítulos): 4161 + 4854.40 = 9015.40
        res_orc = self.client.get(f'/api/v1/obras/{self.obra.id}/orcamento/')
        self.assertEqual(Decimal(str(res_orc.data['valor_total_base'])), Decimal('9015.4000'))

        # Resumo com incluir_pais=true deve retornar todos os 8 itens na ordem correta
        res_resumo_all = self.client.get(f'/api/v1/obras/{self.obra.id}/orcamento/resumo/?incluir_pais=true')
        self.assertEqual(len(res_resumo_all.data), 8)
        item_15_1_resumo = next(i for i in res_resumo_all.data if i['codigo'] == '15.1')
        self.assertTrue(item_15_1_resumo['eh_item_pai'])
        self.assertEqual(Decimal(str(item_15_1_resumo['valor_total_reajustado'])), Decimal('3854.4000'))

    def test_aditivos_em_separado_e_sync_numero_aditivos(self):
        self.client.force_authenticate(user=self.proinfra)

        # Atualizar obra com numero_aditivos = 2 deve gerar Aditivo 01 e Aditivo 02 automaticamente
        self.obra.numero_aditivos = 2
        self.obra.save()
        aditivos = Orcamento.objects.filter(obra=self.obra, tipo=Orcamento.TIPO_ADITIVO).order_by('numero_aditivo')
        self.assertEqual(aditivos.count(), 2)
        self.assertEqual(aditivos[0].titulo_exibicao, 'Aditivo 01')
        self.assertEqual(aditivos[1].titulo_exibicao, 'Aditivo 02')

        # Importa planilha Original e depois planilha específica no Aditivo 01
        excel_orig = _create_sample_excel_bytes()
        res_orig = self.client.post(f'/api/v1/obras/{self.obra.id}/orcamento/importar/', {
            'arquivo': SimpleUploadedFile('orig.xlsx', excel_orig, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        }, format='multipart')
        self.assertEqual(res_orig.status_code, status.HTTP_201_CREATED)

        excel_ad1 = _create_sample_excel_bytes()
        res_ad1 = self.client.post(f'/api/v1/obras/{self.obra.id}/orcamento/importar/', {
            'orcamento_id': aditivos[0].id,
            'arquivo': SimpleUploadedFile('aditivo_01.xlsx', excel_ad1, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        }, format='multipart')
        self.assertEqual(res_ad1.status_code, status.HTTP_201_CREATED)

        # Lista completa retorna Original + Aditivo 01 + Aditivo 02 em separado
        res_lista = self.client.get(f'/api/v1/obras/{self.obra.id}/orcamentos/')
        self.assertEqual(res_lista.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_lista.data), 3)
        self.assertEqual(res_lista.data[0]['tipo'], 'original')
        self.assertEqual(res_lista.data[1]['tipo'], 'aditivo')
        self.assertEqual(res_lista.data[1]['numero_aditivo'], 1)

        # Excluir Aditivo 02 sincroniza numero_aditivos para 1
        res_del = self.client.delete(f'/api/v1/orcamentos/{aditivos[1].id}/')
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        self.obra.refresh_from_db()
        self.assertEqual(self.obra.numero_aditivos, 1)


