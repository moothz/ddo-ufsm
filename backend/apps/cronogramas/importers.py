import io
import re
from decimal import Decimal
import openpyxl
from django.db import transaction
from django.core.files.base import ContentFile

from apps.obras.models import Obra
from .models import Cronograma, ItemCronograma


def extrair_numero_br(texto):
    """
    Converte valores formatados em pt-BR (ex: '219.566,07' ou '5,50%') para float.
    """
    if texto is None:
        return 0.0
    if isinstance(texto, (int, float, Decimal)):
        return float(texto)
    
    s = str(texto).replace('%', '').strip()
    if not s:
        return 0.0
    
    # Remove separador de milhar e converte vírgula em ponto
    s = s.replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return 0.0


def parse_celula_etapa(valor_celula):
    """
    Faz o parse de células de cronograma do OrcaFascio que tipicamente contêm:
    '5,50%\\n12.076,13' ou '5.5%' ou apenas '12.076,13'.
    Retorna (percentual, valor).
    """
    if valor_celula is None or str(valor_celula).strip() == '':
        return 0.0, 0.0

    if isinstance(valor_celula, (int, float)):
        return float(valor_celula), 0.0

    s = str(valor_celula).strip()
    partes = [p.strip() for p in s.split('\n') if p.strip()]

    perc = 0.0
    val = 0.0

    for parte in partes:
        if '%' in parte:
            perc = extrair_numero_br(parte)
        else:
            val = extrair_numero_br(parte)

    return perc, val


