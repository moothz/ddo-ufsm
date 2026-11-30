from decimal import Decimal
import datetime
from django.utils import timezone
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from apps.accounts.models import Usuario, Empresa, Engenheiro
from apps.obras.models import Obra
from apps.diarios.models import Diario


class DiarioPermissoesTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

        # Usuário Empresa
        self.user_empresa = Usuario.objects.create_user(
            username='empresa_diario',
            email='diario@empresa.com',
            tipo='empresa',
            nome='Empresa Diários LTDA'
        )
        self.empresa = Empresa.objects.create(
            usuario=self.user_empresa,
            cnpj='98765432000188',
            razao_social='Empresa Diários LTDA'
        )

        # Usuário Engenheiro
        self.user_eng = Usuario.objects.create_user(
            username='eng_fiscal',
            email='eng@ufsm.br',
            tipo='engenheiro',
            nome='Engenheiro Fiscal'
        )
        self.engenheiro = Engenheiro.objects.create(
            usuario=self.user_eng,
            siape='1982736'
        )

        # Obra vinculada
        self.obra = Obra.objects.create(
            id_obra='099/2026',
            nome='Construção Laboratório',
            objeto_contratado='Construção de Laboratório Central',
            empresa=self.empresa,
            cnpj_empresa=self.empresa.cnpj,
            valor_contrato=Decimal('200000.00'),
            area_total=Decimal('600.00'),
            data_inicio=datetime.date.today() - datetime.timedelta(days=30),
            previsao_termino=datetime.date.today() + datetime.timedelta(days=150)
        )
        self.obra.engenheiros.add(self.engenheiro)

    def test_criar_diario_com_data_retroativa_e_clima(self):
        self.client.force_authenticate(user=self.user_empresa)
        data_passada = (timezone.now() - datetime.timedelta(days=5)).isoformat()
        
        response = self.client.post('/api/v1/diarios/', {
            'obra': self.obra.id,
            'descricao': 'Executadas escavações para fundações no setor B.',
            'clima': ['seco', 'ensolarado'],
            'data_publicacao': data_passada,
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        diario = Diario.objects.get(pk=response.data['id'])
        self.assertEqual(diario.clima, ['seco', 'ensolarado'])
        self.assertIsNone(diario.visto_por)

    def test_editar_diario_pendente_permite_e_bloqueia_apos_visto(self):
        self.client.force_authenticate(user=self.user_empresa)
        diario = Diario.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            descricao='Atividades iniciais de terraplanagem.',
            clima=['nublado']
        )

        # Editar enquanto pendente: deve ter sucesso
        res_edit = self.client.patch(f'/api/v1/diarios/{diario.id}/', {
            'descricao': 'Atividades iniciais de terraplanagem com 2 tratores.',
            'clima': ['nublado', 'chuvoso']
        }, format='json')
        self.assertEqual(res_edit.status_code, status.HTTP_200_OK)
        diario.refresh_from_db()
        self.assertIn('2 tratores', diario.descricao)
        self.assertEqual(diario.clima, ['nublado', 'chuvoso'])

        # Engenheiro marca como visto
        diario.visto_por = self.engenheiro
        diario.data_visto = timezone.now()
        diario.save()

        # Tentar editar após visto: deve ser negado (403)
        res_edit_bloqueado = self.client.patch(f'/api/v1/diarios/{diario.id}/', {
            'descricao': 'Tentativa de alteração pós-visto.'
        }, format='json')
        self.assertEqual(res_edit_bloqueado.status_code, status.HTTP_403_FORBIDDEN)

    def test_descartar_diario_pendente_permite_e_bloqueia_apos_visto(self):
        self.client.force_authenticate(user=self.user_empresa)
        diario = Diario.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            descricao='Diário para descarte.',
            clima=['seco']
        )

        # Descartar diário pendente: sucesso
        res_del = self.client.delete(f'/api/v1/diarios/{diario.id}/')
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Diario.objects.filter(id=diario.id).exists())

        # Diário já visto
        diario_visto = Diario.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            descricao='Diário já validado.',
            visto_por=self.engenheiro,
            data_visto=timezone.now()
        )
        res_del_bloqueado = self.client.delete(f'/api/v1/diarios/{diario_visto.id}/')
        self.assertEqual(res_del_bloqueado.status_code, status.HTTP_403_FORBIDDEN)

    def test_dia_trabalhado_criacao_edicao_e_filtro(self):
        self.client.force_authenticate(user=self.user_empresa)

        # Padrão: dia_trabalhado=True
        res_trab = self.client.post('/api/v1/diarios/', {
            'obra': self.obra.id,
            'descricao': 'Concretagem dos pilares executada normalmente.',
            'clima': ['seco', 'ensolarado'],
        }, format='json')
        self.assertEqual(res_trab.status_code, status.HTTP_201_CREATED)
        self.assertTrue(res_trab.data['dia_trabalhado'])

        # Dia não trabalhado
        res_nao_trab = self.client.post('/api/v1/diarios/', {
            'obra': self.obra.id,
            'descricao': 'Chuva intensa impossibilitou atividades no canteiro.',
            'clima': ['chuvoso', 'nublado'],
            'dia_trabalhado': False,
        }, format='json')
        self.assertEqual(res_nao_trab.status_code, status.HTTP_201_CREATED)
        self.assertFalse(res_nao_trab.data['dia_trabalhado'])

        # Filtro ?dia_trabalhado=false e ?dia_trabalhado=true
        res_f_false = self.client.get(f'/api/v1/diarios/?obra={self.obra.id}&dia_trabalhado=false')
        self.assertEqual(res_f_false.status_code, status.HTTP_200_OK)
        itens_false = res_f_false.data['results'] if 'results' in res_f_false.data else res_f_false.data
        self.assertEqual(len(itens_false), 1)
        self.assertEqual(itens_false[0]['id'], res_nao_trab.data['id'])

        res_f_true = self.client.get(f'/api/v1/diarios/?obra={self.obra.id}&dia_trabalhado=true')
        self.assertEqual(res_f_true.status_code, status.HTTP_200_OK)
        itens_true = res_f_true.data['results'] if 'results' in res_f_true.data else res_f_true.data
        self.assertEqual(len(itens_true), 1)
        self.assertEqual(itens_true[0]['id'], res_trab.data['id'])

        # Alterar de não trabalhado para trabalhado via PATCH
        res_patch = self.client.patch(f"/api/v1/diarios/{res_nao_trab.data['id']}/", {
            'dia_trabalhado': True,
        }, format='json')
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertTrue(res_patch.data['dia_trabalhado'])

    def test_respostas_rapidas_diario_permissoes_e_valores(self):
        from apps.notificacoes.models import ConfiguracaoSistema

        # Empresa não pode acessar endpoint de respostas rápidas de fiscalização
        self.client.force_authenticate(user=self.user_empresa)
        res_emp = self.client.get('/api/v1/diarios/respostas-rapidas/')
        self.assertEqual(res_emp.status_code, status.HTTP_403_FORBIDDEN)

        # Engenheiro fiscal recebe valor padrão ['De Acordo']
        self.client.force_authenticate(user=self.user_eng)
        res_eng = self.client.get('/api/v1/diarios/respostas-rapidas/')
        self.assertEqual(res_eng.status_code, status.HTTP_200_OK)
        self.assertEqual(res_eng.data['respostas_rapidas'], ['De Acordo'])

        # Após PROINFRA personalizar, engenheiro recebe os novos botões
        config = ConfiguracaoSistema.get_solo()
        config.respostas_rapidas_diario = ['De Acordo', 'Visto com ressalvas']
        config.save()

        res_eng2 = self.client.get('/api/v1/diarios/respostas-rapidas/')
        self.assertEqual(res_eng2.status_code, status.HTTP_200_OK)
        self.assertEqual(res_eng2.data['respostas_rapidas'], ['De Acordo', 'Visto com ressalvas'])

    def test_comentar_e_atestar_diario_restrito_a_fiscais_vinculados(self):
        # Cria segundo engenheiro NÃO vinculado à obra
        user_eng_nao_vinculado = Usuario.objects.create_user(
            username='eng_nao_vinculado',
            email='eng2@ufsm.br',
            tipo='engenheiro',
            nome='Engenheiro Externo'
        )
        Engenheiro.objects.create(
            usuario=user_eng_nao_vinculado,
            siape='2982736'
        )

        # Cria terceiro engenheiro que é apenas gestor do contrato (não fiscal técnico)
        user_gestor = Usuario.objects.create_user(
            username='eng_gestor',
            email='gestor@ufsm.br',
            tipo='engenheiro',
            nome='Gestor Contrato'
        )
        gestor = Engenheiro.objects.create(
            usuario=user_gestor,
            siape='3982736'
        )
        self.obra.gestor_contrato = gestor
        self.obra.save(update_fields=['gestor_contrato'])

        # Cria usuário PROINFRA
        user_proinfra = Usuario.objects.create_user(
            username='admin_proinfra_diario',
            email='proinfra@ufsm.br',
            tipo='proinfra',
            nome='Admin PROINFRA'
        )

        diario = Diario.objects.create(
            obra=self.obra,
            empresa=self.empresa,
            descricao='Execução de alvenaria no térreo.',
            clima=['seco']
        )

        # 1. Fiscal NÃO vinculado: pode visualizar, mas flags são False e comentar/marcar-visto retornam 403
        self.client.force_authenticate(user=user_eng_nao_vinculado)
        res_get = self.client.get(f'/api/v1/diarios/{diario.id}/')
        self.assertEqual(res_get.status_code, status.HTTP_200_OK)
        self.assertFalse(res_get.data['pode_comentar'])
        self.assertFalse(res_get.data['pode_marcar_visto'])

        res_com = self.client.post(f'/api/v1/diarios/{diario.id}/comentar/', {'texto': 'Comentário indevido'}, format='json')
        self.assertEqual(res_com.status_code, status.HTTP_403_FORBIDDEN)

        res_visto = self.client.post(f'/api/v1/diarios/{diario.id}/marcar-visto/')
        self.assertEqual(res_visto.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Gestor do contrato (não listado em obra.engenheiros): também bloqueado
        self.client.force_authenticate(user=user_gestor)
        res_get_gestor = self.client.get(f'/api/v1/diarios/{diario.id}/')
        self.assertEqual(res_get_gestor.status_code, status.HTTP_200_OK)
        self.assertFalse(res_get_gestor.data['pode_comentar'])
        self.assertFalse(res_get_gestor.data['pode_marcar_visto'])

        res_com_gestor = self.client.post(f'/api/v1/diarios/{diario.id}/comentar/', {'texto': 'Comentário gestor'}, format='json')
        self.assertEqual(res_com_gestor.status_code, status.HTTP_403_FORBIDDEN)

        res_visto_gestor = self.client.post(f'/api/v1/diarios/{diario.id}/marcar-visto/')
        self.assertEqual(res_visto_gestor.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Empresa: flags False e comentar/marcar-visto retornam 403
        self.client.force_authenticate(user=self.user_empresa)
        res_get_emp = self.client.get(f'/api/v1/diarios/{diario.id}/')
        self.assertEqual(res_get_emp.status_code, status.HTTP_200_OK)
        self.assertFalse(res_get_emp.data['pode_comentar'])
        self.assertFalse(res_get_emp.data['pode_marcar_visto'])

        res_com_emp = self.client.post(f'/api/v1/diarios/{diario.id}/comentar/', {'texto': 'Comentário empresa'}, format='json')
        self.assertEqual(res_com_emp.status_code, status.HTTP_403_FORBIDDEN)

        # 4. Fiscal técnico vinculado: flags True e pode comentar e marcar visto
        self.client.force_authenticate(user=self.user_eng)
        res_get_vinc = self.client.get(f'/api/v1/diarios/{diario.id}/')
        self.assertEqual(res_get_vinc.status_code, status.HTTP_200_OK)
        self.assertTrue(res_get_vinc.data['pode_comentar'])
        self.assertTrue(res_get_vinc.data['pode_marcar_visto'])

        res_com_vinc = self.client.post(f'/api/v1/diarios/{diario.id}/comentar/', {'texto': 'De Acordo'}, format='json')
        self.assertEqual(res_com_vinc.status_code, status.HTTP_201_CREATED)

        res_visto_vinc = self.client.post(f'/api/v1/diarios/{diario.id}/marcar-visto/')
        self.assertEqual(res_visto_vinc.status_code, status.HTTP_200_OK)

        # 5. PROINFRA (superadmin): flags True e pode comentar
        self.client.force_authenticate(user=user_proinfra)
        res_get_adm = self.client.get(f'/api/v1/diarios/{diario.id}/')
        self.assertEqual(res_get_adm.status_code, status.HTTP_200_OK)
        self.assertTrue(res_get_adm.data['pode_comentar'])
        self.assertTrue(res_get_adm.data['pode_marcar_visto'])

        res_com_adm = self.client.post(f'/api/v1/diarios/{diario.id}/comentar/', {'texto': 'Validado PROINFRA'}, format='json')
        self.assertEqual(res_com_adm.status_code, status.HTTP_201_CREATED)
