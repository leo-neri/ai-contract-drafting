from django.urls import path
from . import web_views

urlpatterns = [
    # Página inicial
    path('', web_views.home, name='home'),
    
    # Contratos
    path('contracts/', web_views.contract_list, name='contract_list'),
    path('contracts/new/', web_views.contract_create, name='contract_create'),
    path('contracts/<int:pk>/', web_views.contract_detail, name='contract_detail'),
    
    # Fluxo de criação de contrato
    path('contracts/<int:pk>/context/', web_views.contract_context, name='contract_context'),
    path('contracts/<int:pk>/questions/', web_views.contract_questions, name='contract_questions'),
    path('contracts/<int:pk>/parties/', web_views.contract_parties, name='contract_parties'),
    path('contracts/<int:pk>/generate/', web_views.contract_generate, name='contract_generate'),
    path('contracts/<int:pk>/analyze/', web_views.contract_analyze, name='contract_analyze'),
    
    # Documentos
    path('contracts/<int:pk>/documents/', web_views.document_upload, name='document_upload'),
    path('documents/<int:pk>/', web_views.document_detail, name='document_detail'),
] 