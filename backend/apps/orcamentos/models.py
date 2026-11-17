from decimal import Decimal
import datetime
from django.db import models


def orcamento_upload_path(instance, filename):
    obra_id = instance.obra_id if instance.obra_id else 'geral'
    return f"orcamentos/{obra_id}/{filename}"


class Orcamento(models.Model):
    TIPO_ORIGINAL = 'original'
    TIPO_ADITIVO = 'aditivo'
    TIPO_CHOICES = [
        (TIPO_ORIGINAL, 'Orçamento Original'),
        (TIPO_ADITIVO, 'Termo Aditivo'),
    ]

    obra = models.ForeignKey(
        'obras.Obra',
        on_delete=models.CASCADE,
        related_name='orcamentos',
        verbose_name='Obra'
    )
    tipo = models.CharField(
        max_length=20,
        choices=TIPO_CHOICES,
        default=TIPO_ORIGINAL,
        verbose_name='Tipo de Planilha'
    )
    numero_aditivo = models.IntegerField(
        default=0,
        verbose_name='Número do Aditivo',
        help_text='0 para Orçamento Original; 1, 2, 3... para Termos Aditivos'
    )
    titulo = models.CharField(
        max_length=150,
        blank=True,
        default='',
        verbose_name='Título da Planilha'
    )
    arquivo_original = models.FileField(
        upload_to=orcamento_upload_path,
        null=True,
        blank=True,
        verbose_name='Arquivo Excel Original'
    )
    reajuste_percentual = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        default=Decimal('0.0000'),
        verbose_name='Percentual de Reajuste',
        help_text='Ex: 0.0500 para 5%'
    )
    reajuste_data_base = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data Base do Reajuste',
        help_text='A partir de quando se aplica o reajuste'
    )
    reajuste_valor_previsto = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Valor Previsto de Reajuste (R$)',
        help_text='Saldo inicial previsto em contrato para pagamento de reajustes'
    )
    importado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Orçamento'
        verbose_name_plural = 'Orçamentos'
        ordering = ['numero_aditivo', 'id']
        unique_together = ('obra', 'tipo', 'numero_aditivo')

    @property
    def titulo_exibicao(self):
        if self.titulo:
            return self.titulo
        if self.tipo == self.TIPO_ADITIVO:
            return f"Aditivo {self.numero_aditivo:02d}"
        return "Orçamento Original"

    def __str__(self):
        return f"{self.titulo_exibicao} - Obra {self.obra.id_obra}"

    @property
    def reajuste_ativo(self):
        if not self.reajuste_data_base or self.reajuste_percentual <= 0:
            return False
        return datetime.date.today() >= self.reajuste_data_base

    @property
    def fator_reajuste(self):
        if self.reajuste_ativo:
            return Decimal('1.0') + self.reajuste_percentual
        return Decimal('1.0')


class ItemOrcamento(models.Model):
    orcamento = models.ForeignKey(
        Orcamento,
        on_delete=models.CASCADE,
        related_name='itens',
        verbose_name='Orçamento'
    )
    codigo = models.CharField(
        max_length=50,
        verbose_name='Código do Item',
        help_text='Ex: 1, 1.1, 1.2, 2'
    )
    codigo_composicao = models.CharField(
        max_length=50,
        blank=True,
        default='',
        verbose_name='Código de Composição/Insumo',
        help_text='Ex: 103689, CPU 02 PJ'
    )
    banco = models.CharField(
        max_length=50,
        blank=True,
        default='',
        verbose_name='Banco',
        help_text='Ex: SINAPI, Próprio'
    )
    descricao = models.TextField(
        verbose_name='Descrição do Item'
    )
    unidade = models.CharField(
        max_length=30,
        blank=True,
        default='',
        verbose_name='Unidade de Medida',
        help_text='Ex: UN, m², m³, kg, mês'
    )
    quantidade_contratada = models.DecimalField(
        max_digits=15,
        decimal_places=4,
        default=Decimal('0.0000'),
        verbose_name='Quantidade Contratada'
    )
    valor_unitario = models.DecimalField(
        max_digits=15,
        decimal_places=4,
        default=Decimal('0.0000'),
        verbose_name='Valor Unitário Base (sem reajuste)'
    )
    valor_unitario_mo = models.DecimalField(
        max_digits=15,
        decimal_places=4,
        default=Decimal('0.0000'),
        verbose_name='Valor Unitário Mão de Obra'
    )
    valor_unitario_mat = models.DecimalField(
        max_digits=15,
        decimal_places=4,
        default=Decimal('0.0000'),
        verbose_name='Valor Unitário Material'
    )
    bdi = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        default=Decimal('0.0000'),
        verbose_name='Percentual de BDI'
    )
    eh_item_pai = models.BooleanField(
        default=False,
        verbose_name='É Item Pai / Macro',
        help_text='True se o código não tem ponto (1, 2, 3...)'
    )
    item_pai = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='filhos',
        verbose_name='Item Pai'
    )
    ordem = models.IntegerField(
        default=0,
        verbose_name='Ordem de Exibição'
    )

    class Meta:
        verbose_name = 'Item de Orçamento'
        verbose_name_plural = 'Itens de Orçamento'
        ordering = ['ordem', 'id']

    def __str__(self):
        return f"{self.codigo} - {self.descricao[:50]}"

    @property
    def valor_unitario_reajustado(self):
        """
        Mantém o valor unitário original da planilha sem incidência direta do reajuste.
        O reajuste contratual é apurado em planilha/demonstrativo separado.
        """
        return self.valor_unitario

    @property
    def valor_total_base(self):
        if self.eh_item_pai:
            folhas_descendentes = self.orcamento.itens.filter(
                eh_item_pai=False,
                codigo__startswith=f"{self.codigo}."
            )
            if folhas_descendentes.exists():
                return sum((f.valor_total_base for f in folhas_descendentes), Decimal('0.0000'))
            filhos = self.filhos.all()
            if filhos.exists():
                return sum((f.valor_total_base for f in filhos), Decimal('0.0000'))
            return Decimal('0.0000')
        return round(self.quantidade_contratada * self.valor_unitario, 4)

    @property
    def valor_total_reajustado(self):
        if self.eh_item_pai:
            folhas_descendentes = self.orcamento.itens.filter(
                eh_item_pai=False,
                codigo__startswith=f"{self.codigo}."
            )
            if folhas_descendentes.exists():
                return sum((f.valor_total_reajustado for f in folhas_descendentes), Decimal('0.0000'))
            filhos = self.filhos.all()
            if filhos.exists():
                return sum((f.valor_total_reajustado for f in filhos), Decimal('0.0000'))
            return Decimal('0.0000')
        return round(self.quantidade_contratada * self.valor_unitario_reajustado, 4)

