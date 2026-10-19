import io
from decimal import Decimal
import openpyxl
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from apps.accounts.models import Engenheiro, Empresa
from apps.obras.models import Obra
from apps.cronogramas.models import Cronograma

Usuario = get_user_model()


def _create_sample_cronograma_bytes():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Cronograma"

    ws.cell(row=1, column=1, value="CRONOGRAMA FÍSICO-FINANCEIRO")
    ws.cell(row=4, column=1, value="Item")
    ws.cell(row=4, column=2, value="Descrição")
    ws.cell(row=4, column=3, value="Total")
    ws.cell(row=4, column=4, value="30 DIAS")
    ws.cell(row=4, column=5, value="60 DIAS")

    ws.cell(row=5, column=1, value="1")
    ws.cell(row=5, column=2, value="FUNDAÇÕES E ESTRUTURA")
    ws.cell(row=5, column=3, value="100,00%\n50.000,00")
    ws.cell(row=5, column=4, value="60,00%\n30.000,00")
    ws.cell(row=5, column=5, value="40,00%\n20.000,00")

    ws.cell(row=6, column=1, value="Porcentagem")
    ws.cell(row=6, column=4, value="60,00%")
    ws.cell(row=6, column=5, value="40,00%")

    ws.cell(row=7, column=1, value="Custo")
    ws.cell(row=7, column=4, value="30.000,00")
    ws.cell(row=7, column=5, value="20.000,00")

    ws.cell(row=8, column=1, value="Porcentagem Acumulado")
    ws.cell(row=8, column=4, value="60,00%")
    ws.cell(row=8, column=5, value="100,00%")

    ws.cell(row=9, column=1, value="Custo Acumulado")
    ws.cell(row=9, column=4, value="30.000,00")
    ws.cell(row=9, column=5, value="50.000,00")

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream.getvalue()


class CronogramaAPITests(APITestCase):
    def setUp(self):
        self.client = APIClient()

        self.eng_vinculado_user = Usuario.objects.create_user(
            username='4445556', password='Password123!', nome='Eng Vinculado Crono', tipo='engenheiro'
        )
        self.eng_vinculado = Engenheiro.objects.create(usuario=self.eng_vinculado_user, siape='4445556')

        self.eng_outro_user = Usuario.objects.create_user(
            username='7778889', password='Password123!', nome='Eng Outro Crono', tipo='engenheiro'
        )
        self.eng_outro = Engenheiro.objects.create(usuario=self.eng_outro_user, siape='7778889')

        self.emp_user = Usuario.objects.create_user(
            username='12345678000188', password='Password123!', nome='Empresa Crono', tipo='empresa'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user, cnpj='12345678000188', razao_social='Empresa Crono LTDA'
        )

        self.obra = Obra.objects.create(
            nome='Obra Cronograma Teste',
            numero_contrato='010/2026',
            numero_processo='23081.0010/2026',
            objeto_contratado='Construção de bloco',
            endereco='Campus UFSM',
            area_total=Decimal('800.00'),
            valor_contrato=Decimal('50000.00'),
            empresa=self.empresa,
        )
        self.obra.engenheiros.add(self.eng_vinculado)

    def test_engenheiro_vinculado_importa_e_baixa_cronograma(self):
        # Engenheiro não vinculado é bloqueado ao importar
        self.client.force_authenticate(user=self.eng_outro_user)
        excel_bytes = _create_sample_cronograma_bytes()
        file1 = SimpleUploadedFile("cronograma.xlsx", excel_bytes, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        res_forbidden = self.client.post(f'/api/v1/obras/{self.obra.id}/cronograma/importar/', {'arquivo': file1}, format='multipart')
        self.assertEqual(res_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Engenheiro vinculado importa com sucesso
        self.client.force_authenticate(user=self.eng_vinculado_user)
        file2 = SimpleUploadedFile("cronograma.xlsx", excel_bytes, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        res_ok = self.client.post(f'/api/v1/obras/{self.obra.id}/cronograma/importar/', {'arquivo': file2}, format='multipart')
        self.assertEqual(res_ok.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Cronograma.objects.filter(obra=self.obra).exists())

        # Download da planilha do cronograma via endpoint dedicado
        res_dl = self.client.get(f'/api/v1/obras/{self.obra.id}/cronograma/download/')
        self.assertEqual(res_dl.status_code, status.HTTP_200_OK)
        self.assertEqual(
            res_dl['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        self.assertTrue(len(res_dl.content) > 100)

        # Fallback: mesmo sem arquivo_original, gera planilha XLSX válida a partir dos itens
        crono = self.obra.cronograma
        crono.arquivo_original = None
        crono.save()
        res_fallback = self.client.get(f'/api/v1/obras/{self.obra.id}/cronograma/download/')
        self.assertEqual(res_fallback.status_code, status.HTTP_200_OK)
        wb_dl = openpyxl.load_workbook(io.BytesIO(res_fallback.content))
        self.assertEqual(wb_dl.active.title, 'Cronograma Físico-Financeiro')
