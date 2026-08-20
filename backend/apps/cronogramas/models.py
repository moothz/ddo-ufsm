from decimal import Decimal
from django.db import models


def cronograma_upload_path(instance, filename):
    obra_id = instance.obra_id if instance.obra_id else 'geral'
    return f"cronogramas/{obra_id}/{filename}"


class Cronograma(models.Model):
    obra = models.OneToOneField(
        'obras.Obra',
        on_delete=models.CASCADE,
        related_name='cronograma',
        verbose_name='Obra'
    )
    arquivo_original = models.FileField(
        upload_to=cronograma_upload_path,
        null=True,
        blank=True,
        verbose_name='Arquivo Excel Original'
    )
    totais_etapas = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Totais das Etapas',
        help_text='Resumo consolidado das etapas (custo, percentual previsto e acumulado)'
    )
    importado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Cronograma Físico-Financeiro'
        verbose_name_plural = 'Cronogramas Físico-Financeiros'
        ordering = ['-importado_em']

    def __str__(self):
        return f"Cronograma da Obra {self.obra.id_obra}"

    @property
    def total_itens(self):
        return self.itens.count()


class ItemCronograma(models.Model):
    cronograma = models.ForeignKey(
        Cronograma,
        on_delete=models.CASCADE,
        related_name='itens',
        verbose_name='Cronograma'
    )
    codigo = models.CharField(
        max_length=50,
        verbose_name='Código do Item',
        help_text='Ex: 1, 2, 1.1'
    )
    descricao = models.TextField(
        verbose_name='Descrição do Serviço / Macroetapa'
    )
    data_inicio = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data de Início Prevista'
    )
    data_fim = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data de Fim Prevista'
    )
    percentual = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=Decimal('100.00'),
        verbose_name='Percentual do Item (%)'
    )
    valor_total = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Valor Total Previsto (R$)'
    )
    ordem = models.IntegerField(
        default=0,
        verbose_name='Ordem de Exibição'
    )
    dados_mensais = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Distribuição Físico-Financeira por Etapa/Mês',
        help_text='Ex: {"30 DIAS": {"percentual": 5.5, "valor": 12076.13}, ...}'
    )

    class Meta:
        verbose_name = 'Item de Cronograma'
        verbose_name_plural = 'Itens de Cronograma'
        ordering = ['ordem', 'id']

    def __str__(self):
        return f"{self.codigo} - {self.descricao[:50]}"
