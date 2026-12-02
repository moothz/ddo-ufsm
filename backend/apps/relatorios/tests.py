import io
from decimal import Decimal
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template.loader import render_to_string
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import Empresa, Engenheiro
from apps.obras.models import Obra
from apps.vistorias.models import Vistoria, FotoVistoria
from apps.relatorios.utils import obter_brasao_ufsm_base64

Usuario = get_user_model()


def _criar_imagem_bytes(width, height, color=(33, 55, 107)):
    buf = io.BytesIO()
    img = Image.new('RGB', (width, height), color)
    img.save(buf, format='JPEG')
    buf.seek(0)
    return buf.getvalue()


class RelatoriosPDFTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.eng_user = Usuario.objects.create_user(
            username='6661111', password='Password123!', nome='Fiscal PDF', tipo='engenheiro'
        )
        self.engenheiro = Engenheiro.objects.create(usuario=self.eng_user, siape='6661111')

        self.emp_user = Usuario.objects.create_user(
            username='44555666000177', password='Password123!', nome='Empresa PDF', tipo='empresa'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.emp_user, cnpj='44555666000177', razao_social='Empresa PDF LTDA'
        )
        self.obra = Obra.objects.create(
            nome='Obra PDF Teste',
            numero_contrato='030/2026',
            numero_processo='23081.0030/2026',
            objeto_contratado='Construção civil PDF',
            endereco='Campus UFSM',
            area_total=Decimal('300.00'),
            valor_contrato=Decimal('150000.00'),
            empresa=self.empresa,
        )
        self.obra.engenheiros.add(self.engenheiro)

    def test_brasao_ufsm_presente_e_pdf_vistoria_com_fotos_grandes(self):
        brasao = obter_brasao_ufsm_base64()
        self.assertTrue(brasao.startswith('data:image/png;base64,'))

        vistoria = Vistoria.objects.create(
            obra=self.obra,
            engenheiro=self.engenheiro,
            tipo=Vistoria.TIPO_ORDINARIA,
            descricao='Vistoria com fotos de alta resolução paisagem e retrato.',
        )
        FotoVistoria.objects.create(
            vistoria=vistoria,
            arquivo=SimpleUploadedFile('paisagem.jpg', _criar_imagem_bytes(3200, 1800), content_type='image/jpeg'),
            legenda='Foto paisagem ampla',
            ordem=0,
        )
        FotoVistoria.objects.create(
            vistoria=vistoria,
            arquivo=SimpleUploadedFile('retrato.jpg', _criar_imagem_bytes(1800, 3200), content_type='image/jpeg'),
            legenda='Foto retrato alta',
            ordem=1,
        )
        FotoVistoria.objects.create(
            vistoria=vistoria,
            arquivo=SimpleUploadedFile('extra.jpg', _criar_imagem_bytes(2400, 1600), content_type='image/jpeg'),
            legenda='Foto ímpar final',
            ordem=2,
        )

        # Verifica HTML renderizado com table-layout: fixed e max-width em mm
        html = render_to_string('relatorios/vistoria.html', {
            'obra': self.obra,
            'vistoria': vistoria,
            'fotos_base64': [{'data_uri': brasao, 'legenda': 'Teste'}],
            'logo_ufsm_base64': brasao,
            'data_emissao': '17/11/2026',
        })
        self.assertIn('table-layout: fixed', html)
        self.assertIn('max-width: 80mm', html)
        self.assertIn(brasao[:40], html)

        self.client.force_authenticate(user=self.eng_user)
        res = self.client.get(f'/api/v1/vistorias/{vistoria.id}/relatorios/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res['Content-Type'], 'application/pdf')
        self.assertTrue(res.content.startswith(b'%PDF'))

    def test_logo_empresa_nos_relatorios_diario_e_medicoes(self):
        from apps.diarios.models import Diario
        from apps.medicoes.models import Medicao
        from apps.relatorios.utils import obter_imagem_base64

        self.empresa.logo = SimpleUploadedFile(
            'logo_empresa.jpg',
            _criar_imagem_bytes(300, 120, color=(200, 50, 50)),
            content_type='image/jpeg',
        )
        self.empresa.save()

        logo_b64 = obter_imagem_base64(self.empresa.logo)
        self.assertTrue(logo_b64.startswith('data:image/'))

        html_base = render_to_string('relatorios/base_relatorio.html', {
            'obra': self.obra,
            'logo_ufsm_base64': obter_brasao_ufsm_base64(),
            'logo_empresa_base64': logo_b64,
            'data_emissao': '17/11/2026',
        })
        self.assertIn('alt="Logo da Empresa"', html_base)

        Diario.objects.create(obra=self.obra, empresa=self.empresa, descricao='Diário com logo')
        Medicao.objects.create(obra=self.obra, empresa=self.empresa)

        self.client.force_authenticate(user=self.eng_user)
        res_diario = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/diario-obras/')
        self.assertEqual(res_diario.status_code, status.HTTP_200_OK)
        self.assertEqual(res_diario['Content-Type'], 'application/pdf')

        res_med = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/medicoes/')
        self.assertEqual(res_med.status_code, status.HTTP_200_OK)
        self.assertEqual(res_med['Content-Type'], 'application/pdf')

    def test_relatorio_mensagens_obra_pdf_e_isolamento(self):
        from apps.obras.models import MensagemObra

        MensagemObra.objects.create(
            obra=self.obra,
            canal=MensagemObra.CANAL_EMPRESA,
            autor=self.eng_user,
            texto='Favor providenciar ajuste no canteiro até sexta-feira.',
        )
        MensagemObra.objects.create(
            obra=self.obra,
            canal=MensagemObra.CANAL_EMPRESA,
            autor=self.emp_user,
            texto='Ciente, equipe acionada para execução amanhã.',
        )
        MensagemObra.objects.create(
            obra=self.obra,
            canal=MensagemObra.CANAL_FISCAIS,
            autor=self.eng_user,
            texto='Anotação interna exclusiva da fiscalização.',
        )

        # Engenheiro pode exportar ambos os canais
        self.client.force_authenticate(user=self.eng_user)
        res_emp = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/mensagens/?canal=empresa&download=true')
        self.assertEqual(res_emp.status_code, status.HTTP_200_OK)
        self.assertEqual(res_emp['Content-Type'], 'application/pdf')
        self.assertTrue(res_emp.content.startswith(b'%PDF'))

        res_fisc = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/mensagens/?canal=fiscais')
        self.assertEqual(res_fisc.status_code, status.HTTP_200_OK)
        self.assertEqual(res_fisc['Content-Type'], 'application/pdf')

        # Empresa vinculada pode exportar canal 'empresa', mas NÃO canal 'fiscais'
        self.client.force_authenticate(user=self.emp_user)
        res_emp_ok = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/mensagens/?canal=empresa')
        self.assertEqual(res_emp_ok.status_code, status.HTTP_200_OK)
        self.assertEqual(res_emp_ok['Content-Type'], 'application/pdf')

        res_emp_forbidden = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/mensagens/?canal=fiscais')
        self.assertEqual(res_emp_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Outra empresa não pode acessar relatórios desta obra
        outra_user = Usuario.objects.create_user(
            username='99999999000199',
            nome='Outra Construtora',
            tipo='empresa',
        )
        Empresa.objects.create(usuario=outra_user, cnpj='99999999000199', razao_social='Outra Construtora Ltda')
        self.client.force_authenticate(user=outra_user)
        res_outra = self.client.get(f'/api/v1/obras/{self.obra.id}/relatorios/mensagens/?canal=empresa')
        self.assertEqual(res_outra.status_code, status.HTTP_403_FORBIDDEN)

