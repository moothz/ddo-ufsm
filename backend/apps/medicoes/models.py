from decimal import Decimal
from django.db import models, transaction


def medicao_upload_path(instance, filename):
    obra_id = instance.medicao.obra_id if instance.medicao and instance.medicao.obra_id else 'geral'
    medicao_id = instance.medicao_id if instance.medicao_id else 'temp'
    return f"medicoes/{obra_id}/{medicao_id}/{filename}"


class Medicao(models.Model):
    STATUS_RASCUNHO = 'rascunho'
    STATUS_SUBMETIDA = 'submetida'
    STATUS_APROVADA = 'aprovada'
    STATUS_RETORNADA = 'retornada'

    STATUS_CHOICES = [
        (STATUS_RASCUNHO, 'Rascunho'),
        (STATUS_SUBMETIDA, 'Submetida'),
        (STATUS_APROVADA, 'Aprovada'),
        (STATUS_RETORNADA, 'Retornada'),
    ]

    TIPO_CONTRATO = 'contrato'
    TIPO_ADITIVO = 'aditivo'
    TIPO_REAJUSTE = 'reajuste'

    TIPO_CHOICES = [
        (TIPO_CONTRATO, 'Medição da Obra (Contrato)'),
        (TIPO_ADITIVO, 'Medição de Aditivo'),
        (TIPO_REAJUSTE, 'Medição de Reajuste Contratual'),
    ]

    obra = models.ForeignKey(
        'obras.Obra',
        on_delete=models.CASCADE,
        related_name='medicoes',
        verbose_name='Obra'
    )
    empresa = models.ForeignKey(
        'accounts.Empresa',
        on_delete=models.PROTECT,
        related_name='medicoes',
        verbose_name='Empresa'
    )
    tipo_medicao = models.CharField(
        max_length=20,
        choices=TIPO_CHOICES,
        default=TIPO_CONTRATO,
        verbose_name='Tipo de Medição'
    )
    orcamento = models.ForeignKey(
        'orcamentos.Orcamento',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='medicoes',
        verbose_name='Planilha Orçamentária'
    )
    medicao_referencia = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reajustes_derivados',
        verbose_name='Medição Base do Reajuste'
    )
    reajuste_percentual_aplicado = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        null=True,
        blank=True,
        verbose_name='Percentual de Reajuste Aplicado'
    )
    valor_reajuste = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Valor da Nota de Reajuste (R$)'
    )
    descricao_referencia = models.CharField(
        max_length=150,
        blank=True,
        default='',
        verbose_name='Descrição / Referência',
        help_text='Ex: MEDIÇÃO 18 ou Período de referência'
    )
    numero = models.IntegerField(
        verbose_name='Número da Medição',
        help_text='Sequencial automático por obra e tipo/planilha'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_RASCUNHO,
        verbose_name='Status'
    )
    justificativa_retorno = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificativa de Retorno',
        help_text='Obrigatória caso a medição seja devolvida para correção'
    )
    flag_retorno = models.BooleanField(
        default=False,
        verbose_name='Flag de Retorno',
        help_text='Exibido como alerta no painel da empresa'
    )
    vistoria_pre_medicao = models.ForeignKey(
        'vistorias.Vistoria',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='medicoes_vinculadas',
        verbose_name='Vistoria Pré-Medição Vinculada',
        help_text='Vistoria técnica pré-medição concluída por todos os fiscais da obra (pode ser compartilhada entre mais de um boletim)'
    )
    aprovada_por = models.ForeignKey(
        'accounts.Engenheiro',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='medicoes_aprovadas',
        verbose_name='Aprovada por'
    )
    data_criacao = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Data de Criação'
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em'
    )
    data_aprovacao = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Data de Aprovação'
    )
    data_inicio = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data de Início do Período'
    )
    data_fim = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data de Fim do Período'
    )

    class Meta:
        verbose_name = 'Medição'
        verbose_name_plural = 'Medições'
        ordering = ['obra', '-numero', '-id']

    def __str__(self):
        return f"Medição #{self.numero} ({self.get_tipo_medicao_display()}) - Obra {self.obra.id_obra} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.numero:
            with transaction.atomic():
                qs = Medicao.objects.filter(obra=self.obra, tipo_medicao=self.tipo_medicao)
                if self.tipo_medicao == self.TIPO_ADITIVO and self.orcamento_id:
                    qs = qs.filter(orcamento_id=self.orcamento_id)
                ultimo = qs.select_for_update().order_by('-numero').first()
                self.numero = (ultimo.numero + 1) if ultimo and ultimo.numero else 1
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    @property
    def valor_total(self):
        """
        Calcula dinamicamente o total da medição:
        - Contrato/Aditivo: soma dos itens medidos com os preços da respectiva planilha.
        - Reajuste: valor da nota de reajuste sobre a medição base ou valor informado.
        """
        if self.tipo_medicao == self.TIPO_REAJUSTE:
            if self.valor_reajuste is not None:
                return round(Decimal(self.valor_reajuste), 2)
            if self.medicao_referencia_id and self.medicao_referencia:
                pct = self.reajuste_percentual_aplicado
                if pct is None and self.obra_id:
                    orc_orig = getattr(self.obra, 'orcamento', None)
                    pct = orc_orig.reajuste_percentual if orc_orig else Decimal('0.0000')
                pct = pct or Decimal('0.0000')
                return round(Decimal(str(self.medicao_referencia.valor_total)) * pct, 2)
            return Decimal('0.00')

        total = Decimal('0.0000')
        for item in self.itens.select_related('item_orcamento__orcamento').all():
            total += item.quantidade * item.item_orcamento.valor_unitario_reajustado
        return round(total, 2)


class ItemMedicao(models.Model):
    medicao = models.ForeignKey(
        Medicao,
        on_delete=models.CASCADE,
        related_name='itens',
        verbose_name='Medição'
    )
    item_orcamento = models.ForeignKey(
        'orcamentos.ItemOrcamento',
        on_delete=models.PROTECT,
        related_name='itens_medicao',
        verbose_name='Item do Orçamento'
    )
    quantidade = models.DecimalField(
        max_digits=15,
        decimal_places=4,
        default=Decimal('0.0000'),
        verbose_name='Quantidade Medida'
    )

    class Meta:
        verbose_name = 'Item de Medição'
        verbose_name_plural = 'Itens de Medição'
        ordering = ['item_orcamento__ordem', 'id']
        unique_together = ('medicao', 'item_orcamento')

    def __str__(self):
        return f"Item {self.item_orcamento.codigo} na Medição #{self.medicao.numero}"

    @property
    def valor_unitario_aplicado(self):
        return self.item_orcamento.valor_unitario_reajustado

    @property
    def valor_total(self):
        return round(self.quantidade * self.item_orcamento.valor_unitario_reajustado, 4)


class DocumentoMedicao(models.Model):
    medicao = models.ForeignKey(
        Medicao,
        on_delete=models.CASCADE,
        related_name='documentos',
        verbose_name='Medição'
    )
    arquivo = models.FileField(
        upload_to=medicao_upload_path,
        verbose_name='Arquivo'
    )
    descricao = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Descrição do Documento',
        help_text='Ex: Nota Fiscal, Boleto, Relatório Fotográfico'
    )
    criado_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Criado em'
    )

    class Meta:
        verbose_name = 'Documento de Medição'
        verbose_name_plural = 'Documentos de Medição'
        ordering = ['-criado_em']

    def __str__(self):
        return f"{self.descricao or self.arquivo.name} (Medição #{self.medicao.numero})"
