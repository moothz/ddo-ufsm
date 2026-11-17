import io
import re
from decimal import Decimal, InvalidOperation
import openpyxl
from django.db import transaction
from django.core.files.base import ContentFile
from .models import Orcamento, ItemOrcamento


class OrcamentoImporter:
    """
    Importador de orçamentos em formato Excel (.xlsx) gerados pelo OrcaFascio.
    Identifica dinamicamente cabeçalhos, percentual de BDI, códigos hierárquicos
    (incluindo subtítulos multinível como 12.1, 15.1, etc.), itens pai e subitens folha.
    """

    def __init__(self, file_content_or_path):
        if hasattr(file_content_or_path, 'read'):
            if hasattr(file_content_or_path, 'seek'):
                file_content_or_path.seek(0)
            self.file_bytes = file_content_or_path.read()
            if hasattr(file_content_or_path, 'seek'):
                file_content_or_path.seek(0)
            self.wb = openpyxl.load_workbook(io.BytesIO(self.file_bytes), data_only=True)
        else:
            with open(file_content_or_path, 'rb') as f:
                self.file_bytes = f.read()
            self.wb = openpyxl.load_workbook(io.BytesIO(self.file_bytes), data_only=True)

        # Seleciona a aba apropriada (prioriza nome com 'Sintético' ou 'Orçamento' ou a ativa)
        self.ws = self.wb.active
        for sheet_name in self.wb.sheetnames:
            lower_name = sheet_name.lower()
            if 'sintético' in lower_name or 'sintetico' in lower_name or 'orcamento' in lower_name or 'orçamento' in lower_name:
                self.ws = self.wb[sheet_name]
                break

    def _to_decimal(self, val, default='0.0000'):
        if val is None or val == '':
            return Decimal(default)
        if isinstance(val, (int, float)):
            return Decimal(str(round(val, 4)))

        # Suporta células multilinhas (ex: '4161\n(16.8%)' com BDI diferenciado na 2ª linha)
        val_str = str(val).strip()
        if '\n' in val_str:
            val_str = val_str.splitlines()[0].strip()
        # Remove sufixo entre parênteses se houver (ex: '4161 (16.8%)')
        if '(' in val_str:
            val_str = val_str.split('(', 1)[0].strip()

        val_str = val_str.replace('R$', '').replace(' ', '')
        if not val_str:
            return Decimal(default)

        if ',' in val_str and '.' in val_str:
            val_str = val_str.replace('.', '').replace(',', '.')
        elif ',' in val_str:
            val_str = val_str.replace(',', '.')
        try:
            return Decimal(val_str).quantize(Decimal('0.0001'))
        except InvalidOperation:
            return Decimal(default)

    def _parse_bdi_cell_value(self, raw_val):
        """Converte valor de célula de BDI (float decimal como 0.2236 ou string '20,9%') para Decimal."""
        if raw_val is None or raw_val == '':
            return None
        if isinstance(raw_val, (int, float)):
            num = float(raw_val)
            if num <= 0:
                return None
            if num > 1.0:
                return self._to_decimal(num / 100.0)
            return self._to_decimal(num)

        s = str(raw_val).strip()
        m = re.search(r'([\d.,]+)\s*%', s)
        if m:
            try:
                num = float(m.group(1).replace('.', '').replace(',', '.') if (',' in m.group(1) and '.' in m.group(1)) else m.group(1).replace(',', '.'))
                if num > 1.0:
                    return self._to_decimal(num / 100.0)
                return self._to_decimal(num)
            except (ValueError, InvalidOperation):
                return None
        return None

    def _extract_bdi(self):
        """Busca percentual de BDI no cabeçalho da planilha priorizando a coluna 'B.D.I.'."""
        max_r = min(10, self.ws.max_row + 1)
        max_c = min(16, self.ws.max_column + 1)

        # 1. Procura célula de título 'B.D.I.' ou 'BDI' e lê a célula abaixo ou ao lado
        for r in range(1, max_r):
            for c in range(1, max_c):
                cell_text = str(self.ws.cell(row=r, column=c).value or '').strip().lower()
                if cell_text in ['b.d.i.', 'b.d.i', 'bdi', 'bdi (%)', 'taxa de bdi']:
                    # Verifica dentro da própria célula depois na linha abaixo e na coluna ao lado
                    for nr, nc in [(r + 1, c), (r, c + 1), (r + 1, c + 1)]:
                        if nr <= self.ws.max_row and nc <= self.ws.max_column:
                            parsed = self._parse_bdi_cell_value(self.ws.cell(row=nr, column=nc).value)
                            if parsed is not None:
                                return parsed
                elif cell_text.startswith('b.d.i') or cell_text.startswith('bdi'):
                    parsed = self._parse_bdi_cell_value(cell_text)
                    if parsed is not None:
                        return parsed

        # 2. Fallback: procura percentual nas linhas iniciais ignorando células de Encargos Sociais (Horista/Mensalista)
        for r in range(1, max_r):
            for c in range(1, max_c):
                val = str(self.ws.cell(row=r, column=c).value or '')
                val_lower = val.lower()
                if 'horista' in val_lower or 'mensalista' in val_lower or 'encargo' in val_lower:
                    continue
                if '%' in val:
                    parsed = self._parse_bdi_cell_value(val)
                    if parsed is not None:
                        return parsed

        return Decimal('0.0000')

    def _mapear_colunas(self, header_row, has_sub_header):
        """
        Mapeia dinamicamente as colunas da planilha OrcaFascio pelo texto dos cabeçalhos
        nas linhas header_row e header_row + 1 (quando houver subcabeçalho M.O. / MAT. / Total).
        """
        max_c = min(20, self.ws.max_column + 1)
        col_map = {
            'item': 1,
            'codigo': 2,
            'banco': 3,
            'descricao': 4,
            'unidade': 5,
            'qtd': 6,
            'unit_sem_bdi': None,
            'unit_mo': None,
            'unit_mat': None,
            'unit_com_bdi': None,
            'total_linha': None,
        }

        col_unit_bdi_start = None
        col_total_group_start = None
        found_item_header = False

        for c in range(1, max_c):
            h_text = str(self.ws.cell(row=header_row, column=c).value or '').strip().lower()
            if not h_text:
                continue
            if h_text == 'item':
                col_map['item'] = c
                found_item_header = True
            elif 'código' in h_text or 'codigo' in h_text or h_text in ['cód.', 'cod.', 'cód', 'cod']:
                col_map['codigo'] = c
            elif 'banco' in h_text:
                col_map['banco'] = c
            elif 'descri' in h_text:
                col_map['descricao'] = c
            elif h_text in ['und', 'un.', 'un', 'unid', 'unid.', 'unidade']:
                col_map['unidade'] = c
            elif 'quant' in h_text or 'qtd' in h_text:
                col_map['qtd'] = c
            elif h_text == 'com bdi' or 'valor unit' in h_text or 'p. unit' in h_text or 'preço unit' in h_text or 'preco unit' in h_text:
                if 'bdi' in h_text:
                    col_unit_bdi_start = c
                else:
                    col_map['unit_sem_bdi'] = c
            elif h_text == 'total' or h_text.startswith('valor total'):
                col_total_group_start = c

        # Planilhas tipo Aditivo UFSM usam coluna 'CÓD.' como código hierárquico do item (1, 1.1)
        if not found_item_header and col_map['codigo'] is not None and col_map['codigo'] < (col_map['descricao'] or 99):
            col_map['item'] = col_map['codigo']
            col_map['codigo'] = None

        if has_sub_header:
            sub_rows = [header_row + 1]
            second_sub = ' '.join([str(self.ws.cell(row=header_row + 2, column=cc).value or '').lower() for cc in range(1, max_c)])
            if 'm. o' in second_sub or 'mat.' in second_sub:
                sub_rows.append(header_row + 2)

            # Define até onde vai o grupo de Valor Unitário (antes do grupo Total da linha)
            unit_group_start = col_unit_bdi_start or col_map['unit_sem_bdi'] or (col_map['qtd'] + 1)
            unit_group_end = (col_total_group_start - 1) if col_total_group_start else min(unit_group_start + 3, max_c - 1)

            for sub_row in sub_rows:
                # Se unit_sem_bdi tinha subcabeçalho M.O./MAT./Total e não havia col_unit_bdi_start explícito
                sub_at_sem_bdi = str(self.ws.cell(row=sub_row, column=unit_group_start).value or '').strip().lower()
                if col_map['unit_sem_bdi'] == unit_group_start and ('m. o' in sub_at_sem_bdi or 'mo' in sub_at_sem_bdi):
                    col_map['unit_sem_bdi'] = None

                for c in range(unit_group_start, min(unit_group_end + 1, max_c)):
                    s_text = str(self.ws.cell(row=sub_row, column=c).value or '').strip().lower()
                    if 'm. o' in s_text or s_text in ['mo', 'm.o.', 'm.o']:
                        col_map['unit_mo'] = c
                    elif 'mat' in s_text:
                        col_map['unit_mat'] = c
                    elif 'total' in s_text:
                        col_map['unit_com_bdi'] = c

            if col_total_group_start:
                for sub_row in sub_rows:
                    for c in range(col_total_group_start, min(col_total_group_start + 4, max_c)):
                        s_text = str(self.ws.cell(row=sub_row, column=c).value or '').strip().lower()
                        if 'total' in s_text:
                            col_map['total_linha'] = c
                if not col_map['total_linha']:
                    col_map['total_linha'] = col_total_group_start
        else:
            # Sem linha de subcabeçalho
            if col_unit_bdi_start:
                col_map['unit_com_bdi'] = col_unit_bdi_start
            if col_total_group_start:
                col_map['total_linha'] = col_total_group_start

        # Fallbacks seguros caso alguma planilha customizada não tenha rótulo padrão
        if not col_map['unit_com_bdi'] and not col_map['unit_sem_bdi']:
            col_map['unit_sem_bdi'] = 7
            col_map['unit_mo'] = 8
            col_map['unit_mat'] = 9
            col_map['unit_com_bdi'] = 10

        return col_map

    def parse(self):
        """
        Analisa a planilha e retorna a lista de itens prontos para persistência.
        """
        bdi_geral = self._extract_bdi()
        raw_itens = []
        erros = []
        avisos = []

        # Localiza a linha do cabeçalho principal
        header_row = 4
        for r in range(1, min(15, self.ws.max_row + 1)):
            row_text = ' '.join([str(self.ws.cell(row=r, column=c).value or '').lower() for c in range(1, 10)])
            if 'descri' in row_text and ('item' in row_text or 'código' in row_text or 'codigo' in row_text):
                header_row = r
                break

        # Verifica se a(s) linha(s) seguinte(s) são subcabeçalhos ('M. O.', 'MAT.', 'Total', 'Preço unitário')
        start_row = header_row + 1
        next_row_text = ' '.join([str(self.ws.cell(row=start_row, column=c).value or '').lower() for c in range(1, 14)])
        has_sub_header = (
            'm. o.' in next_row_text
            or 'mat.' in next_row_text
            or 'total' in next_row_text
            or 'preço unit' in next_row_text
            or 'preco unit' in next_row_text
        )
        if has_sub_header:
            start_row += 1
            second_row_text = ' '.join([str(self.ws.cell(row=start_row, column=c).value or '').lower() for c in range(1, 14)])
            if 'm. o.' in second_row_text or 'mat.' in second_row_text:
                start_row += 1

        col_map = self._mapear_colunas(header_row, has_sub_header)

        codigos_vistos = set()
        ordem = 1

        for r in range(start_row, self.ws.max_row + 1):
            # Verifica se atingiu o fim da tabela orçamentária (linhas de Totais ou quadros de BDI no rodapé)
            row_cells_text = [str(self.ws.cell(row=r, column=c).value or '').strip().lower() for c in range(1, min(15, self.ws.max_column + 1))]
            joined_row = ' '.join(t for t in row_cells_text if t)
            if any(marker in joined_row for marker in [
                'totais ->',
                'totais->',
                'total sem bdi',
                'total do bdi',
                'total geral',
                'total aditivo',
                'composição do bdi',
                'composicao do bdi',
                'composição da taxa de benefícios',
                'composicao da taxa de beneficios',
            ]):
                break

            raw_item = self.ws.cell(row=r, column=col_map['item']).value
            if raw_item is None:
                continue
            item_cod = str(raw_item).strip()
            if not item_cod:
                continue

            # Valida se o formato do código é de item orçamentário (ex: 1, 1.1, 1.1.1, etc.)
            if not re.match(r'^\d+(\.\d+)*$', item_cod):
                continue

            if item_cod in codigos_vistos:
                avisos.append(f"Linha {r}: Código duplicado '{item_cod}' ignorado.")
                continue

            raw_comp = self.ws.cell(row=r, column=col_map['codigo']).value if col_map['codigo'] else None
            raw_banco = self.ws.cell(row=r, column=col_map['banco']).value if col_map['banco'] else None
            raw_desc = self.ws.cell(row=r, column=col_map['descricao']).value if col_map['descricao'] else None
            raw_und = self.ws.cell(row=r, column=col_map['unidade']).value if col_map['unidade'] else None

            composicao = str(raw_comp if raw_comp is not None else '').strip()
            banco = str(raw_banco if raw_banco is not None else '').strip()
            descricao = str(raw_desc if raw_desc is not None else '').strip()
            unidade = str(raw_und if raw_und is not None else '').strip()

            if not descricao:
                avisos.append(f"Linha {r}: Item {item_cod} sem descrição ignorado.")
                continue

            qtd = self._to_decimal(self.ws.cell(row=r, column=col_map['qtd']).value) if col_map['qtd'] else Decimal('0.0000')
            val_unit_sem_bdi = self._to_decimal(self.ws.cell(row=r, column=col_map['unit_sem_bdi']).value) if col_map['unit_sem_bdi'] else Decimal('0.0000')
            val_unit_mo = self._to_decimal(self.ws.cell(row=r, column=col_map['unit_mo']).value) if col_map['unit_mo'] else Decimal('0.0000')
            val_unit_mat = self._to_decimal(self.ws.cell(row=r, column=col_map['unit_mat']).value) if col_map['unit_mat'] else Decimal('0.0000')
            val_unit_com_bdi = self._to_decimal(self.ws.cell(row=r, column=col_map['unit_com_bdi']).value) if col_map['unit_com_bdi'] else Decimal('0.0000')

            # Define o valor unitário preferencial (com BDI se existir, senão MO+MAT, senão sem BDI)
            if val_unit_com_bdi > 0:
                valor_unitario = val_unit_com_bdi
            elif (val_unit_mo + val_unit_mat) > 0:
                valor_unitario = val_unit_mo + val_unit_mat
            else:
                valor_unitario = val_unit_sem_bdi

            codigos_vistos.add(item_cod)
            raw_itens.append({
                'codigo': item_cod,
                'codigo_composicao': composicao if composicao != 'None' else '',
                'banco': banco if banco != 'None' else '',
                'descricao': descricao,
                'unidade': unidade if unidade != 'None' else '',
                'quantidade_contratada': qtd,
                'valor_unitario': valor_unitario,
                'valor_unitario_mo': val_unit_mo,
                'valor_unitario_mat': val_unit_mat,
                'bdi': bdi_geral,
                'ordem': ordem,
            })
            ordem += 1

        # Passo 2: Identifica itens pai e subtítulos multinível (ex: 12, 12.1, 15, 15.1, 3.1, etc.)
        todos_codigos = {it['codigo'] for it in raw_itens}
        itens = []
        for it in raw_itens:
            cod = it['codigo']
            tem_filhos = any(outro.startswith(cod + '.') for outro in todos_codigos)
            sem_valores_folha = (
                not it['unidade']
                and not it['codigo_composicao']
                and it['quantidade_contratada'] == Decimal('0.0000')
                and it['valor_unitario'] == Decimal('0.0000')
            )
            eh_item_pai = ('.' not in cod) or tem_filhos or sem_valores_folha

            it['eh_item_pai'] = eh_item_pai
            if eh_item_pai:
                it['quantidade_contratada'] = Decimal('0.0000')
                it['valor_unitario'] = Decimal('0.0000')
                it['valor_unitario_mo'] = Decimal('0.0000')
                it['valor_unitario_mat'] = Decimal('0.0000')

            itens.append(it)

        return {
            'bdi': bdi_geral,
            'itens': itens,
            'erros': erros,
            'avisos': avisos,
        }

    @transaction.atomic
    def importar(
        self,
        obra,
        arquivo_nome='orcamento.xlsx',
        substituir=False,
        orcamento_id=None,
        tipo=None,
        numero_aditivo=0,
        titulo='',
    ):
        """
        Executa o parsing e persiste o Orçamento (Original ou Aditivo) e todos os ItemOrcamento.
        """
        from apps.obras.models import Obra as ObraModel

        if orcamento_id:
            orcamento_existente = Orcamento.objects.filter(pk=orcamento_id, obra=obra).first()
            if not orcamento_existente:
                raise ValueError("Planilha orçamentária não encontrada para esta obra.")
            tipo = orcamento_existente.tipo
            numero_aditivo = orcamento_existente.numero_aditivo
        elif tipo == Orcamento.TIPO_ADITIVO:
            num_ad = int(numero_aditivo or 0)
            if num_ad > 0:
                orcamento_existente = Orcamento.objects.filter(
                    obra=obra,
                    tipo=Orcamento.TIPO_ADITIVO,
                    numero_aditivo=num_ad,
                ).first()
            else:
                ultimo_ad = Orcamento.objects.filter(
                    obra=obra,
                    tipo=Orcamento.TIPO_ADITIVO,
                ).order_by('-numero_aditivo').first()
                numero_aditivo = (ultimo_ad.numero_aditivo + 1) if ultimo_ad else 1
                orcamento_existente = None
        else:
            tipo = Orcamento.TIPO_ORIGINAL
            numero_aditivo = 0
            orcamento_existente = Orcamento.objects.filter(obra=obra, tipo=Orcamento.TIPO_ORIGINAL).first()

        if orcamento_existente:
            if orcamento_existente.itens.exists() and not substituir:
                if orcamento_existente.tipo == Orcamento.TIPO_ORIGINAL:
                    raise ValueError("Esta obra já possui um orçamento cadastrado. Confirme a substituição.")
                raise ValueError("Esta planilha de aditivo já possui itens cadastrados. Confirme a substituição.")

            med_aprovada = orcamento_existente.medicoes.filter(status='aprovada').exists()
            if orcamento_existente.tipo == Orcamento.TIPO_ORIGINAL:
                med_aprovada = med_aprovada or obra.medicoes.filter(
                    tipo_medicao='contrato',
                    orcamento__isnull=True,
                    status='aprovada',
                ).exists()
            if med_aprovada:
                raise ValueError("Não é possível substituir a planilha orçamentária pois existem medições aprovadas vinculadas a ela.")

            from apps.medicoes.models import ItemMedicao
            ItemMedicao.objects.filter(item_orcamento__orcamento=orcamento_existente).delete()
            orcamento_existente.itens.all().delete()
            orcamento = orcamento_existente
            if titulo:
                orcamento.titulo = titulo
        else:
            num_ad = int(numero_aditivo or 0)
            titulo_final = titulo or (f"Aditivo {num_ad:02d}" if tipo == Orcamento.TIPO_ADITIVO else "Orçamento Original")
            orcamento = Orcamento.objects.create(
                obra=obra,
                tipo=tipo or Orcamento.TIPO_ORIGINAL,
                numero_aditivo=num_ad,
                titulo=titulo_final,
            )
            if orcamento.tipo == Orcamento.TIPO_ADITIVO and num_ad > (obra.numero_aditivos or 0):
                ObraModel.objects.filter(pk=obra.pk).update(numero_aditivos=num_ad)
                obra.numero_aditivos = num_ad

        parse_result = self.parse()
        itens_data = parse_result['itens']

        if not itens_data:
            raise ValueError("Nenhum item válido foi encontrado na planilha fornecida.")

        # Salva o arquivo original
        if self.file_bytes:
            try:
                orcamento.arquivo_original.save(arquivo_nome, ContentFile(self.file_bytes), save=False)
            except Exception:
                pass
        orcamento.save()

        # Dicionário de itens criados por código para vincular hierarquia
        itens_criados = {}

        # Primeiro cria todos os itens
        for it in itens_data:
            item_obj = ItemOrcamento.objects.create(
                orcamento=orcamento,
                codigo=it['codigo'],
                codigo_composicao=it['codigo_composicao'],
                banco=it['banco'],
                descricao=it['descricao'],
                unidade=it['unidade'],
                quantidade_contratada=it['quantidade_contratada'],
                valor_unitario=it['valor_unitario'],
                valor_unitario_mo=it['valor_unitario_mo'],
                valor_unitario_mat=it['valor_unitario_mat'],
                bdi=it['bdi'],
                eh_item_pai=it['eh_item_pai'],
                ordem=it['ordem'],
            )
            itens_criados[it['codigo']] = item_obj

        # Segundo passo: vincula item_pai (buscando o ancestral mais próximo caso algum nível intermediário tenha sido omitido)
        for it in itens_data:
            codigo = it['codigo']
            if '.' in codigo:
                partes = codigo.split('.')
                for idx in range(len(partes) - 1, 0, -1):
                    candidato_pai = '.'.join(partes[:idx])
                    if candidato_pai in itens_criados:
                        item_obj = itens_criados[codigo]
                        item_obj.item_pai = itens_criados[candidato_pai]
                        item_obj.save(update_fields=['item_pai'])
                        break

        return {
            'orcamento_id': orcamento.id,
            'itens_importados': len(itens_criados),
            'bdi': float(parse_result['bdi']),
            'erros': parse_result['erros'],
            'avisos': parse_result['avisos'],
        }
