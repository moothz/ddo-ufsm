from decimal import Decimal
from django import template

register = template.Library()


@register.filter(name='moeda_br')
def moeda_br(value):
    """
    Formata valores numéricos para o padrão de moeda brasileiro com separador de milhar por ponto.
    Exemplo: 124984.63 -> 124.984,63
             3120000.00 -> 3.120.000,00
    """
    if value is None or value == '':
        return '0,00'
    try:
        val = Decimal(str(value))
        # Formata com vírgula para milhar e ponto para decimal
        s = f"{val:,.2f}"
        # Inverte: vírgula vira ponto e ponto vira vírgula
        return s.replace(',', 'X').replace('.', ',').replace('X', '.')
    except Exception:
        return str(value)