class CronogramaImporter:
    """
    Importador de Cronograma Físico-Financeiro a partir de planilha Excel (.xlsx)
    gerada pelo software OrcaFascio ou padrão institucional UFSM.
    """

    def __init__(self, obra: Obra, arquivo_bytes: bytes, nome_arquivo: str = 'cronograma.xlsx'):
        self.obra = obra
        self.arquivo_bytes = arquivo_bytes
        self.nome_arquivo = nome_arquivo
        self.itens_importados = 0
        self.etapas = []
        self.totais_etapas = {}
        self.avisos = []
        self.erros = []

    def importar(self, substituir: bool = True):
        wb = openpyxl.load_workbook(io.BytesIO(self.arquivo_bytes), data_only=True)
        sheet = wb.active

        # 1. Localizar linha de cabeçalho
        header_row_idx = None
        col_item_idx = None
        col_desc_idx = None
        col_total_idx = None

        for r in range(1, min(15, sheet.max_row + 1)):
            row_vals = [str(cell.value or '').strip().lower() for cell in sheet[r]]
            for c_idx, val in enumerate(row_vals):
                if val in ['item', 'código', 'codigo', 'item/etapa']:
                    col_item_idx = c_idx
                elif val in ['descrição', 'descricao', 'serviço', 'servico', 'discriminação dos serviços']:
                    col_desc_idx = c_idx
                elif 'total' in val:
                    col_total_idx = c_idx

            if col_item_idx is not None and col_desc_idx is not None:
                header_row_idx = r
                break

        if header_row_idx is None:
            self.erros.append('Não foi possível identificar o cabeçalho do cronograma na planilha.')
            return self._resultado()

        if col_total_idx is None:
            col_total_idx = col_desc_idx + 1

        # 2. Identificar colunas de etapas/meses
        header_cells = list(sheet[header_row_idx])
        etapas_colunas = []  # [(col_idx, nome_etapa)]

        for c_idx in range(col_total_idx + 1, len(header_cells)):
            val = str(header_cells[c_idx].value or '').strip()
            if val:
                etapas_colunas.append((c_idx, val))
                self.etapas.append(val)

        if not etapas_colunas:
            self.erros.append('Nenhuma coluna de etapa/mês identificada no cronograma.')
            return self._resultado()

        # 3. Ler linhas de dados e rodapé de totais
        itens_dados = []
        totais_etapas_dict = {
            'etapas': self.etapas,
            'porcentagem': {},
            'custo': {},
            'porcentagem_acumulada': {},
            'custo_acumulado': {},
        }

        ordem = 1
        for r in range(header_row_idx + 1, sheet.max_row + 1):
            row_cells = list(sheet[r])
            if not any(cell.value for cell in row_cells):
                continue

            celula_item = str(row_cells[col_item_idx].value or '').strip() if col_item_idx < len(row_cells) else ''
            celula_desc = str(row_cells[col_desc_idx].value or '').strip() if col_desc_idx < len(row_cells) else ''

            if celula_item.startswith('___') or 'engenheiro' in celula_item.lower():
                continue

            # Verifica se é linha de rodapé de totais
            item_lower = celula_item.lower()
            if 'porcentagem acumulad' in item_lower:
                for col_idx, etapa_nome in etapas_colunas:
                    if col_idx < len(row_cells):
                        totais_etapas_dict['porcentagem_acumulada'][etapa_nome] = extrair_numero_br(row_cells[col_idx].value)
                continue
            elif 'custo acumulad' in item_lower:
                for col_idx, etapa_nome in etapas_colunas:
                    if col_idx < len(row_cells):
                        totais_etapas_dict['custo_acumulado'][etapa_nome] = extrair_numero_br(row_cells[col_idx].value)
                continue
            elif 'porcentagem' in item_lower or 'percentual' in item_lower:
                for col_idx, etapa_nome in etapas_colunas:
                    if col_idx < len(row_cells):
                        totais_etapas_dict['porcentagem'][etapa_nome] = extrair_numero_br(row_cells[col_idx].value)
                continue
            elif 'custo' in item_lower or 'total por mês' in item_lower:
                for col_idx, etapa_nome in etapas_colunas:
                    if col_idx < len(row_cells):
                        totais_etapas_dict['custo'][etapa_nome] = extrair_numero_br(row_cells[col_idx].value)
                continue

            if not celula_item and not celula_desc:
                continue

            # Linha de Item Normal
            # Total do item
            celula_total = row_cells[col_total_idx].value if col_total_idx < len(row_cells) else None
            perc_item, val_item = parse_celula_etapa(celula_total)
            if perc_item == 0.0 and val_item > 0.0:
                perc_item = 100.0

            dados_mensais = {}
            for col_idx, etapa_nome in etapas_colunas:
                if col_idx < len(row_cells):
                    p_etapa, v_etapa = parse_celula_etapa(row_cells[col_idx].value)
                    if p_etapa > 0.0 or v_etapa > 0.0:
                        dados_mensais[etapa_nome] = {
                            'percentual': p_etapa,
                            'valor': v_etapa,
                        }

            itens_dados.append({
                'codigo': celula_item,
                'descricao': celula_desc,
                'percentual': Decimal(str(round(perc_item if perc_item > 0 else 100.0, 2))),
                'valor_total': Decimal(str(round(val_item, 2))),
                'ordem': ordem,
                'dados_mensais': dados_mensais,
            })
            ordem += 1

        if not itens_dados:
            self.erros.append('Nenhum item válido encontrado no cronograma.')
            return self._resultado()

        # 4. Salvar no banco de dados em transação atômica
        with transaction.atomic():
            cronograma, created = Cronograma.objects.get_or_create(obra=self.obra)
            cronograma.totais_etapas = totais_etapas_dict

            # Salvar arquivo original
            arquivo_content = ContentFile(self.arquivo_bytes)
            cronograma.arquivo_original.save(self.nome_arquivo, arquivo_content, save=False)
            cronograma.save()

            if substituir:
                cronograma.itens.all().delete()

            novos_itens = [
                ItemCronograma(
                    cronograma=cronograma,
                    codigo=it['codigo'],
                    descricao=it['descricao'],
                    percentual=it['percentual'],
                    valor_total=it['valor_total'],
                    ordem=it['ordem'],
                    dados_mensais=it['dados_mensais'],
                )
                for it in itens_dados
            ]
            ItemCronograma.objects.bulk_create(novos_itens)
            self.itens_importados = len(novos_itens)
            self.totais_etapas = totais_etapas_dict

        return self._resultado()

    def _resultado(self):
        return {
            'sucesso': len(self.erros) == 0,
            'itens_importados': self.itens_importados,
            'etapas': self.etapas,
            'totais_etapas': self.totais_etapas,
            'avisos': self.avisos,
            'erros': self.erros,
        }
