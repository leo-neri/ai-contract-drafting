from django.shortcuts import render
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.conf import settings
import os

from .models import Contract, ContractTemplate, ContractContext, Document
from .serializers import (
    ContractSerializer,
    ContractTemplateSerializer,
    ContractContextSerializer,
    DocumentSerializer
)
from .use_cases import ContractCreationUseCase

from ai_integration_app.services import OpenAIService, ClaudeService
from docs_integration_app.services import GoogleDocsService

class ContractTemplateViewSet(viewsets.ModelViewSet):
    queryset = ContractTemplate.objects.all()
    serializer_class = ContractTemplateSerializer

class ContractViewSet(viewsets.ModelViewSet):
    queryset = Contract.objects.all()
    serializer_class = ContractSerializer
    
    def get_use_case(self):
        """Instancia e retorna o caso de uso com suas dependências"""
        # Por padrão, usar o Claude
        anthropic_api_key = os.getenv('ANTHROPIC_API_KEY', getattr(settings, 'ANTHROPIC_API_KEY', None))
        anthropic_model = os.getenv('ANTHROPIC_MODEL', getattr(settings, 'ANTHROPIC_MODEL', 'claude-3-7-sonnet-20250219'))
        
        # Se não tiver a chave do Claude, usa OpenAI como fallback
        if not anthropic_api_key:
            ai_service = OpenAIService(
                api_key=settings.OPENAI_API_KEY,
                model=settings.OPENAI_MODEL if hasattr(settings, 'OPENAI_MODEL') else 'gpt-4'
            )
            print("Usando OpenAI como fallback devido à falta da chave API do Anthropic")
        else:
            # Usar Claude como padrão
            ai_service = ClaudeService(
                api_key=anthropic_api_key,
                model=anthropic_model
            )
            print(f"Usando Anthropic Claude com modelo: {anthropic_model}")
        
        docs_service = GoogleDocsService(
            credentials_path=settings.GOOGLE_CREDENTIALS_PATH
        )
        
        return ContractCreationUseCase(
            ai_service=ai_service,
            docs_service=docs_service
        )
    
    @action(detail=False, methods=['post'])
    def create_contract(self, request):
        """Endpoint para criar um novo contrato"""
        user_id = request.user.id
        template_id = request.data.get('template_id')
        title = request.data.get('title')
        
        use_case = self.get_use_case()
        contract_id = use_case.create_contract(user_id, template_id, title)
        
        return Response({
            'contract_id': contract_id,
            'message': 'Contrato criado com sucesso'
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def process_context(self, request, pk=None):
        """Endpoint para processar o contexto do contrato"""
        transcript = request.data.get('transcript', '')
        additional_info = request.data.get('additional_info', '')
        
        use_case = self.get_use_case()
        result = use_case.process_context(pk, transcript, additional_info)
        
        return Response(result)
    
    @action(detail=True, methods=['get'])
    def generate_questions(self, request, pk=None):
        """Endpoint para gerar perguntas baseadas no contexto"""
        use_case = self.get_use_case()
        result = use_case.generate_questions(pk)
        
        return Response(result)
    
    @action(detail=True, methods=['post'])
    def update_with_answers(self, request, pk=None):
        """Endpoint para atualizar o contexto com respostas"""
        answers = request.data.get('answers', {})
        
        use_case = self.get_use_case()
        result = use_case.update_context_with_answers(pk, answers)
        
        return Response(result)
    
    @action(detail=True, methods=['post'])
    def generate_document(self, request, pk=None):
        """Endpoint para gerar o documento de contrato"""
        use_case = self.get_use_case()
        result = use_case.generate_contract_document(pk)
        
        return Response(result)
    
    @action(detail=True, methods=['get'])
    def analyze_compliance(self, request, pk=None):
        """Endpoint para analisar conformidade do contrato"""
        use_case = self.get_use_case()
        result = use_case.analyze_compliance(pk)
        
        return Response(result)

class DocumentViewSet(viewsets.ModelViewSet):
    queryset = Document.objects.all()
    serializer_class = DocumentSerializer
    
    def perform_create(self, serializer):
        """Processa o PDF ao criar um novo documento"""
        document = serializer.save()
        if document.content_type == 'application/pdf':
            from pdf_processing_app.services import PDFService
            pdf_service = PDFService()
            document.extracted_text = pdf_service.extract_text(document.file.path)
            document.save()
