from decimal import Decimal
from django.db import migrations


def corrigir_hierarquia_orcamentos(apps, schema_editor):
    Orcamento = apps.get_model('orcamentos', 'Orcamento')
    ItemOrcamento = apps.get_model('orcamentos', 'ItemOrcamento')
    ItemMedicao = apps.get_model('medicoes', 'ItemMedicao')

    from apps.orcamentos.importers import OrcamentoImporter

    for orc in Orcamento.objects.all():
        itens = list(ItemOrcamento.objects.filter(orcamento=orc).order_by('ordem', 'id'))
        if not itens:
            continue

        # Tenta ler valores originais da planilha caso arquivo_original esteja disponível
        parsed_by_code = {}
        if orc.arquivo_original:
            try:
                orc.arquivo_original.open('rb')
                imp = OrcamentoImporter(orc.arquivo_original)
                parsed = imp.parse()
                orc.arquivo_original.close()
                parsed_by_code = {it['codigo']: it for it in parsed.get('itens', [])}
            except Exception:
                parsed_by_code = {}

        todos_codigos = {it.codigo for it in itens}
        itens_por_cod = {it.codigo: it for it in itens}

        for item in itens:
            cod = item.codigo
            tem_filhos = any(outro.startswith(cod + '.') for outro in todos_codigos)
            sem_valores_folha = (
                not item.unidade
                and not item.codigo_composicao
                and item.quantidade_contratada == Decimal('0.0000')
                and item.valor_unitario == Decimal('0.0000')
            )
            eh_pai = ('.' not in cod) or tem_filhos or sem_valores_folha

            novo_pai = None
            if '.' in cod:
                partes = cod.split('.')
                for idx in range(len(partes) - 1, 0, -1):
                    cand = '.'.join(partes[:idx])
                    if cand in itens_por_cod:
                        novo_pai = itens_por_cod[cand]
                        break

            mudou = False
            if item.eh_item_pai != eh_pai:
                item.eh_item_pai = eh_pai
                mudou = True
            if item.item_pai_id != (novo_pai.id if novo_pai else None):
                item.item_pai = novo_pai
                mudou = True

            if eh_pai:
                if item.quantidade_contratada != Decimal('0.0000') or item.valor_unitario != Decimal('0.0000'):
                    item.quantidade_contratada = Decimal('0.0000')
                    item.valor_unitario = Decimal('0.0000')
                    item.valor_unitario_mo = Decimal('0.0000')
                    item.valor_unitario_mat = Decimal('0.0000')
                    mudou = True
                ItemMedicao.objects.filter(item_orcamento=item, quantidade=Decimal('0.0000')).delete()
            elif cod in parsed_by_code:
                p_it = parsed_by_code[cod]
                tem_med_aprovada = ItemMedicao.objects.filter(
                    item_orcamento=item,
                    medicao__status='aprovada'
                ).exists()
                if not tem_med_aprovada and p_it['valor_unitario'] > Decimal('0.0000') and item.valor_unitario != p_it['valor_unitario']:
                    item.valor_unitario = p_it['valor_unitario']
                    item.valor_unitario_mo = p_it['valor_unitario_mo']
                    item.valor_unitario_mat = p_it['valor_unitario_mat']
                    mudou = True

            if mudou:
                item.save()


class Migration(migrations.Migration):

    dependencies = [
        ('orcamentos', '0001_initial'),
        ('medicoes', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(corrigir_hierarquia_orcamentos, migrations.RunPython.noop),
    ]
