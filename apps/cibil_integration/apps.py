from django.apps import AppConfig


class CibilIntigrationConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.cibil_integration'

    def ready(self):
        import apps.cibil_integration.signals
