import datetime
from decimal import Decimal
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
    prazo_dias = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Prazo Original (dias)'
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

        # Calcula previsão de término automaticamente a partir da data de início, prazo e aditivos
        if self.data_inicio and self.prazo_dias is not None:
            total_adit = self._get_total_dias_aditivos_db() if self.pk else 0
            self.previsao_termino = self.data_inicio + datetime.timedelta(
                days=int(self.prazo_dias) + total_adit
            )
        elif (
            self.data_inicio
            and self.previsao_termino
            and self.prazo_dias is None
            and self.previsao_termino >= self.data_inicio
        ):
            total_adit = self._get_total_dias_aditivos_db() if self.pk else 0
            diff = (self.previsao_termino - self.data_inicio).days - total_adit
            if diff >= 0:
                self.prazo_dias = diff
        elif not self.data_inicio and self.prazo_dias is not None:
            self.previsao_termino = None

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

    def _get_total_dias_aditivos_db(self):
        if not self.pk:
            return 0
        agg = AditivoPrazo.objects.filter(obra_id=self.pk).aggregate(total=models.Sum('dias'))
        return int(agg.get('total') or 0)

    @property
    def total_dias_aditivos(self):
        if not self.pk:
            return 0
        return sum((int(a.dias or 0) for a in self.aditivos_prazo.all()), 0)

    @property
    def prazo_total_dias(self):
        if self.prazo_dias is not None:
            return int(self.prazo_dias) + self.total_dias_aditivos
        if self.total_dias_aditivos > 0:
            return self.total_dias_aditivos
        return None

    @property
    def previsao_termino_original(self):
        if self.data_inicio and self.prazo_dias is not None:
            return self.data_inicio + datetime.timedelta(days=int(self.prazo_dias))
        if self.previsao_termino:
            total_adit = self.total_dias_aditivos
            if total_adit > 0:
                return self.previsao_termino - datetime.timedelta(days=total_adit)
            return self.previsao_termino
        return None

    @property
    def previsao_termino_atualizada(self):
        if self.data_inicio and self.prazo_dias is not None:
            return self.data_inicio + datetime.timedelta(
                days=int(self.prazo_dias) + self.total_dias_aditivos
            )
        return self.previsao_termino

    @property
    def total_valor_aditivos(self):
        if not self.pk:
            return Decimal('0.00')
        return sum((Decimal(str(a.valor or 0)) for a in self.aditivos_valor.all()), Decimal('0.00'))

    @property
    def total_reajustes_contratuais(self):
        if not self.pk:
            return Decimal('0.00')
        return sum((Decimal(str(r.valor or 0)) for r in self.reajustes_contratuais.all()), Decimal('0.00'))

    @property
    def percentual_aditivos_valor(self):
        base = self.valor_contrato if self.valor_contrato is not None else Decimal('0.00')
        if base <= Decimal('0.00'):
            return 0.0
        return float(round((self.total_valor_aditivos / base) * Decimal('100.0'), 2))

    @property
    def percentual_reajustes_contratuais(self):
        base = self.valor_contrato if self.valor_contrato is not None else Decimal('0.00')
        if base <= Decimal('0.00'):
            return 0.0
        return float(round((self.total_reajustes_contratuais / base) * Decimal('100.0'), 2))

    @property
    def valor_contrato_atualizado(self):
        base = self.valor_contrato if self.valor_contrato is not None else Decimal('0.00')
        return base + self.total_valor_aditivos + self.total_reajustes_contratuais

    def recalcular_previsao_termino(self, save=True):
        """Recalcula e sincroniza previsao_termino considerando prazo original e aditivos de prazo."""
        if hasattr(self, '_prefetched_objects_cache') and isinstance(self._prefetched_objects_cache, dict):
            self._prefetched_objects_cache.pop('aditivos_prazo', None)

        if self.data_inicio and self.prazo_dias is not None:
            total_adit = self._get_total_dias_aditivos_db()
            nova_previsao = self.data_inicio + datetime.timedelta(
                days=int(self.prazo_dias) + total_adit
            )
            if nova_previsao != self.previsao_termino:
                self.previsao_termino = nova_previsao
                if save and self.pk:
                    Obra.objects.filter(pk=self.pk).update(previsao_termino=nova_previsao)
            return nova_previsao
        return self.previsao_termino

    def get_aditivos_prazo_detalhados(self):
        if not self.pk:
            return []
        base_date = self.previsao_termino_original
        dias_acum = 0
        itens = []
        for idx, ad in enumerate(self.aditivos_prazo.all(), start=1):
            dias_acum += int(ad.dias or 0)
            nova_prev = (base_date + datetime.timedelta(days=dias_acum)) if base_date else None
            prazo_acum = (int(self.prazo_dias) + dias_acum) if self.prazo_dias is not None else None
            itens.append({
                'id': ad.id,
                'ordem': ad.ordem or idx,
                'dias': int(ad.dias),
                'descricao': ad.descricao or '',
                'data_aditivo': ad.data_aditivo.isoformat() if ad.data_aditivo else None,
                'dias_acumulados': dias_acum,
                'prazo_total_acumulado': prazo_acum,
                'nova_previsao_termino': nova_prev.isoformat() if nova_prev else None,
                'criado_em': ad.criado_em,
                'atualizado_em': ad.atualizado_em,
            })
        return itens

    def _calcular_eventos_financeiros(self):
        """
        Calcula a evolução cumulativa real do contrato combinando AditivoValor e
        ReajusteContratual na ordem cronológica/sequencial de inserção.
        """
        if not self.pk:
            return [], [], []

        base_valor = self.valor_contrato if self.valor_contrato is not None else Decimal('0.00')
        aditivos_list = list(self.aditivos_valor.all())
        reajustes_list = list(self.reajustes_contratuais.all())

        eventos = []
        for idx, ad in enumerate(aditivos_list, start=1):
            eventos.append(('aditivo_valor', idx, ad))
        for idx, reaj in enumerate(reajustes_list, start=1):
            eventos.append(('reajuste_contratual', idx, reaj))

        def _sort_key(item):
            tipo, idx, obj = item
            seq = int(getattr(obj, 'sequencia', 0) or 0)
            ts = obj.criado_em.timestamp() if getattr(obj, 'criado_em', None) else 0.0
            tipo_ord = 0 if tipo == 'aditivo_valor' else 1
            return (0 if seq > 0 else 1, seq, ts, tipo_ord, int(obj.ordem or idx), int(obj.id or 0))

        eventos.sort(key=_sort_key)

        acumulado_total = base_valor
        aditivos_acum = Decimal('0.00')
        reajustes_acum = Decimal('0.00')

        aditivos_map = {}
        reajustes_map = {}
        historico = []

        for seq_pos, (tipo, idx, obj) in enumerate(eventos, start=1):
            val = Decimal(str(obj.valor or 0))
            acumulado_total += val
            seq_val = int(getattr(obj, 'sequencia', 0) or 0) or seq_pos
            perc_contrato = (
                float(round((val / base_valor) * Decimal('100.0'), 2))
                if base_valor > Decimal('0.00')
                else 0.0
            )

            if tipo == 'aditivo_valor':
                aditivos_acum += val
                registro = {
                    'id': obj.id,
                    'ordem': obj.ordem or idx,
                    'sequencia': seq_val,
                    'valor': f"{val:.2f}",
                    'percentual_contrato': perc_contrato,
                    'descricao': obj.descricao or '',
                    'data_aditivo': obj.data_aditivo.isoformat() if obj.data_aditivo else None,
                    'valor_aditivos_acumulado': f"{aditivos_acum:.2f}",
                    'valor_contrato_atualizado': f"{acumulado_total:.2f}",
                    'criado_em': obj.criado_em,
                    'atualizado_em': obj.atualizado_em,
                }
                aditivos_map[obj.id] = registro
                historico.append({
                    'tipo': 'aditivo_valor',
                    'id': obj.id,
                    'ordem': obj.ordem or idx,
                    'sequencia': seq_val,
                    'valor': f"{val:.2f}",
                    'percentual_contrato': perc_contrato,
                    'descricao': obj.descricao or '',
                    'data': obj.data_aditivo.isoformat() if obj.data_aditivo else None,
                    'valor_contrato_atualizado': f"{acumulado_total:.2f}",
                    'criado_em': obj.criado_em,
                })
            else:
                reajustes_acum += val
                registro = {
                    'id': obj.id,
                    'ordem': obj.ordem or idx,
                    'sequencia': seq_val,
                    'valor': f"{val:.2f}",
                    'percentual_contrato': perc_contrato,
                    'descricao': obj.descricao or '',
                    'data_reajuste': obj.data_reajuste.isoformat() if obj.data_reajuste else None,
                    'valor_reajustes_acumulado': f"{reajustes_acum:.2f}",
                    'valor_contrato_atualizado': f"{acumulado_total:.2f}",
                    'criado_em': obj.criado_em,
                    'atualizado_em': obj.atualizado_em,
                }
                reajustes_map[obj.id] = registro
                historico.append({
                    'tipo': 'reajuste_contratual',
                    'id': obj.id,
                    'ordem': obj.ordem or idx,
                    'sequencia': seq_val,
                    'valor': f"{val:.2f}",
                    'percentual_contrato': perc_contrato,
                    'descricao': obj.descricao or '',
                    'data': obj.data_reajuste.isoformat() if obj.data_reajuste else None,
                    'valor_contrato_atualizado': f"{acumulado_total:.2f}",
                    'criado_em': obj.criado_em,
                })

        aditivos_detalhados = [aditivos_map[ad.id] for ad in aditivos_list if ad.id in aditivos_map]
        reajustes_detalhados = [reajustes_map[r.id] for r in reajustes_list if r.id in reajustes_map]
        return aditivos_detalhados, reajustes_detalhados, historico

    def get_aditivos_valor_detalhados(self):
        aditivos_detalhados, _, _ = self._calcular_eventos_financeiros()
        return aditivos_detalhados

    def get_reajustes_contratuais_detalhados(self):
        _, reajustes_detalhados, _ = self._calcular_eventos_financeiros()
        return reajustes_detalhados

    def get_historico_financeiro_detalhado(self):
        _, _, historico = self._calcular_eventos_financeiros()
        return historico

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


