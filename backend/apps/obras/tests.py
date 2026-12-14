import datetime
import io
import zipfile
from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from apps.accounts.models import Engenheiro, Empresa
from apps.obras.models import Obra, PastaDocumento, DocumentoObra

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
            'quantidade': '850.50',
            'unidade': 'hrs',
            'valor_contrato': '750000.00',
            'data_inicio': '2026-03-01',
            'previsao_termino': '2026-09-01',
            'empresa': self.empresa1.id,
            'engenheiros': [self.engenheiro1.id]
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['nome'], 'Nova Obra Gama')
        self.assertEqual(response.data['quantidade'], '850.50')
        self.assertEqual(response.data['unidade'], 'hrs')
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

        # Enquanto dashboard estiver privado, obra não aparece no painel público
        self.client.logout()
        res_list_priv = self.client.get('/api/v1/publico/obras/')
        self.assertEqual(res_list_priv.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_list_priv.data), 0)
        res_det_priv = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/')
        self.assertEqual(res_det_priv.status_code, status.HTTP_404_NOT_FOUND)

        # Liberar dashboard -> aparece na lista e detalhe, mas engenheiros segue oculto até liberar aba 'engenheiros'
        self.client.force_authenticate(user=self.eng_user1)
        self.client.patch(f'/api/v1/obras/{self.obra1.id}/visibilidade-tabs/', {
            'tab': 'dashboard',
            'publico': True
        })

        self.client.logout()
        res_list_pub = self.client.get('/api/v1/publico/obras/')
        self.assertEqual(res_list_pub.status_code, status.HTTP_200_OK)
        self.assertEqual([o['id'] for o in res_list_pub.data], [self.obra1.id])

        res_pub_sem_eng = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/')
        self.assertEqual(res_pub_sem_eng.status_code, status.HTTP_200_OK)
        self.assertEqual(res_pub_sem_eng.data['engenheiros_vinculados'], [])

        # Liberar aba engenheiros -> passa a exibir engenheiros_vinculados no painel público
        self.client.force_authenticate(user=self.eng_user1)
        self.client.patch(f'/api/v1/obras/{self.obra1.id}/visibilidade-tabs/', {
            'tab': 'engenheiros',
            'publico': True
        })

        self.client.logout()
        res_pub = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/')
        self.assertEqual(res_pub.status_code, status.HTTP_200_OK)
        self.assertIn('engenheiros_vinculados', res_pub.data)
        self.assertEqual(len(res_pub.data['engenheiros_vinculados']), 1)
        self.assertEqual(res_pub.data['engenheiros_vinculados'][0]['siape'], '1111111')
        self.assertTrue(res_pub.data['visibilidade_tabs']['orcamento'])

        # Voltar dashboard para privado -> obra desaparece imediatamente do painel público
        self.client.force_authenticate(user=self.eng_user1)
        self.client.patch(f'/api/v1/obras/{self.obra1.id}/visibilidade-tabs/', {
            'tab': 'dashboard',
            'publico': False
        })
        self.client.logout()
        self.assertEqual(self.client.get('/api/v1/publico/obras/').data, [])
        self.assertEqual(self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/').status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/fotos/').status_code, status.HTTP_404_NOT_FOUND)

    def test_pastas_drive_e_ciclo(self):
        self.client.force_authenticate(user=self.eng_user1)

        # Criar pasta normal
        res_p1 = self.client.post('/api/v1/pastas-documento/', {
            'obra': self.obra1.id,
            'nome': 'Projetos Executivos',
            'publico': False,
        })
        self.assertEqual(res_p1.status_code, status.HTTP_201_CREATED)
        p1_id = res_p1.data['id']

        # Criar subpasta
        res_p2 = self.client.post('/api/v1/pastas-documento/', {
            'obra': self.obra1.id,
            'nome': 'Elétrico',
            'pasta_pai': p1_id,
            'publico': False,
        })
        self.assertEqual(res_p2.status_code, status.HTTP_201_CREATED)
        p2_id = res_p2.data['id']
        self.assertEqual(res_p2.data['caminho_completo'], 'Projetos Executivos / Elétrico')

        # Impedir ciclo (mover pasta pai para dentro da subpasta filha)
        res_ciclo = self.client.patch(f'/api/v1/pastas-documento/{p1_id}/', {
            'pasta_pai': p2_id
        })
        self.assertEqual(res_ciclo.status_code, status.HTTP_400_BAD_REQUEST)

        # Criar múltiplas Pastas do Google Drive
        res_d1 = self.client.post('/api/v1/pastas-documento/', {
            'obra': self.obra1.id,
            'nome': 'Drive - Plantas BIM',
            'eh_drive': True,
            'link_drive': 'https://drive.google.com/drive/folders/abc123',
            'publico': True,
        })
        self.assertEqual(res_d1.status_code, status.HTTP_201_CREATED)

        res_d2 = self.client.post('/api/v1/pastas-documento/', {
            'obra': self.obra1.id,
            'nome': 'Drive - Fotos Drone',
            'eh_drive': True,
            'link_drive': 'https://drive.google.com/drive/folders/xyz789',
            'publico': False,
        })
        self.assertEqual(res_d2.status_code, status.HTTP_201_CREATED)

    def test_upload_conflito_atualizar_e_visibilidade_publica(self):
        self.client.force_authenticate(user=self.eng_user1)

        arq1 = SimpleUploadedFile('contrato_assinado.pdf', b'conteudo v1', content_type='application/pdf')
        res1 = self.client.post('/api/v1/documentos-obra/', {
            'obra': self.obra1.id,
            'titulo': 'Contrato Assinado',
            'tipo': 'contrato',
            'publico': False,
            'arquivo': arq1,
        }, format='multipart')
        self.assertEqual(res1.status_code, status.HTTP_201_CREATED)
        doc_id = res1.data['id']
        self.assertEqual(res1.data['versao'], 1)
        self.assertFalse(res1.data['publico'])

        # Atualizar arquivo existente com mesmo nome (modo_conflito='atualizar')
        arq2 = SimpleUploadedFile('contrato_assinado.pdf', b'conteudo v2 atualizado', content_type='application/pdf')
        res2 = self.client.post('/api/v1/documentos-obra/', {
            'obra': self.obra1.id,
            'titulo': 'Contrato Assinado',
            'tipo': 'contrato',
            'modo_conflito': 'atualizar',
            'substituir_id': doc_id,
            'arquivo': arq2,
        }, format='multipart')
        self.assertEqual(res2.status_code, status.HTTP_200_OK)
        self.assertEqual(res2.data['id'], doc_id)
        self.assertEqual(res2.data['versao'], 2)
        self.assertEqual(DocumentoObra.objects.filter(obra=self.obra1).count(), 1)

        # Liberar aba dashboard e documentos para validar visibilidade individual do documento
        self.obra1.visibilidade_tabs = {'dashboard': True, 'documentos': True}
        self.obra1.save(update_fields=['visibilidade_tabs'])

        # Enquanto publico=False, não aparece no endpoint público
        self.client.logout()
        res_pub1 = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/')
        self.assertEqual(len(res_pub1.data['documentos_publicos']), 0)

        # Tornar público e verificar presença e download no painel público
        self.client.force_authenticate(user=self.eng_user1)
        self.client.patch(f'/api/v1/documentos-obra/{doc_id}/', {'publico': True})

        self.client.logout()
        res_pub2 = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/')
        self.assertEqual(len(res_pub2.data['documentos_publicos']), 1)
        self.assertEqual(res_pub2.data['documentos_publicos'][0]['id'], doc_id)

        res_dl = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/documentos/{doc_id}/download/')
        self.assertEqual(res_dl.status_code, status.HTTP_200_OK)
        self.assertEqual(res_dl.content, b'conteudo v2 atualizado')

        # Se aba documentos voltar para privada, documento deixa de ser exposto e download retorna 404
        self.obra1.visibilidade_tabs = {'dashboard': True, 'documentos': False}
        self.obra1.save(update_fields=['visibilidade_tabs'])
        res_pub3 = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/')
        self.assertEqual(res_pub3.data['documentos_publicos'], [])
        res_dl_priv = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/documentos/{doc_id}/download/')
        self.assertEqual(res_dl_priv.status_code, status.HTTP_404_NOT_FOUND)
        res_zip_priv = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/documentos/download-zip/')
        self.assertEqual(res_zip_priv.status_code, status.HTTP_404_NOT_FOUND)

    def test_importar_zip_e_download_zip(self):
        self.client.force_authenticate(user=self.eng_user1)

        # Criar um arquivo .zip em memória com estrutura de pastas
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('Projetos/Arquitetonico/planta_baixa.pdf', b'PDF Planta Baixa')
            zf.writestr('Projetos/Estrutural/pilares.pdf', b'PDF Pilares')
            zf.writestr('memorial_descritivo.pdf', b'PDF Memorial')
        zip_buf.seek(0)

        zip_upload = SimpleUploadedFile('pacote_obra.zip', zip_buf.read(), content_type='application/zip')
        res_imp = self.client.post('/api/v1/documentos-obra/importar-zip/', {
            'obra': self.obra1.id,
            'publico': True,
            'arquivo': zip_upload,
        }, format='multipart')
        self.assertEqual(res_imp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_imp.data['pastas_criadas'], 3)
        self.assertEqual(res_imp.data['arquivos_importados'], 3)

        # Download ZIP completo autenticado
        res_zip = self.client.get(f'/api/v1/documentos-obra/download-zip/?obra={self.obra1.id}')
        self.assertEqual(res_zip.status_code, status.HTTP_200_OK)
        self.assertEqual(res_zip['Content-Type'], 'application/zip')

        with zipfile.ZipFile(io.BytesIO(res_zip.content), 'r') as zf_out:
            namelist = zf_out.namelist()
            self.assertIn('Projetos/Arquitetonico/planta_baixa.pdf', namelist)
            self.assertIn('Projetos/Estrutural/pilares.pdf', namelist)
            self.assertIn('memorial_descritivo.pdf', namelist)

    def test_proinfra_can_delete_obra_with_linked_records(self):
        """Garante exclusão de obra com orçamento, medição, vistoria, diário, cronograma e documentos."""
        from apps.orcamentos.models import Orcamento, ItemOrcamento
        from apps.vistorias.models import Vistoria, ParecerVistoria
        from apps.diarios.models import Diario, ComentarioDiario
        from apps.medicoes.models import Medicao, ItemMedicao
        from apps.cronogramas.models import Cronograma, ItemCronograma

        orc = Orcamento.objects.create(obra=self.obra1)
        pai = ItemOrcamento.objects.create(
            orcamento=orc, codigo='1', descricao='Macro', eh_item_pai=True, ordem=1
        )
        item = ItemOrcamento.objects.create(
            orcamento=orc,
            codigo='1.1',
            descricao='Serviço',
            unidade='m²',
            quantidade_contratada=Decimal('10.0000'),
            valor_unitario=Decimal('100.0000'),
            eh_item_pai=False,
            item_pai=pai,
            ordem=2,
        )
        crono = Cronograma.objects.create(obra=self.obra1, totais_etapas={'etapas': ['30 DIAS']})
        ItemCronograma.objects.create(cronograma=crono, codigo='1', descricao='Macro', valor_total=Decimal('1000.00'))

        diario = Diario.objects.create(obra=self.obra1, empresa=self.empresa1, descricao='Diário teste')
        ComentarioDiario.objects.create(diario=diario, engenheiro=self.engenheiro1, texto='Ok')

        vistoria = Vistoria.objects.create(
            obra=self.obra1,
            engenheiro=self.engenheiro1,
            tipo=Vistoria.TIPO_PRE_MEDICAO,
            status=Vistoria.STATUS_CONCLUIDA,
            descricao='Vistoria pré-medição'
        )
        ParecerVistoria.objects.create(vistoria=vistoria, engenheiro=self.engenheiro1, descricao='Aprovado')

        medicao = Medicao.objects.create(
            obra=self.obra1,
            empresa=self.empresa1,
            status=Medicao.STATUS_APROVADA,
            vistoria_pre_medicao=vistoria,
            aprovada_por=self.engenheiro1,
        )
        ItemMedicao.objects.create(medicao=medicao, item_orcamento=item, quantidade=Decimal('5.0000'))

        pasta = PastaDocumento.objects.create(obra=self.obra1, nome='Pasta', criado_por=self.proinfra)
        DocumentoObra.objects.create(
            obra=self.obra1,
            pasta=pasta,
            titulo='Doc',
            nome_arquivo='doc.pdf',
            arquivo=SimpleUploadedFile('doc.pdf', b'%PDF-1.4'),
            criado_por=self.proinfra,
        )

        # Engenheiro não pode excluir obra
        self.client.force_authenticate(user=self.eng_user1)
        res_forbidden = self.client.delete(f'/api/v1/obras/{self.obra1.id}/')
        self.assertEqual(res_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # PROINFRA exclui obra completa sem erro de integridade
        self.client.force_authenticate(user=self.proinfra)
        res_delete = self.client.delete(f'/api/v1/obras/{self.obra1.id}/')
        self.assertEqual(res_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Obra.objects.filter(id=self.obra1.id).exists())

    def test_dashboard_cronograma_previsto_vs_executado_valores_corretos(self):
        """Garante que o dashboard calcula corretamente a curva prevista do cronograma (dict em dados_mensais)."""
        from apps.cronogramas.models import Cronograma, ItemCronograma

        crono = Cronograma.objects.create(
            obra=self.obra1,
            totais_etapas={
                'etapas': ['30 DIAS', '60 DIAS', '90 DIAS'],
                'porcentagem': {'30 DIAS': 25.0, '60 DIAS': 45.0, '90 DIAS': 30.0},
                'custo': {'30 DIAS': 250000.0, '60 DIAS': 450000.0, '90 DIAS': 300000.0},
                'porcentagem_acumulada': {'30 DIAS': 25.0, '60 DIAS': 70.0, '90 DIAS': 100.0},
                'custo_acumulado': {'30 DIAS': 250000.0, '60 DIAS': 700000.0, '90 DIAS': 1000000.0},
            },
        )
        ItemCronograma.objects.create(
            cronograma=crono,
            codigo='1',
            descricao='Serviços Gerais',
            valor_total=Decimal('1000000.00'),
            dados_mensais={
                '30 DIAS': {'percentual': 25.0, 'valor': 250000.0},
                '60 DIAS': {'percentual': 45.0, 'valor': 450000.0},
                '90 DIAS': {'percentual': 30.0, 'valor': 300000.0},
            },
        )

        self.client.force_authenticate(user=self.proinfra)
        res = self.client.get(f'/api/v1/obras/{self.obra1.id}/dashboard/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        curva = res.data['cronograma_previsto_vs_executado']
        self.assertEqual(len(curva), 3)
        self.assertEqual([c['etapa'] for c in curva], ['30 DIAS', '60 DIAS', '90 DIAS'])
        self.assertEqual([c['percentual_previsto'] for c in curva], [25.0, 45.0, 30.0])
        self.assertEqual([c['percentual_previsto_acumulado'] for c in curva], [25.0, 70.0, 100.0])

    def test_mensagens_obra_canais_e_permissoes(self):
        # Fiscal vinculado e PROINFRA podem postar no canal 'fiscais' e no canal 'empresa'
        self.client.force_authenticate(user=self.eng_user1)
        res_f = self.client.post('/api/v1/mensagens-obra/', {
            'obra': self.obra1.id,
            'canal': 'fiscais',
            'texto': 'Nota interna de fiscalização.',
        })
        self.assertEqual(res_f.status_code, status.HTTP_201_CREATED)

        res_e = self.client.post('/api/v1/mensagens-obra/', {
            'obra': self.obra1.id,
            'canal': 'empresa',
            'texto': 'Solicitação de ajuste no canteiro.',
        })
        self.assertEqual(res_e.status_code, status.HTTP_201_CREATED)

        # Engenheiro não vinculado à obra1 não pode postar em obra1
        self.client.force_authenticate(user=self.eng_user2)
        res_eng2 = self.client.post('/api/v1/mensagens-obra/', {
            'obra': self.obra1.id,
            'canal': 'fiscais',
            'texto': 'Tentativa sem vínculo.',
        })
        self.assertEqual(res_eng2.status_code, status.HTTP_403_FORBIDDEN)

        # Empresa vinculada não pode ler canal 'fiscais' nem postar nele
        self.client.force_authenticate(user=self.emp_user1)
        res_emp_read_fiscais = self.client.get(f'/api/v1/mensagens-obra/?obra={self.obra1.id}&canal=fiscais')
        self.assertEqual(res_emp_read_fiscais.status_code, status.HTTP_403_FORBIDDEN)

        res_emp_post_fiscais = self.client.post('/api/v1/mensagens-obra/', {
            'obra': self.obra1.id,
            'canal': 'fiscais',
            'texto': 'Empresa tentando postar em fiscais.',
        })
        self.assertEqual(res_emp_post_fiscais.status_code, status.HTTP_403_FORBIDDEN)

        # Empresa vinculada pode ler e responder no canal 'empresa' da própria obra
        res_emp_read = self.client.get(f'/api/v1/mensagens-obra/?obra={self.obra1.id}')
        self.assertEqual(res_emp_read.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_emp_read.data), 1)
        self.assertEqual(res_emp_read.data[0]['canal'], 'empresa')

        res_emp_post = self.client.post('/api/v1/mensagens-obra/', {
            'obra': self.obra1.id,
            'canal': 'empresa',
            'texto': 'Ciente, providenciaremos hoje.',
        })
        self.assertEqual(res_emp_post.status_code, status.HTTP_201_CREATED)

        # Empresa1 não acessa obra2
        res_emp_obra2 = self.client.post('/api/v1/mensagens-obra/', {
            'obra': self.obra2.id,
            'canal': 'empresa',
            'texto': 'Tentativa em outra obra.',
        })
        self.assertEqual(res_emp_obra2.status_code, status.HTTP_403_FORBIDDEN)

        # Exclusão de mensagem só pelo autor ou PROINFRA
        msg_fiscal_id = res_e.data['id']
        res_del_denied = self.client.delete(f'/api/v1/mensagens-obra/{msg_fiscal_id}/')
        self.assertEqual(res_del_denied.status_code, status.HTTP_403_FORBIDDEN)

        # Exclusão de obra com mensagens vinculadas deve ocorrer sem erro
        self.client.force_authenticate(user=self.proinfra)
        res_del_obra = self.client.delete(f'/api/v1/obras/{self.obra1.id}/')
        self.assertEqual(res_del_obra.status_code, status.HTTP_204_NO_CONTENT)

    def test_preposto_e_dados_empresa_no_dashboard(self):
        self.emp_user1.email = 'contato@alfa.com.br'
        self.emp_user1.save(update_fields=['email'])
        self.empresa1.emails_adicionais = ['obras@alfa.com.br', 'financeiro@alfa.com.br']
        self.empresa1.save(update_fields=['emails_adicionais'])

        membro = Usuario.objects.create_user(
            username='cpf_12345678901',
            cpf='12345678901',
            nome='Carlos Engenheiro Residente',
            email='carlos@alfa.com.br',
            cargo='Engenheiro Residente',
            tipo='empresa',
            empresa_vinculada=self.empresa1,
        )

        self.client.force_authenticate(user=self.proinfra)
        res_create = self.client.post('/api/v1/obras/', {
            'nome': 'Obra com Preposto',
            'numero_contrato': '044/2026',
            'numero_processo': '23081.044/2026',
            'objeto_contratado': 'Reforma geral com preposto designado',
            'endereco': 'Campus Camobi',
            'quantidade': '300.00',
            'unidade': 'm²',
            'valor_contrato': '400000.00',
            'empresa': self.empresa1.id,
            'preposto_nome': 'João da Silva Preposto',
            'preposto_telefone': '(55) 99988-7766',
            'gestor_contrato': self.engenheiro1.id,
        }, format='json')
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        obra_id = res_create.data['id']
        self.assertEqual(res_create.data['preposto_nome'], 'João da Silva Preposto')
        self.assertEqual(res_create.data['preposto_telefone'], '(55) 99988-7766')
        self.assertEqual(res_create.data['gestor_contrato'], self.engenheiro1.id)

        # Atualizar preposto via PATCH
        res_patch = self.client.patch(f'/api/v1/obras/{obra_id}/', {
            'preposto_telefone': '(55) 98877-6655',
        }, format='json')
        self.assertEqual(res_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(res_patch.data['preposto_telefone'], '(55) 98877-6655')

        # Dashboard retorna todos os dados da empresa, membros, gestor e preposto
        res_dash = self.client.get(f'/api/v1/obras/{obra_id}/dashboard/')
        self.assertEqual(res_dash.status_code, status.HTTP_200_OK)
        self.assertEqual(res_dash.data['preposto_nome'], 'João da Silva Preposto')
        self.assertEqual(res_dash.data['preposto_telefone'], '(55) 98877-6655')
        self.assertEqual(res_dash.data['gestor_contrato_detalhes']['siape'], '1111111')

        emp = res_dash.data['empresa_detalhes']
        self.assertIsNotNone(emp)
        self.assertEqual(emp['razao_social'], 'Empresa Alfa LTDA')
        self.assertEqual(emp['nome'], 'Empresa Alfa')
        self.assertEqual(emp['cnpj'], '11111111000111')
        self.assertEqual(emp['email'], 'contato@alfa.com.br')
        self.assertEqual(emp['emails_adicionais'], ['obras@alfa.com.br', 'financeiro@alfa.com.br'])
        self.assertEqual(len(emp['membros']), 1)
        self.assertEqual(emp['membros'][0]['id'], membro.id)
        self.assertEqual(emp['membros'][0]['cargo'], 'Engenheiro Residente')

    def test_dashboard_estatisticas_diarios_e_clima(self):
        from apps.diarios.models import Diario

        Diario.objects.create(
            obra=self.obra1,
            empresa=self.empresa1,
            descricao='Serviço normal dia 1',
            clima=['seco', 'ensolarado'],
            dia_trabalhado=True,
        )
        Diario.objects.create(
            obra=self.obra1,
            empresa=self.empresa1,
            descricao='Serviço normal dia 2',
            clima=['nublado'],
            dia_trabalhado=True,
        )
        Diario.objects.create(
            obra=self.obra1,
            empresa=self.empresa1,
            descricao='Chuva forte sem expediente',
            clima=['chuvoso', 'nublado'],
            dia_trabalhado=False,
        )
        Diario.objects.create(
            obra=self.obra1,
            empresa=self.empresa1,
            descricao='Chuva com vento sem expediente',
            clima=['chuvoso', 'ventoso'],
            dia_trabalhado=False,
        )

        self.client.force_authenticate(user=self.proinfra)
        res = self.client.get(f'/api/v1/obras/{self.obra1.id}/dashboard/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

        est = res.data['estatisticas_diarios']
        self.assertEqual(est['total_diarios'], 4)
        self.assertEqual(est['dias_trabalhados'], 2)
        self.assertEqual(est['dias_nao_trabalhados'], 2)
        self.assertEqual(est['percentual_trabalhados'], 50.0)
        self.assertEqual(est['percentual_nao_trabalhados'], 50.0)

        clima_map = {item['codigo']: item for item in est['clima']}
        self.assertEqual(clima_map['seco']['quantidade'], 1)
        self.assertEqual(clima_map['seco']['dias_nao_trabalhados'], 0)
        self.assertEqual(clima_map['ensolarado']['quantidade'], 1)
        self.assertEqual(clima_map['nublado']['quantidade'], 2)
        self.assertEqual(clima_map['nublado']['dias_nao_trabalhados'], 1)
        self.assertEqual(clima_map['chuvoso']['quantidade'], 2)
        self.assertEqual(clima_map['chuvoso']['percentual'], 50.0)
        self.assertEqual(clima_map['chuvoso']['dias_nao_trabalhados'], 2)
        self.assertEqual(clima_map['ventoso']['quantidade'], 1)
        self.assertEqual(clima_map['ventoso']['dias_nao_trabalhados'], 1)

    def test_diarios_publicos_e_toggle_visibilidade_individual(self):
        from apps.diarios.models import Diario, AnexoDiario

        self.obra1.visibilidade_tabs = {'dashboard': True, 'diarios': True, 'galeria': True}
        self.obra1.save(update_fields=['visibilidade_tabs'])

        d1 = Diario.objects.create(
            obra=self.obra1,
            empresa=self.empresa1,
            descricao='Escavação de fundação',
            clima=['ensolarado'],
            dia_trabalhado=True,
            publico=True,
        )
        d2 = Diario.objects.create(
            obra=self.obra1,
            empresa=self.empresa1,
            descricao='Registro interno confidencial',
            clima=['nublado'],
            dia_trabalhado=True,
            publico=True,
        )
        AnexoDiario.objects.create(
            diario=d1,
            arquivo=SimpleUploadedFile('foto_d1.jpg', b'\xff\xd8\xff\xe0d1', content_type='image/jpeg'),
            tipo=AnexoDiario.TIPO_FOTO,
            publico=True,
            legenda='Foto D1',
        )
        AnexoDiario.objects.create(
            diario=d2,
            arquivo=SimpleUploadedFile('foto_d2.jpg', b'\xff\xd8\xff\xe0d2', content_type='image/jpeg'),
            tipo=AnexoDiario.TIPO_FOTO,
            publico=True,
            legenda='Foto D2',
        )

        # Ambos aparecem inicialmente no endpoint público
        self.client.logout()
        res_ini = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/diarios/')
        self.assertEqual(res_ini.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_ini.data), 2)

        # Empresa não pode alterar visibilidade do diário
        self.client.force_authenticate(user=self.emp_user1)
        res_forbidden = self.client.patch(f'/api/v1/diarios/{d2.id}/visibilidade/', {'publico': False})
        self.assertEqual(res_forbidden.status_code, status.HTTP_403_FORBIDDEN)

        # Engenheiro vinculado oculta d2 individualmente
        self.client.force_authenticate(user=self.eng_user1)
        res_hide = self.client.patch(f'/api/v1/diarios/{d2.id}/visibilidade/', {'publico': False})
        self.assertEqual(res_hide.status_code, status.HTTP_200_OK)
        self.assertFalse(res_hide.data['diario']['publico'])

        # No portal público, apenas d1 aparece nos diários e apenas foto de d1 aparece na galeria pública
        self.client.logout()
        res_pub = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/diarios/')
        self.assertEqual(res_pub.status_code, status.HTTP_200_OK)
        self.assertEqual([d['id'] for d in res_pub.data], [d1.id])
        self.assertEqual(len(res_pub.data[0]['fotos']), 1)

        res_fotos = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/fotos/')
        self.assertEqual(res_fotos.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_fotos.data), 1)
        self.assertEqual(res_fotos.data[0]['origem_id'], d1.id)

        # Se aba diários for privada, endpoint público retorna lista vazia
        self.obra1.visibilidade_tabs = {'dashboard': True, 'diarios': False, 'galeria': True}
        self.obra1.save(update_fields=['visibilidade_tabs'])
        res_priv = self.client.get(f'/api/v1/publico/obras/{self.obra1.id}/diarios/')
        self.assertEqual(res_priv.status_code, status.HTTP_200_OK)
        self.assertEqual(res_priv.data, [])

    def test_galeria_admin_visibilidade_e_foto_principal_no_portal_publico(self):
        from apps.diarios.models import Diario, AnexoDiario

        self.obra1.visibilidade_tabs = {'dashboard': True, 'galeria': True}
        self.obra1.save(update_fields=['visibilidade_tabs'])

        d1 = Diario.objects.create(
            obra=self.obra1,
            empresa=self.empresa1,
            descricao='Concretagem',
            publico=True,
        )
        f1 = AnexoDiario.objects.create(
            diario=d1,
            arquivo=SimpleUploadedFile('foto_antiga.jpg', b'\xff\xd8\xff\xe0f1', content_type='image/jpeg'),
            tipo=AnexoDiario.TIPO_FOTO,
            publico=True,
            legenda='Foto Antiga',
        )
        f2 = AnexoDiario.objects.create(
            diario=d1,
            arquivo=SimpleUploadedFile('foto_recente.jpg', b'\xff\xd8\xff\xe0f2', content_type='image/jpeg'),
            tipo=AnexoDiario.TIPO_FOTO,
            publico=False,
            legenda='Foto Privada',
        )

        # Galeria admin lista ambas (pública e privada)
        self.client.force_authenticate(user=self.proinfra)
        res_gal = self.client.get(f'/api/v1/obras/{self.obra1.id}/galeria/')
        self.assertEqual(res_gal.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_gal.data), 2)
        by_id = {item['anexo_id']: item for item in res_gal.data}
        self.assertTrue(by_id[f1.id]['publico'])
        self.assertFalse(by_id[f2.id]['publico'])

        # Definir f2 (privada) como foto principal -> torna f2 pública e vira foto_destaque no portal público
        res_pref = self.client.post(f'/api/v1/obras/{self.obra1.id}/foto-principal/', {
            'origem_tipo': 'diario',
            'anexo_id': f2.id,
        })
        self.assertEqual(res_pref.status_code, status.HTTP_200_OK)
        self.assertTrue(res_pref.data['tornou_publica'])

        self.client.logout()
        res_list = self.client.get('/api/v1/publico/obras/')
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertIn('foto_recente', res_list.data[0]['foto_destaque'])

        # Ocultar f2 pelo PATCH de anexo -> limpa foto_principal e faz fallback para f1
        self.client.force_authenticate(user=self.proinfra)
        res_hide_f2 = self.client.patch(f'/api/v1/diarios/anexos/{f2.id}/', {'publico': False})
        self.assertEqual(res_hide_f2.status_code, status.HTTP_200_OK)
        self.assertFalse(res_hide_f2.data['publico'])

        self.client.logout()
        res_list2 = self.client.get('/api/v1/publico/obras/')
        self.assertIn('foto_antiga', res_list2.data[0]['foto_destaque'])


