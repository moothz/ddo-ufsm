import re
from decimal import Decimal, InvalidOperation
import openpyxl
from django.db import transaction
from django.core.files.base import ContentFile
from .models import Orcamento, ItemOrcamento


class OrcamentoImporter:
    """
    Importador de orçamentos em formato Excel (.xlsx) gerados pelo OrcaFascio.
    Identifica dinamicamente cabeçalhos, percentual de BDI, códigos hierárquicos,
    itens pai e subitens com valores e unidades.
    """

    def __init__(self, file_content_or_path):
        if hasattr(file_content_or_path, 'read'):
            self.wb = openpyxl.load_workbook(file_content_or_path, data_only=True)
            self.file_bytes = file_content_or_path.read()
            if hasattr(file_content_or_path, 'seek'):
                file_content_or_path.seek(0)
        else:
            self.wb = openpyxl.load_workbook(file_content_or_path, data_only=True)
            with open(file_content_or_path, 'rb') as f:
                self.file_bytes = f.read()

        # Seleciona a aba apropriada (prioriza nome com 'Sintético' ou 'Orçamento' ou a ativa)
        self.ws = self.wb.active
        for sheet_name in self.wb.sheetnames:
            if 'sintético' in sheet_name.lower() or 'orcamento' in sheet_name.lower() or 'orçamento' in sheet_name.lower():
                self.ws = self.wb[sheet_name]
                break

    def _to_decimal(self, val, default='0.0000'):
        if val is None or val == '':
            return Decimal(default)
        if isinstance(val, (int, float)):
            return Decimal(str(round(val, 4)))
        val_str = str(val).strip().replace('R$', '').replace(' ', '')
        if ',' in val_str and '.' in val_str:
            val_str = val_str.replace('.', '').replace(',', '.')
        elif ',' in val_str:
            val_str = val_str.replace(',', '.')
        try:
            return Decimal(val_str)
        except InvalidOperation:
            return Decimal(default)

    def _extract_bdi(self):
        """Busca percentual de BDI no cabeçalho ou linhas iniciais."""
        for r in range(1, min(10, self.ws.max_row + 1)):
            for c in range(1, min(15, self.ws.max_column + 1)):
                val = str(self.ws.cell(row=r, column=c).value or '')
                if '%' in val:
                    m = re.search(r'([\d.,]+)\s*%', val)
                    if m:
                        try:
                            num = float(m.group(1).replace(',', '.'))
                            if num > 1.0:
                                return self._to_decimal(num / 100.0)
                            return self._to_decimal(num)
                        except (ValueError, InvalidOperation):
                            pass
        return Decimal('0.0000')

    def parse(self):
        """
        Analisa a planilha e retorna a lista de itens prontos para persistência.
        """
        bdi_geral = self._extract_bdi()
        itens = []
        erros = []
        avisos = []

        # Localiza a linha do cabeçalho principal
        header_row = 4
        for r in range(1, min(15, self.ws.max_row + 1)):
            row_text = ' '.join([str(self.ws.cell(row=r, column=c).value or '').lower() for c in range(1, 10)])
            if 'descri' in row_text and ('item' in row_text or 'código' in row_text or 'codigo' in row_text):
                header_row = r
                break

        # A partir das linhas após o cabeçalho
        start_row = header_row + 1
        # Se a próxima linha também for subcabeçalho (como 'M. O.', 'MAT.', 'Total'), pula mais uma
        next_row_text = ' '.join([str(self.ws.cell(row=start_row, column=c).value or '').lower() for c in range(1, 10)])
        if 'm. o.' in next_row_text or 'mat.' in next_row_text or 'total' in next_row_text:
            start_row += 1

        ordem = 1
        for r in range(start_row, self.ws.max_row + 1):
            raw_item = self.ws.cell(row=r, column=1).value
            if raw_item is None:
                continue
            item_cod = str(raw_item).strip()
            if not item_cod:
                continue

            # Valida se o formato do código é de item orçamentário (ex: 1, 1.1, 1.1.1, etc.)
            if not re.match(r'^\d+(\.\d+)*$', item_cod):
                continue

            composicao = str(self.ws.cell(row=r, column=2).value or '').strip()
            banco = str(self.ws.cell(row=r, column=3).value or '').strip()
            descricao = str(self.ws.cell(row=r, column=4).value or '').strip()
            unidade = str(self.ws.cell(row=r, column=5).value or '').strip()

            if not descricao:
                avisos.append(f"Linha {r}: Item {item_cod} sem descrição ignorado.")
                continue

            qtd = self._to_decimal(self.ws.cell(row=r, column=6).value)
            val_unit_sem_bdi = self._to_decimal(self.ws.cell(row=r, column=7).value)
            val_unit_mo = self._to_decimal(self.ws.cell(row=r, column=8).value)
            val_unit_mat = self._to_decimal(self.ws.cell(row=r, column=9).value)
            val_unit_com_bdi = self._to_decimal(self.ws.cell(row=r, column=10).value)

            # Define o valor unitário preferencial (com BDI se existir, senão sem BDI)
            valor_unitario = val_unit_com_bdi if val_unit_com_bdi > 0 else val_unit_sem_bdi

            eh_item_pai = '.' not in item_cod

            itens.append({
                'codigo': item_cod,
                'codigo_composicao': composicao if composicao != 'None' else '',
                'banco': banco if banco != 'None' else '',
                'descricao': descricao,
                'unidade': unidade if unidade != 'None' else '',
                'quantidade_contratada': Decimal('0.0000') if eh_item_pai else qtd,
                'valor_unitario': Decimal('0.0000') if eh_item_pai else valor_unitario,
                'valor_unitario_mo': val_unit_mo,
                'valor_unitario_mat': val_unit_mat,
                'bdi': bdi_geral,
                'eh_item_pai': eh_item_pai,
                'ordem': ordem,
            })
            ordem += 1

        return {
            'bdi': bdi_geral,
            'itens': itens,
            'erros': erros,
            'avisos': avisos,
        }

    @transaction.atomic
    def importar(self, obra, arquivo_nome='orcamento.xlsx', substituir=False):
        """
        Executa o parsing e persiste o Orçamento e todos os ItemOrcamento no banco de dados.
        """
        orcamento_existente = Orcamento.objects.filter(obra=obra).first()
        if orcamento_existente:
            if not substituir:
                raise ValueError("Esta obra já possui um orçamento cadastrado. Confirme a substituição.")
            if obra.medicoes.filter(status='aprovada').exists():
                raise ValueError("Não é possível substituir a planilha orçamentária pois existem medições aprovadas vinculadas a esta obra.")
            from apps.medicoes.models import ItemMedicao
            ItemMedicao.objects.filter(item_orcamento__orcamento=orcamento_existente).delete()
            # Exclui itens antigos
            orcamento_existente.itens.all().delete()
            orcamento = orcamento_existente
        else:
            orcamento = Orcamento.objects.create(obra=obra)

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

        # Segundo passo: vincula item_pai
        for it in itens_data:
            codigo = it['codigo']
            if '.' in codigo:
                # Código pai imediato: ex: '1.2' -> '1', '2.3.1' -> '2.3'
                codigo_pai = codigo.rsplit('.', 1)[0]
                if codigo_pai in itens_criados:
                    item_obj = itens_criados[codigo]
                    item_obj.item_pai = itens_criados[codigo_pai]
                    item_obj.save(update_fields=['item_pai'])

        return {
            'orcamento_id': orcamento.id,
            'itens_importados': len(itens_criados),
            'bdi': float(parse_result['bdi']),
            'erros': parse_result['erros'],
            'avisos': parse_result['avisos'],
        }
