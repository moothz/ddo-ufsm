from django.db import models


class Colaborador(models.Model):
    empresa = models.ForeignKey(
        'accounts.Empresa',
        on_delete=models.CASCADE,
        related_name='colaboradores',
        verbose_name='Empresa'
    )
    nome = models.CharField(
        max_length=255,
        verbose_name='Nome do Colaborador'
    )
    cargo = models.CharField(
        max_length=255,
        verbose_name='Cargo / Função'
    )
    ativo = models.BooleanField(
        default=True,
        verbose_name='Ativo',
        help_text='Indica se o colaborador está em atividade pela empresa'
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Colaborador'
        verbose_name_plural = 'Colaboradores'
        ordering = ['nome']

    def __str__(self):
        return f"{self.nome} ({self.cargo}) - {self.empresa}"
