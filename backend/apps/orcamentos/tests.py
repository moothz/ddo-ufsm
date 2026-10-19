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

        # Aplica reajuste de 10% com data-base anterior a hoje
        ontem = datetime.date.today() - datetime.timedelta(days=1)
        response_reajuste = self.client.patch(f'/api/v1/obras/{self.obra.id}/orcamento/reajuste/', {
            'reajuste_percentual': '0.1000',
            'reajuste_data_base': str(ontem)
        })
        self.assertEqual(response_reajuste.status_code, status.HTTP_200_OK)

        item_12.refresh_from_db()
        # O valor base NUNCA é alterado no banco
        self.assertEqual(item_12.valor_unitario, Decimal('1000.0000'))
        # O valor reajustado é calculado dinamicamente: 1000 * 1.10 = 1100
        self.assertEqual(item_12.valor_unitario_reajustado, Decimal('1100.0000'))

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

