from django.apps import AppConfig
from django.conf import settings


class PdfProcessingAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'pdf_processing_app'

    def ready(self):
        """Inicialização do aplicativo"""
        pass
    
    def get_pdf_service(self):
        """Retorna uma instância do serviço de PDF"""
        from .services import PDFService
        return PDFService()
