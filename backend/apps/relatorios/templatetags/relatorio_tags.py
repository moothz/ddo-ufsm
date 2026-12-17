from decimal import Decimal, ROUND_HALF_UP
from django import template

register = template.Library()


@register.filter(name='moeda_br')
def moeda_br(value):
    """
    Formata valores numéricos para o padrão de moeda brasileiro com separador de milhar por ponto.
    Exemplo: 124987.196476 -> 124.987,20
             3120000.00 -> 3.120.000,00
    """
    if value is None or value == '':
        return '0,00'
    try:
        val = Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if val == Decimal('-0.00'):
            val = Decimal('0.00')
        s = f"{val:,.2f}"
        return s.replace(',', 'X').replace('.', ',').replace('X', '.')
    except Exception:
        return str(value)


@register.filter(name='pct_br')
def pct_br(value):
    """
    Formata percentuais no padrão brasileiro com 2 casas decimais.
    Exemplo: 4.005999 -> 4,01
             0 -> 0,00
    """
    if value is None or value == '':
        return '0,00'
    try:
        val = Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        if val == Decimal('-0.00'):
            val = Decimal('0.00')
        s = f"{val:,.2f}"
        return s.replace(',', 'X').replace('.', ',').replace('X', '.')
    except Exception:
        return str(value)


@register.filter(name='qtd_br')
def qtd_br(value):
    """
    Formata quantidades no padrão brasileiro até 4 casas decimais sem zeros supérfluos à direita.
    Exemplo: 12654.0000 -> 12.654
             174.3000 -> 174,3
             14.4016 -> 14,4016
             0.0000 -> 0
    """
    if value is None or value == '':
        return ''
    try:
        val = Decimal(str(value)).quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)
        if val == Decimal('0.0000') or val == Decimal('-0.0000'):
            return '0'
        s = f"{val:,.4f}"
        if '.' in s:
            s = s.rstrip('0').rstrip('.')
        return s.replace(',', 'X').replace('.', ',').replace('X', '.')
    except Exception:
        return str(value)
