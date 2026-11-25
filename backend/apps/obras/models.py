import datetime
from django.db import models


class Obra(models.Model):
    STATUS_ATIVA = 'ativa'
    STATUS_PARALISADA = 'paralisada'
    STATUS_CONCLUIDA = 'concluida'
    STATUS_CANCELADA = 'cancelada'

    STATUS_CHOICES = [
        (STATUS_ATIVA, 'Ativa'),
        (STATUS_PARALISADA, 'Paralisada'),
        (STATUS_CONCLUIDA, 'Concluída'),
        (STATUS_CANCELADA, 'Cancelada'),
    ]

    UNIDADE_UN = 'un'
    UNIDADE_M2 = 'm²'
    UNIDADE_HRS = 'hrs'

    UNIDADE_CHOICES = [
        (UNIDADE_UN, 'un'),
        (UNIDADE_M2, 'm²'),
        (UNIDADE_HRS, 'hrs'),
    ]

    id_obra = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        verbose_name='Identificador da Obra',
        help_text='Ex: 001/2026. Gerado automaticamente caso não informado.'
    )
    nome = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Nome da Obra',
        help_text='Título descritivo resumido da obra'
    )
    numero_contrato = models.CharField(
        max_length=100,
        verbose_name='Número do Contrato'
    )
    numero_processo = models.CharField(
        max_length=100,
        verbose_name='Número do Processo'
    )
    objeto_contratado = models.TextField(
        verbose_name='Objeto Contratado'
    )
    cnpj_empresa = models.CharField(
        max_length=14,
        blank=True,
        verbose_name='CNPJ da Empresa'
    )
    endereco = models.TextField(
        verbose_name='Endereço da Obra'
    )
    quantidade = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='Quantidade'
    )
    unidade = models.CharField(
        max_length=20,
        default=UNIDADE_M2,
        verbose_name='Unidade'
    )
    valor_contrato = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='Valor do Contrato (R$)'
    )
    data_inicio = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data de Início'
    )
    previsao_termino = models.DateField(
        null=True,
        blank=True,
        verbose_name='Previsão de Término'
    )
    numero_aditivos = models.IntegerField(
        default=0,
        verbose_name='Número de Aditivos'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_ATIVA,
        verbose_name='Status'
    )
    empresa = models.ForeignKey(
        'accounts.Empresa',
        on_delete=models.PROTECT,
        related_name='obras',
        verbose_name='Empresa Contratada'
    )
    preposto_nome = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Nome do Preposto da Empresa'
    )
    preposto_telefone = models.CharField(
        max_length=50,
        blank=True,
        default='',
        verbose_name='Telefone do Preposto'
    )
    gestor_contrato = models.ForeignKey(
        'accounts.Engenheiro',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='obras_gestor',
        verbose_name='Gestor do Contrato'
    )
    engenheiros = models.ManyToManyField(
        'accounts.Engenheiro',
        blank=True,
        related_name='obras',
        verbose_name='Fiscais'
    )
    limiar_alerta_dias = models.IntegerField(
        default=5,
        verbose_name='Limiar de Alerta de Diário (dias)',
        help_text='Dias sem publicação de diário para disparar alerta'
    )
    visibilidade_tabs = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Visibilidade das Abas no Painel Público',
        help_text='Flags de visibilidade pública por aba (padrão privado)'
    )
    foto_principal_tipo = models.CharField(
        max_length=20,
        blank=True,
        default='',
        choices=[('diario', 'Diário'), ('vistoria', 'Vistoria')],
        verbose_name='Origem da Foto Principal'
    )
    foto_principal_id = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='ID da Foto Principal'
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    DEFAULT_VISIBILIDADE_TABS = {
        'dashboard': False,
        'engenheiros': False,
        'diarios': False,
        'medicoes': False,
        'orcamento': False,
        'cronograma': False,
        'vistorias': False,
        'documentos': False,
        'galeria': False,
    }

    class Meta:
        verbose_name = 'Obra'
        verbose_name_plural = 'Obras'
        ordering = ['-criado_em']

    def __str__(self):
        return f"[{self.id_obra}] {self.nome or self.objeto_contratado[:60]}"

    @property
    def area_total(self):
        return self.quantidade

    @area_total.setter
    def area_total(self, value):
        self.quantidade = value

    def get_visibilidade_tabs(self):
        merged = dict(self.DEFAULT_VISIBILIDADE_TABS)
        if isinstance(self.visibilidade_tabs, dict):
            for k, v in self.visibilidade_tabs.items():
                merged[k] = bool(v)
        return merged

    def is_tab_publica(self, tab):
        return bool(self.get_visibilidade_tabs().get(tab, False))

    @property
    def is_publica(self):
        return self.is_tab_publica('dashboard')

    def save(self, *args, **kwargs):
        # Sincroniza o CNPJ da empresa se ela estiver vinculada
        if self.empresa_id and hasattr(self.empresa, 'cnpj'):
            self.cnpj_empresa = self.empresa.cnpj

        # Gera id_obra sequencial por ano se não for informado
        if not self.id_obra:
            ano = self.data_inicio.year if self.data_inicio else datetime.date.today().year
            sufixo = f"/{ano}"

            # Busca todas as obras que terminam com '/ano'
            obras_ano = Obra.objects.filter(id_obra__endswith=sufixo)
            max_num = 0
            for o in obras_ano:
                try:
                    prefixo = o.id_obra.split('/')[0]
                    num = int(prefixo)
                    if num > max_num:
                        max_num = num
                except (ValueError, IndexError):
                    continue

            self.id_obra = f"{max_num + 1:03d}/{ano}"

        super().save(*args, **kwargs)
        if self.numero_aditivos and self.numero_aditivos > 0:
            self.sync_aditivos_orcamentos()

    @property
    def orcamento(self):
        return (
            self.orcamentos.filter(tipo='original').order_by('id').first()
            or self.orcamentos.order_by('numero_aditivo', 'id').first()
        )

    def sync_aditivos_orcamentos(self):
        """Garante que existam planilhas de aditivo correspondentes a numero_aditivos."""
        from apps.orcamentos.models import Orcamento
        qtd = max(0, int(self.numero_aditivos or 0))
        for i in range(1, qtd + 1):
            Orcamento.objects.get_or_create(
                obra=self,
                tipo=Orcamento.TIPO_ADITIVO,
                numero_aditivo=i,
                defaults={'titulo': f'Aditivo {i:02d}'},
            )