class AditivosPrazoValorTest(APITestCase):
    def setUp(self):
        self.proinfra = Usuario.objects.create_user(
            username='proinfra_aditivos',
            nome='Admin PROINFRA Aditivos',
            tipo='proinfra',
            password='123'
        )
        emp_user = Usuario.objects.create_user(
            username='99887766000155',
            nome='Construtora Aditivos Ltda',
            tipo='empresa',
            password='123'
        )
        self.empresa = Empresa.objects.create(
            usuario=emp_user,
            cnpj='99887766000155',
            razao_social='Construtora Aditivos Ltda'
        )
        self.client.force_authenticate(user=self.proinfra)

    def _base_payload(self, **overrides):
        data = {
            'nome': 'Reforma Bloco Aditivos',
            'numero_contrato': '099/2026',
            'numero_processo': '23081.099999/2026-01',
            'objeto_contratado': 'Reforma geral com controle de aditivos',
            'endereco': 'Campus Camobi - Prédio 99',
            'quantidade': '833.37',
            'unidade': 'm²',
            'valor_contrato': '3449800.00',
            'data_inicio': '2026-01-12',
            'prazo_dias': 180,
            'empresa': self.empresa.id,
        }
        data.update(overrides)
        return data

    def test_calculo_automatico_previsao_termino_e_aditivos_na_criacao(self):
        payload = self._base_payload(
            aditivos_prazo=[
                {'dias': 60, 'descricao': '1º Termo Aditivo de Prazo'},
                {'dias': 30, 'descricao': '2º Termo Aditivo de Prazo'},
            ],
            aditivos_valor=[
                {'valor': '0.50', 'descricao': '1º Termo Aditivo de Valor'},
                {'valor': '10000.00', 'descricao': '2º Termo Aditivo de Valor'},
            ],
        )
        res = self.client.post('/api/v1/obras/', payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)

        # 2026-01-12 + 180 dias = 2026-07-11
        self.assertEqual(res.data['prazo_dias'], 180)
        self.assertEqual(res.data['previsao_termino_original'], '2026-07-11')
        # + 60 dias = 2026-09-09; + 30 dias = 2026-10-09
        self.assertEqual(res.data['total_dias_aditivos'], 90)
        self.assertEqual(res.data['prazo_total_dias'], 270)
        self.assertEqual(res.data['previsao_termino'], '2026-10-09')

        self.assertEqual(len(res.data['aditivos_prazo']), 2)
        self.assertEqual(res.data['aditivos_prazo'][0]['dias'], 60)
        self.assertEqual(res.data['aditivos_prazo'][0]['nova_previsao_termino'], '2026-09-09')
        self.assertEqual(res.data['aditivos_prazo'][1]['dias'], 30)
        self.assertEqual(res.data['aditivos_prazo'][1]['nova_previsao_termino'], '2026-10-09')

        # Valor original preservado e valor atualizado calculado cumulativamente
        self.assertEqual(res.data['valor_contrato'], '3449800.00')
        self.assertEqual(res.data['total_valor_aditivos'], '10000.50')
        self.assertEqual(res.data['valor_contrato_atualizado'], '3459800.50')

        self.assertEqual(len(res.data['aditivos_valor']), 2)
        self.assertEqual(res.data['aditivos_valor'][0]['valor'], '0.50')
        self.assertEqual(res.data['aditivos_valor'][0]['valor_contrato_atualizado'], '3449800.50')
        self.assertEqual(res.data['aditivos_valor'][1]['valor'], '10000.00')
        self.assertEqual(res.data['aditivos_valor'][1]['valor_contrato_atualizado'], '3459800.50')

        # Dashboard e listagem refletem os valores atualizados
        obra_id = res.data['id']
        res_dash = self.client.get(f'/api/v1/obras/{obra_id}/dashboard/')
        self.assertEqual(res_dash.status_code, status.HTTP_200_OK)
        self.assertEqual(res_dash.data['valor_contrato'], 3449800.0)
        self.assertEqual(res_dash.data['valor_contrato_atualizado'], 3459800.5)
        self.assertEqual(res_dash.data['valor_total_orcamento'], 3459800.5)
        self.assertEqual(res_dash.data['prazo_total_dias'], 270)

        res_list = self.client.get('/api/v1/obras/')
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        itens_lista = res_list.data['results'] if isinstance(res_list.data, dict) else res_list.data
        obra_list_item = next(o for o in itens_lista if o['id'] == obra_id)
        self.assertEqual(obra_list_item['valor_contrato_atualizado'], '3459800.50')
        self.assertEqual(obra_list_item['qtd_aditivos_prazo'], 2)
        self.assertEqual(obra_list_item['qtd_aditivos_valor'], 2)

    def test_edicao_preserva_historico_e_patch_parcial_nao_apaga_aditivos(self):
        res_create = self.client.post(
            '/api/v1/obras/',
            self._base_payload(
                aditivos_prazo=[{'dias': 60}],
                aditivos_valor=[{'valor': '500.00'}],
            ),
            format='json',
        )
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)
        obra_id = res_create.data['id']
        ad_prazo_id = res_create.data['aditivos_prazo'][0]['id']
        ad_valor_id = res_create.data['aditivos_valor'][0]['id']

        # PATCH parcial sem chaves de aditivos NÃO deve remover aditivos existentes
        res_partial = self.client.patch(
            f'/api/v1/obras/{obra_id}/',
            {'nome': 'Reforma Atualizada'},
            format='json',
        )
        self.assertEqual(res_partial.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_partial.data['aditivos_prazo']), 1)
        self.assertEqual(len(res_partial.data['aditivos_valor']), 1)
        self.assertEqual(res_partial.data['previsao_termino'], '2026-09-09')

        # PATCH alterando prazo_dias recalcula previsao_termino mantendo o aditivo de 60 dias
        res_prazo = self.client.patch(
            f'/api/v1/obras/{obra_id}/',
            {'prazo_dias': 200},
            format='json',
        )
        self.assertEqual(res_prazo.status_code, status.HTTP_200_OK)
        # 2026-01-12 + 200 + 60 = 260 dias = 2026-09-29
        self.assertEqual(res_prazo.data['previsao_termino'], '2026-09-29')

        # PATCH preservando id existente, adicionando novo aditivo e aplicando supressão válida
        res_edit = self.client.patch(
            f'/api/v1/obras/{obra_id}/',
            {
                'aditivos_prazo': [
                    {'id': ad_prazo_id, 'dias': 45},
                    {'dias': 15},
                ],
                'aditivos_valor': [
                    {'id': ad_valor_id, 'valor': '500.00'},
                    {'valor': '-200.00'},
                ],
            },
            format='json',
        )
        self.assertEqual(res_edit.status_code, status.HTTP_200_OK)
        self.assertEqual(res_edit.data['aditivos_prazo'][0]['id'], ad_prazo_id)
        self.assertEqual(res_edit.data['total_dias_aditivos'], 60)
        self.assertEqual(res_edit.data['aditivos_valor'][0]['id'], ad_valor_id)
        self.assertEqual(res_edit.data['total_valor_aditivos'], '300.00')
        self.assertEqual(res_edit.data['valor_contrato_atualizado'], '3450100.00')

        # Remover todos os aditivos volta aos valores originais
        res_clear = self.client.patch(
            f'/api/v1/obras/{obra_id}/',
            {'aditivos_prazo': [], 'aditivos_valor': []},
            format='json',
        )
        self.assertEqual(res_clear.status_code, status.HTTP_200_OK)
        self.assertEqual(res_clear.data['total_dias_aditivos'], 0)
        self.assertEqual(res_clear.data['previsao_termino'], res_clear.data['previsao_termino_original'])
        self.assertEqual(res_clear.data['valor_contrato_atualizado'], '3449800.00')

    def test_validacoes_aditivos_e_compatibilidade_legada(self):
        # Dias <= 0 rejeitado
        res_bad_prazo = self.client.post(
            '/api/v1/obras/',
            self._base_payload(aditivos_prazo=[{'dias': 0}]),
            format='json',
        )
        self.assertEqual(res_bad_prazo.status_code, status.HTTP_400_BAD_REQUEST)

        # Valor == 0 rejeitado
        res_bad_val_zero = self.client.post(
            '/api/v1/obras/',
            self._base_payload(aditivos_valor=[{'valor': '0.00'}]),
            format='json',
        )
        self.assertEqual(res_bad_val_zero.status_code, status.HTTP_400_BAD_REQUEST)

        # Supressão que deixa valor total negativo rejeitada
        res_bad_val_neg = self.client.post(
            '/api/v1/obras/',
            self._base_payload(valor_contrato='1000.00', aditivos_valor=[{'valor': '-1500.00'}]),
            format='json',
        )
        self.assertEqual(res_bad_val_neg.status_code, status.HTTP_400_BAD_REQUEST)

        # Payload legado (data_inicio + previsao_termino sem prazo_dias) deriva prazo_dias
        legacy_payload = self._base_payload(
            data_inicio='2026-03-01',
            previsao_termino='2026-09-01',
        )
        legacy_payload.pop('prazo_dias')
        res_legacy = self.client.post('/api/v1/obras/', legacy_payload, format='json')
        self.assertEqual(res_legacy.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res_legacy.data['prazo_dias'], 184)
        self.assertEqual(res_legacy.data['previsao_termino'], '2026-09-01')

    def test_sincronizacao_direta_model_exclusao_e_auditoria(self):
        from apps.obras.models import AditivoPrazo, AditivoValor

        obra = Obra.objects.create(
            nome='Obra ORM Sync',
            numero_contrato='101/2026',
            numero_processo='23081.101101/2026-01',
            objeto_contratado='Teste ORM',
            endereco='Campus',
            quantidade=Decimal('100.00'),
            valor_contrato=Decimal('100000.00'),
            data_inicio=datetime.date(2026, 1, 1),
            prazo_dias=100,
            empresa=self.empresa,
        )
        self.assertEqual(obra.previsao_termino, datetime.date(2026, 4, 11))

        ad_p = AditivoPrazo.objects.create(obra=obra, ordem=1, dias=20)
        obra.refresh_from_db()
        self.assertEqual(obra.previsao_termino, datetime.date(2026, 5, 1))

        ad_v = AditivoValor.objects.create(obra=obra, ordem=1, valor=Decimal('25000.00'))
        self.assertEqual(obra.valor_contrato_atualizado, Decimal('125000.00'))

        # Auditoria da obra inclui eventos de aditivos
        res_audit = self.client.get(f'/api/v1/auditoria/?obra={obra.id}')
        self.assertEqual(res_audit.status_code, status.HTTP_200_OK)
        modelos_audit = {item['content_type'] for item in res_audit.data['results']}
        self.assertIn('aditivoprazo', modelos_audit)
        self.assertIn('aditivovalor', modelos_audit)

        # Excluir aditivo de prazo via ORM recalcula previsao_termino
        ad_p.delete()
        obra.refresh_from_db()
        self.assertEqual(obra.previsao_termino, datetime.date(2026, 4, 11))

        # Excluir obra pela API remove aditivos sem ProtectedError
        self.assertIsNotNone(ad_v.id)
        res_del = self.client.delete(f'/api/v1/obras/{obra.id}/')
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(AditivoValor.objects.filter(obra_id=obra.id).exists())

    def test_reajustes_contratuais_intercalados_com_aditivos_de_valor(self):
        from apps.obras.models import ReajusteContratual

        # Cenário: Contrato R$ 1.000.000,00
        # Seq 1: Reajuste #1 (+80.000) -> 1.080.000,00
        # Seq 2: Aditivo #1 (+50.000)  -> 1.130.000,00
        # Seq 3: Reajuste #2 (+40.000) -> 1.170.000,00
        # Seq 4: Aditivo #2 (+20.000)  -> 1.190.000,00 (último inserido reflete o total real)
        payload = self._base_payload(
            valor_contrato='1000000.00',
            aditivos_valor=[
                {'sequencia': 2, 'valor': '50000.00', 'descricao': 'Aditivo 1'},
                {'sequencia': 4, 'valor': '20000.00', 'descricao': 'Aditivo 2'},
            ],
            reajustes_contratuais=[
                {'sequencia': 1, 'valor': '80000.00', 'descricao': 'Reajuste 1'},
                {'sequencia': 3, 'valor': '40000.00', 'descricao': 'Reajuste 2'},
            ],
        )
        res = self.client.post('/api/v1/obras/', payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED, res.data)

        self.assertEqual(res.data['valor_contrato'], '1000000.00')
        self.assertEqual(res.data['total_valor_aditivos'], '70000.00')
        self.assertEqual(res.data['total_reajustes_contratuais'], '120000.00')
        self.assertEqual(res.data['percentual_aditivos_valor'], 7.0)
        self.assertEqual(res.data['percentual_reajustes_contratuais'], 12.0)
        self.assertEqual(res.data['valor_contrato_atualizado'], '1190000.00')

        # Cada linha mostra o acumulado exato da sequência cronológica combinada e seu % sobre o contrato original
        self.assertEqual(res.data['reajustes_contratuais'][0]['valor_contrato_atualizado'], '1080000.00')
        self.assertEqual(res.data['reajustes_contratuais'][0]['percentual_contrato'], 8.0)
        self.assertEqual(res.data['aditivos_valor'][0]['valor_contrato_atualizado'], '1130000.00')
        self.assertEqual(res.data['aditivos_valor'][0]['percentual_contrato'], 5.0)
        self.assertEqual(res.data['reajustes_contratuais'][1]['valor_contrato_atualizado'], '1170000.00')
        self.assertEqual(res.data['reajustes_contratuais'][1]['percentual_contrato'], 4.0)
        self.assertEqual(res.data['aditivos_valor'][1]['valor_contrato_atualizado'], '1190000.00')
        self.assertEqual(res.data['aditivos_valor'][1]['percentual_contrato'], 2.0)

        # Histórico unificado na sequência 1..4
        hist = res.data['historico_financeiro']
        self.assertEqual([h['tipo'] for h in hist], [
            'reajuste_contratual',
            'aditivo_valor',
            'reajuste_contratual',
            'aditivo_valor',
        ])
        self.assertEqual([h['valor_contrato_atualizado'] for h in hist], [
            '1080000.00',
            '1130000.00',
            '1170000.00',
            '1190000.00',
        ])

        obra_id = res.data['id']

        # PATCH parcial sem reajustes_contratuais NÃO apaga reajustes existentes
        res_partial = self.client.patch(f'/api/v1/obras/{obra_id}/', {'nome': 'Obra Reajustada'}, format='json')
        self.assertEqual(res_partial.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_partial.data['reajustes_contratuais']), 2)
        self.assertEqual(res_partial.data['valor_contrato_atualizado'], '1190000.00')

        # Inserir novo reajuste como último lançamento (seq 5) soma tudo (contrato + aditivos + reajustes)
        reaj1_id = res.data['reajustes_contratuais'][0]['id']
        reaj2_id = res.data['reajustes_contratuais'][1]['id']
        res_add_reaj = self.client.patch(
            f'/api/v1/obras/{obra_id}/',
            {
                'reajustes_contratuais': [
                    {'id': reaj1_id, 'sequencia': 1, 'valor': '80000.00'},
                    {'id': reaj2_id, 'sequencia': 3, 'valor': '40000.00'},
                    {'sequencia': 5, 'valor': '10000.00'},
                ],
            },
            format='json',
        )
        self.assertEqual(res_add_reaj.status_code, status.HTTP_200_OK)
        self.assertEqual(res_add_reaj.data['reajustes_contratuais'][2]['valor_contrato_atualizado'], '1200000.00')
        self.assertEqual(res_add_reaj.data['valor_contrato_atualizado'], '1200000.00')

        # Validação rejeita valor == 0 e total negativo
        res_zero = self.client.patch(
            f'/api/v1/obras/{obra_id}/',
            {'reajustes_contratuais': [{'valor': '0.00'}]},
            format='json',
        )
        self.assertEqual(res_zero.status_code, status.HTTP_400_BAD_REQUEST)

        res_neg = self.client.patch(
            f'/api/v1/obras/{obra_id}/',
            {'reajustes_contratuais': [{'valor': '-2000000.00'}]},
            format='json',
        )
        self.assertEqual(res_neg.status_code, status.HTTP_400_BAD_REQUEST)

        # Dashboard e Auditoria refletem os reajustes
        res_dash = self.client.get(f'/api/v1/obras/{obra_id}/dashboard/')
        self.assertEqual(res_dash.status_code, status.HTTP_200_OK)
        self.assertEqual(res_dash.data['total_reajustes_contratuais'], 130000.0)
        self.assertEqual(res_dash.data['percentual_aditivos_valor'], 7.0)
        self.assertEqual(res_dash.data['percentual_reajustes_contratuais'], 13.0)
        self.assertEqual(res_dash.data['valor_contrato_atualizado'], 1200000.0)

        res_audit = self.client.get(f'/api/v1/auditoria/?obra={obra_id}')
        self.assertEqual(res_audit.status_code, status.HTTP_200_OK)
        modelos_audit = {item['content_type'] for item in res_audit.data['results']}
        self.assertIn('reajustecontratual', modelos_audit)

        # Excluir obra remove reajustes sem ProtectedError
        res_del = self.client.delete(f'/api/v1/obras/{obra_id}/')
        self.assertEqual(res_del.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(ReajusteContratual.objects.filter(obra_id=obra_id).exists())




