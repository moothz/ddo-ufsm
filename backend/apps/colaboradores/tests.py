from django.test import TestCase
from apps.accounts.models import Usuario, Empresa
from apps.obras.models import Obra
from apps.colaboradores.models import Colaborador
from decimal import Decimal
import datetime


class ColaboradorVinculacaoTestCase(TestCase):
    def setUp(self):
        self.user_empresa = Usuario.objects.create_user(
            username='empresa_teste',
            email='empresa@teste.com',
            tipo='empresa',
            nome='Empresa Teste LTDA'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.user_empresa,
            cnpj='12345678000199',
            razao_social='Empresa Teste LTDA'
        )
        self.obra1 = Obra.objects.create(
            id_obra='001/2026',
            nome='Obra 1',
            objeto_contratado='Construção Bloco 1',
            empresa=self.empresa,
            cnpj_empresa=self.empresa.cnpj,
            valor_contrato=Decimal('100000.00'),
            area_total=Decimal('500.00'),
            data_inicio=datetime.date.today(),
            previsao_termino=datetime.date.today() + datetime.timedelta(days=180)
        )
        self.obra2 = Obra.objects.create(
            id_obra='002/2026',
            nome='Obra 2',
            objeto_contratado='Reforma Bloco 2',
            empresa=self.empresa,
            cnpj_empresa=self.empresa.cnpj,
            valor_contrato=Decimal('50000.00'),
            area_total=Decimal('250.00'),
            data_inicio=datetime.date.today(),
            previsao_termino=datetime.date.today() + datetime.timedelta(days=90)
        )

    def test_colaborador_em_todas_as_obras_quando_sem_vinculo(self):
        colab_geral = Colaborador.objects.create(
            empresa=self.empresa,
            nome='Mestre João',
            cargo='Mestre de Obras',
            ativo=True
        )
        self.assertEqual(colab_geral.obras.count(), 0)
        self.assertTrue(colab_geral.ativo)

    def test_colaborador_vinculado_a_obra_especifica(self):
        colab_especifico = Colaborador.objects.create(
            empresa=self.empresa,
            nome='Pedreiro Carlos',
            cargo='Pedreiro',
            ativo=True
        )
        colab_especifico.obras.add(self.obra1)
        self.assertEqual(colab_especifico.obras.count(), 1)
        self.assertIn(self.obra1, colab_especifico.obras.all())
        self.assertNotIn(self.obra2, colab_especifico.obras.all())

    def test_colaborador_inativo(self):
        colab_inativo = Colaborador.objects.create(
            empresa=self.empresa,
            nome='Servente Pedro',
            cargo='Servente',
            ativo=False
        )
        self.assertFalse(colab_inativo.ativo)