class AditivoPrazo(models.Model):
    obra = models.ForeignKey(
        Obra,
        on_delete=models.CASCADE,
        related_name='aditivos_prazo',
        verbose_name='Obra'
    )
    ordem = models.PositiveIntegerField(
        default=1,
        verbose_name='Ordem / Sequência'
    )
    dias = models.PositiveIntegerField(
        verbose_name='Dias Adicionados'
    )
    descricao = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Descrição / Justificativa'
    )
    data_aditivo = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data do Aditivo'
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Aditivo de Prazo'
        verbose_name_plural = 'Aditivos de Prazo'
        ordering = ['ordem', 'id']

    def __str__(self):
        return f"Aditivo Prazo #{self.ordem} (+{self.dias}d) - Obra {self.obra.id_obra}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.obra_id:
            self.obra.recalcular_previsao_termino(save=True)

    def delete(self, *args, **kwargs):
        obra = self.obra if self.obra_id else None
        result = super().delete(*args, **kwargs)
        if obra is not None:
            obra.recalcular_previsao_termino(save=True)
        return result


class AditivoValor(models.Model):
    obra = models.ForeignKey(
        Obra,
        on_delete=models.CASCADE,
        related_name='aditivos_valor',
        verbose_name='Obra'
    )
    ordem = models.PositiveIntegerField(
        default=1,
        verbose_name='Ordem / Sequência'
    )
    sequencia = models.PositiveIntegerField(
        default=0,
        verbose_name='Sequência Financeira'
    )
    valor = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='Valor do Aditivo (R$)'
    )
    descricao = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Descrição / Justificativa'
    )
    data_aditivo = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data do Aditivo'
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Aditivo de Valor'
        verbose_name_plural = 'Aditivos de Valor'
        ordering = ['ordem', 'id']

    def __str__(self):
        return f"Aditivo Valor #{self.ordem} (R$ {self.valor}) - Obra {self.obra.id_obra}"


class ReajusteContratual(models.Model):
    obra = models.ForeignKey(
        Obra,
        on_delete=models.CASCADE,
        related_name='reajustes_contratuais',
        verbose_name='Obra'
    )
    ordem = models.PositiveIntegerField(
        default=1,
        verbose_name='Ordem / Sequência'
    )
    sequencia = models.PositiveIntegerField(
        default=0,
        verbose_name='Sequência Financeira'
    )
    valor = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='Valor do Reajuste (R$)'
    )
    descricao = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Descrição / Justificativa'
    )
    data_reajuste = models.DateField(
        null=True,
        blank=True,
        verbose_name='Data do Reajuste'
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Reajuste Contratual'
        verbose_name_plural = 'Reajustes Contratuais'
        ordering = ['ordem', 'id']

    def __str__(self):
        return f"Reajuste Contratual #{self.ordem} (R$ {self.valor}) - Obra {self.obra.id_obra}"

