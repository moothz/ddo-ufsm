from django.apps import AppConfig


class AuditoriaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.auditoria'
    verbose_name = 'Auditoria'

    def ready(self):
        """Registra os modelos no auditlog quando a app é carregada."""
        import apps.auditoria.signals  # noqa
