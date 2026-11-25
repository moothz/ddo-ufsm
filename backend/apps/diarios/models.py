from django.db import models
from django.utils import timezone


def diario_upload_path(instance, filename):
    obra_id = instance.diario.obra_id if instance.diario and instance.diario.obra_id else 'geral'
    diario_id = instance.diario_id if instance.diario_id else 'temp'
    return f"diarios/{obra_id}/{diario_id}/{filename}"


class Diario(models.Model):
    obra = models.ForeignKey(
        'obras.Obra',
        on_delete=models.CASCADE,
        related_name='diarios',
        verbose_name='Obra'
    )
    empresa = models.ForeignKey(
        'accounts.Empresa',
        on_delete=models.PROTECT,
        related_name='diarios',
        verbose_name='Empresa'
    )
    descricao = models.TextField(
        verbose_name='Descrição das Atividades'
    )
    clima = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Condições Climáticas',
        help_text='Lista de condições climáticas (ex: ["seco", "ensolarado"])'
    )
    dia_trabalhado = models.BooleanField(
        default=True,
        verbose_name='Dia Trabalhado',
        help_text='Indica se houve expediente/serviços executados na obra neste dia'
    )
    publico = models.BooleanField(
        default=True,
        verbose_name='Exibir no Painel Público',
        help_text='Quando falso, oculta este diário no portal público mesmo com a aba Diários pública'
    )
    data_publicacao = models.DateTimeField(
        default=timezone.now,
        verbose_name='Data de Publicação'
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em'
    )
    visto_por = models.ForeignKey(
        'accounts.Engenheiro',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='diarios_vistos',
        verbose_name='Visto por'
    )
    data_visto = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Data do Visto'
    )
    colaboradores = models.ManyToManyField(
        'colaboradores.Colaborador',
        blank=True,
        related_name='diarios',
        verbose_name='Colaboradores Presentes'
    )

    class Meta:
        verbose_name = 'Diário de Obra'
        verbose_name_plural = 'Diários de Obra'
        ordering = ['-data_publicacao']

    def __str__(self):
        return f"Diário #{self.id} - Obra {self.obra.id_obra} ({self.data_publicacao.strftime('%d/%m/%Y') if self.data_publicacao else ''})"


class AnexoDiario(models.Model):
    TIPO_FOTO = 'foto'
    TIPO_VIDEO = 'video'
    TIPO_AUDIO = 'audio'

    TIPO_CHOICES = [
        (TIPO_FOTO, 'Foto'),
        (TIPO_VIDEO, 'Vídeo'),
        (TIPO_AUDIO, 'Áudio'),
    ]

    diario = models.ForeignKey(
        Diario,
        on_delete=models.CASCADE,
        related_name='anexos',
        verbose_name='Diário'
    )
    arquivo = models.FileField(
        upload_to=diario_upload_path,
        verbose_name='Arquivo'
    )
    tipo = models.CharField(
        max_length=10,
        choices=TIPO_CHOICES,
        default=TIPO_FOTO,
        verbose_name='Tipo de Anexo'
    )
    publico = models.BooleanField(
        default=True,
        verbose_name='Exibir no Painel Público'
    )
    legenda = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Legenda'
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
        verbose_name = 'Anexo de Diário'
        verbose_name_plural = 'Anexos de Diário'
        ordering = ['ordem', 'criado_em']

    def __str__(self):
        return f"[{self.get_tipo_display()}] {self.legenda or self.arquivo.name}"


class ComentarioDiario(models.Model):
    diario = models.ForeignKey(
        Diario,
        on_delete=models.CASCADE,
        related_name='comentarios',
        verbose_name='Diário'
    )
    engenheiro = models.ForeignKey(
        'accounts.Engenheiro',
        on_delete=models.PROTECT,
        related_name='comentarios_diarios',
        verbose_name='Engenheiro Fiscal'
    )
    texto = models.TextField(
        verbose_name='Texto do Comentário'
    )
    criado_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Criado em'
    )

    class Meta:
        verbose_name = 'Comentário de Diário'
        verbose_name_plural = 'Comentários de Diários'
        ordering = ['criado_em']

    def __str__(self):
        return f"Comentário de {self.engenheiro.usuario.nome} no Diário #{self.diario_id}"