def documento_obra_upload_path(instance, filename):
    obra_id = instance.obra_id if instance.obra_id else 'geral'
    return f"obras/{obra_id}/documentos/{filename}"


class PastaDocumento(models.Model):
    obra = models.ForeignKey(
        Obra,
        on_delete=models.CASCADE,
        related_name='pastas_documento',
        verbose_name='Obra'
    )
    nome = models.CharField(
        max_length=255,
        verbose_name='Nome da Pasta'
    )
    pasta_pai = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='subpastas',
        verbose_name='Pasta Pai'
    )
    eh_drive = models.BooleanField(
        default=False,
        verbose_name='É Pasta do Google Drive'
    )
    link_drive = models.URLField(
        max_length=500,
        null=True,
        blank=True,
        verbose_name='Link do Google Drive'
    )
    publico = models.BooleanField(
        default=False,
        verbose_name='Visível no Painel Público'
    )
    criado_por = models.ForeignKey(
        'accounts.Usuario',
        on_delete=models.PROTECT,
        related_name='pastas_documento_criadas',
        verbose_name='Criado por'
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Pasta de Documento'
        verbose_name_plural = 'Pastas de Documentos'
        ordering = ['eh_drive', 'nome', 'id']

    def __str__(self):
        prefixo = '[Drive] ' if self.eh_drive else ''
        return f"{prefixo}{self.nome} - Obra {self.obra.id_obra}"

    def get_caminho_completo(self):
        partes = [self.nome]
        atual = self.pasta_pai
        visitados = {self.id}
        while atual and atual.id not in visitados:
            visitados.add(atual.id)
            partes.append(atual.nome)
            atual = atual.pasta_pai
        return ' / '.join(reversed(partes))


class DocumentoObra(models.Model):
    TIPO_CONTRATO = 'contrato'
    TIPO_ADITIVO = 'aditivo'
    TIPO_PROJETO = 'projeto'
    TIPO_OUTRO = 'outro'

    TIPO_CHOICES = [
        (TIPO_CONTRATO, 'Contrato'),
        (TIPO_ADITIVO, 'Termo Aditivo'),
        (TIPO_PROJETO, 'Projeto / Desenho Técnico'),
        (TIPO_OUTRO, 'Outro'),
    ]

    obra = models.ForeignKey(
        Obra,
        on_delete=models.CASCADE,
        related_name='documentos',
        verbose_name='Obra'
    )
    pasta = models.ForeignKey(
        PastaDocumento,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='documentos',
        verbose_name='Pasta'
    )
    titulo = models.CharField(
        max_length=255,
        verbose_name='Título do Documento'
    )
    nome_arquivo = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Nome Original do Arquivo'
    )
    arquivo = models.FileField(
        upload_to=documento_obra_upload_path,
        verbose_name='Arquivo'
    )
    tipo = models.CharField(
        max_length=20,
        choices=TIPO_CHOICES,
        default=TIPO_OUTRO,
        verbose_name='Tipo de Documento'
    )
    publico = models.BooleanField(
        default=False,
        verbose_name='Visível no Painel Público'
    )
    tamanho_bytes = models.BigIntegerField(
        default=0,
        verbose_name='Tamanho (bytes)'
    )
    versao = models.IntegerField(
        default=1,
        verbose_name='Versão'
    )
    criado_por = models.ForeignKey(
        'accounts.Usuario',
        on_delete=models.PROTECT,
        related_name='documentos_obra_criados',
        verbose_name='Enviado por'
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
        verbose_name = 'Documento da Obra'
        verbose_name_plural = 'Documentos da Obra'
        ordering = ['titulo', '-criado_em']

    def __str__(self):
        return f"[{self.get_tipo_display()}] {self.titulo} - Obra {self.obra.id_obra}"


class MensagemObra(models.Model):
    CANAL_FISCAIS = 'fiscais'
    CANAL_EMPRESA = 'empresa'

    CANAL_CHOICES = [
        (CANAL_FISCAIS, 'Somente Fiscais'),
        (CANAL_EMPRESA, 'Fiscais e Empresa'),
    ]

    obra = models.ForeignKey(
        Obra,
        on_delete=models.CASCADE,
        related_name='mensagens',
        verbose_name='Obra'
    )
    canal = models.CharField(
        max_length=20,
        choices=CANAL_CHOICES,
        default=CANAL_EMPRESA,
        verbose_name='Canal de Conversa'
    )
    autor = models.ForeignKey(
        'accounts.Usuario',
        on_delete=models.PROTECT,
        related_name='mensagens_obra',
        verbose_name='Autor'
    )
    texto = models.TextField(
        verbose_name='Mensagem / Aviso'
    )
    criado_em = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Enviado em'
    )
    atualizado_em = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em'
    )

    class Meta:
        verbose_name = 'Mensagem da Obra'
        verbose_name_plural = 'Mensagens da Obra'
        ordering = ['criado_em', 'id']

    def __str__(self):
        return f"[{self.get_canal_display()}] {self.autor.nome} - Obra {self.obra.id_obra}"

