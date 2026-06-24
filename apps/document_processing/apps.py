from django.apps import AppConfig


class DocumentProcessingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.document_processing"
    
    def ready(self):
        import apps.document_processing.signals
