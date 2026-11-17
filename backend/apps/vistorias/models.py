from django.db import models


def vistoria_upload_path(instance, filename):
    obra_id = instance.vistoria.obra_id if instance.vistoria and instance.vistoria.obra_id else 'geral'
    vistoria_id = instance.vistoria_id if instance.vistoria_id else 'temp'
    return f"vistorias/{obra_id}/{vistoria_id}/{filename}"


class Vistoria(models.Model):
    TIPO_ORDINARIA = 'ordinaria'
    TIPO_PRE_MEDICAO = 'pre_medicao'

    TIPO_CHOICES = [
        (TIPO_ORDINARIA, 'Ordinária'),
        (TIPO_PRE_MEDICAO, 'Pré-Medição'),
    ]

    STATUS_AGUARDANDO_PARECERES = 'aguardando_pareceres'
    STATUS_CONCLUIDA = 'concluida'

    STATUS_CHOICES = [
        (STATUS_AGUARDANDO_PARECERES, 'Aguardando Pareceres'),
        (STATUS_CONCLUIDA, 'Concluída'),
    ]

    obra = models.ForeignKey(
        'obras.Obra',
        on_delete=models.CASCADE,
        related_name='vistorias',
        verbose_name='Obra'
    )
    tipo = models.CharField(
        max_length=20,
        choices=TIPO_CHOICES,
        default=TIPO_ORDINARIA,
        verbose_name='Tipo de Vistoria'
    )
    status = models.CharField(
        max_length=25,
        choices=STATUS_CHOICES,
        default=STATUS_CONCLUIDA,
        verbose_name='Status da Vistoria'
    )
    engenheiro = models.ForeignKey(
        'accounts.Engenheiro',
        on_delete=models.PROTECT,
        related_name='vistorias',
        verbose_name='Engenheiro Fiscal Responsável'
    )
    descricao = models.TextField(
        blank=True,
        default='',
        verbose_name='Relatório / Descrição da Vistoria'
    )
    clima = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Condições Climáticas',
        help_text='Lista de condições climáticas (ex: ["seco", "ensolarado"])'
    )
    data_vistoria = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Data da Vistoria'
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em'
    )

    class Meta:
        verbose_name = 'Vistoria Técnica'
        verbose_name_plural = 'Vistorias Técnicas'
        ordering = ['-data_vistoria']

    def __str__(self):
        return f"Vistoria #{self.id} ({self.get_tipo_display()}) - Obra {self.obra.id_obra} por {self.engenheiro.usuario.nome}"

    def atualizar_status_conclusao(self):
        """
        Para vistorias do tipo pré-medição:
        Verifica se todos os fiscais da obra (obra.engenheiros) registraram seus pareceres.
        Se sim, marca como concluída. Caso contrário, aguardando pareceres.
        Para vistorias ordinárias, permanece sempre concluída.
        """
        if self.tipo != self.TIPO_PRE_MEDICAO:
            if self.status != self.STATUS_CONCLUIDA:
                self.status = self.STATUS_CONCLUIDA
                self.save(update_fields=['status', 'atualizado_em'])
            return self.status

        fiscais_obra_ids = set(self.obra.engenheiros.values_list('id', flat=True))
        if not fiscais_obra_ids:
            # Caso a obra não tenha fiscais vinculados cadastrados, conclui se houver ao menos 1 parecer
            if self.pareceres.exists():
                self.status = self.STATUS_CONCLUIDA
            else:
                self.status = self.STATUS_AGUARDANDO_PARECERES
        else:
            pareceres_fiscais_ids = set(self.pareceres.values_list('engenheiro_id', flat=True))
            if fiscais_obra_ids.issubset(pareceres_fiscais_ids):
                self.status = self.STATUS_CONCLUIDA
            else:
                self.status = self.STATUS_AGUARDANDO_PARECERES

        self.save(update_fields=['status', 'atualizado_em'])
        return self.status


class ParecerVistoria(models.Model):
    vistoria = models.ForeignKey(
        Vistoria,
        on_delete=models.CASCADE,
        related_name='pareceres',
        verbose_name='Vistoria'
    )
    engenheiro = models.ForeignKey(
        'accounts.Engenheiro',
        on_delete=models.PROTECT,
        related_name='pareceres_vistoria',
        verbose_name='Engenheiro Fiscal'
    )
    descricao = models.TextField(
        verbose_name='Parecer Técnico do Fiscal'
    )
    clima = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Condições Climáticas',
        help_text='Condições observadas pelo fiscal'
    )
    criado_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Criado em'
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em'
    )

    class Meta:
        verbose_name = 'Parecer Técnico de Vistoria'
        verbose_name_plural = 'Pareceres Técnicos de Vistoria'
        unique_together = ('vistoria', 'engenheiro')
        ordering = ['criado_em']

    def __str__(self):
        return f"Parecer de {self.engenheiro.usuario.nome} na Vistoria #{self.vistoria_id}"


class FotoVistoria(models.Model):
    vistoria = models.ForeignKey(
        Vistoria,
        on_delete=models.CASCADE,
        related_name='fotos',
        verbose_name='Vistoria'
    )
    parecer = models.ForeignKey(
        ParecerVistoria,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='fotos',
        verbose_name='Parecer Associado'
    )
    arquivo = models.FileField(
        upload_to=vistoria_upload_path,
        verbose_name='Arquivo de Foto'
    )
    legenda = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Legenda'
    )
    publico = models.BooleanField(
        default=False,
        verbose_name='Exibir no Painel Público'
    )
    ordem = models.IntegerField(
        default=0,
        verbose_name='Ordem'
    )
    criado_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Criado em'
    )

    class Meta:
        verbose_name = 'Foto de Vistoria'
        verbose_name_plural = 'Fotos de Vistorias'
        ordering = ['ordem', 'criado_em']

    def __str__(self):
        return f"Foto #{self.id} (Vistoria #{self.vistoria_id}) - {self.legenda or self.arquivo.name}"


class ProblemaObra(models.Model):
    obra = models.ForeignKey(
        'obras.Obra',
        on_delete=models.CASCADE,
        related_name='problemas_reportados',
        verbose_name='Obra'
    )
    reportado_por = models.ForeignKey(
        'accounts.Usuario',
        on_delete=models.PROTECT,
        related_name='problemas_obra_reportados',
        verbose_name='Reportado por'
    )
    descricao = models.TextField(
        verbose_name='Descrição do Problema'
    )
    criado_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Data do Registro'
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em'
    )

    class Meta:
        verbose_name = 'Problema Reportado em Obra'
        verbose_name_plural = 'Problemas Reportados em Obra'
        ordering = ['-criado_em']

    def __str__(self):
        return f"Problema #{self.id} - Obra {self.obra.id_obra}"
