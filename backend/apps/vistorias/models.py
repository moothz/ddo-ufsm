from django.db import models


def vistoria_upload_path(instance, filename):
    obra_id = instance.vistoria.obra_id if instance.vistoria and instance.vistoria.obra_id else 'geral'
    vistoria_id = instance.vistoria_id if instance.vistoria_id else 'temp'
    return f"vistorias/{obra_id}/{vistoria_id}/{filename}"


class Vistoria(models.Model):
    obra = models.ForeignKey(
        'obras.Obra',
        on_delete=models.CASCADE,
        related_name='vistorias',
        verbose_name='Obra'
    )
    engenheiro = models.ForeignKey(
        'accounts.Engenheiro',
        on_delete=models.PROTECT,
        related_name='vistorias',
        verbose_name='Engenheiro Fiscal'
    )
    descricao = models.TextField(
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
        return f"Vistoria #{self.id} - Obra {self.obra.id_obra} por {self.engenheiro.usuario.nome}"


class FotoVistoria(models.Model):
    vistoria = models.ForeignKey(
        Vistoria,
        on_delete=models.CASCADE,
        related_name='fotos',
        verbose_name='Vistoria'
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
        default=True,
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
