# Advogado AI - Documentação Técnica do MVP

## Visão Geral

O Advogado AI é um sistema de assistência jurídica baseado em IA que simplifica a criação de contratos. Este MVP foca especificamente na geração e revisão de contratos de **Opção de Compra de Quotas**, com uma arquitetura que prioriza simplicidade e eficácia.

## Arquitetura

A aplicação segue uma arquitetura em camadas baseada em princípios SOLID, usando Django como framework principal:

```
├── Frontend (React)
├── Backend (Django)
│   ├── API (Django REST Framework)
│   ├── Aplicação (Casos de Uso/Serviços)
│   ├── Domínio (Modelos/Regras de Negócio)
│   └── Infraestrutura (Persistência/Integrações)
└── Integrações Externas
    ├── OpenAI API
    ├── Anthropic API (Claude)
    └── Google Docs API
```

## Estrutura do Projeto

```
advogado_ai/
├── frontend/              # Aplicação React
├── manage.py
├── advogado_ai/           # Configurações do Django
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── users_app/             # Gerenciamento de usuários
├── contracts_app/         # Core da aplicação
├── ai_integration_app/    # Integrações com IAs
├── docs_integration_app/  # Integração com Google Docs
├── pdf_processing_app/    # Processamento de PDFs
└── tests/
    ├── unit/
    ├── integration/
    └── e2e/
```

## Componentes do MVP

### 1. users_app
- Autenticação e autorização básicas
- Perfis de usuário simplificados
- Sem hierarquias complexas (líderes, etc.) no MVP

### 2. contracts_app
- Model específico para contrato de Opção de Compra de Quotas
- Campos para armazenar todas as informações necessárias
- Gerenciamento do fluxo de trabalho simplificado (apenas etapas 1-8)

### 3. ai_integration_app
- Adaptadores para OpenAI e Claude
- Prompts pré-configurados para:
  - Análise de contexto
  - Geração de questionários
  - Criação de minutas
  - Análise de conformidade

### 4. docs_integration_app
- Integração com Google Docs API
- Criação de documentos formatados
- Aplicação de estilos (headings, body text)
- Acesso via OAuth2

### 5. pdf_processing_app
- Upload e processamento de PDFs de minutas existentes
- Extração de texto para análise pela IA
- Comparação entre minutas

## Entidades e Modelos de Dados

### User
```python
# users_app/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    email = models.EmailField(unique=True)
    organization = models.CharField(max_length=255, blank=True)
    
    class Meta:
        db_table = 'users'
```

### ContractTemplate
```python
# contracts_app/models.py
from django.db import models

class ContractTemplate(models.Model):
    """Template base para contratos de Opção de Compra de Quotas"""
    name = models.CharField(max_length=255)
    description = models.TextField()
    content = models.TextField()
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'contract_templates'
```

### Contract
```python
# contracts_app/models.py
from django.db import models
from users_app.models import User

class Contract(models.Model):
    """Model principal para contratos"""
    STATUS_CHOICES = [
        ('draft', 'Rascunho'),
        ('analyzing', 'Em Análise'),
        ('completed', 'Concluído'),
    ]
    
    # Informações básicas
    title = models.CharField(max_length=255)
    template = models.ForeignKey(ContractTemplate, on_delete=models.PROTECT)
    creator = models.ForeignKey(User, on_delete=models.PROTECT, related_name='created_contracts')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    google_doc_id = models.CharField(max_length=255, blank=True, null=True)
    
    # Metadados
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Dados específicos para o template (formato JSON)
    template_data = models.JSONField(default=dict)
    
    class Meta:
        db_table = 'contracts'
```

### ContractContext
```python
# contracts_app/models.py
from django.db import models

class ContractContext(models.Model):
    """Armazena o contexto da negociação e informações adicionais"""
    contract = models.OneToOneField(Contract, on_delete=models.CASCADE, related_name='context')
    transcript = models.TextField(blank=True)
    additional_info = models.TextField(blank=True)
    
    # Informações coletadas no formulário
    company_name = models.CharField(max_length=255, blank=True)
    company_address = models.TextField(blank=True)
    company_cnpj = models.CharField(max_length=20, blank=True)
    representatives = models.JSONField(default=list)
    
    # Dados específicos para Opção de Compra de Quotas
    quote_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    total_quotes = models.IntegerField(null=True, blank=True)
    option_period = models.IntegerField(null=True, blank=True)  # Em meses
    
    # Outras informações
    extracted_data = models.JSONField(default=dict)  # Dados extraídos pela IA
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'contract_contexts'
```

### Document
```python
# contracts_app/models.py
from django.db import models

class Document(models.Model):
    """Documentos associados ao contrato (uploads, PDFs, etc.)"""
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name='documents')
    
    name = models.CharField(max_length=255)
    file = models.FileField(upload_to='documents/')
    content_type = models.CharField(max_length=100)  # MIME type
    
    # Para PDFs analisados
    extracted_text = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'documents'
```

## Interfaces de Serviço

### AIService
```python
# ai_integration_app/interfaces.py
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class AIServiceInterface(ABC):
    @abstractmethod
    def analyze_context(self, transcript: str, additional_info: str) -> Dict[str, Any]:
        """Analisa transcrição e informações adicionais para extrair dados relevantes"""
        pass
    
    @abstractmethod
    def generate_questions(self, context: Dict[str, Any]) -> List[Dict[str, str]]:
        """Gera questionário baseado no contexto"""
        pass
    
    @abstractmethod
    def generate_contract(self, template_id: str, data: Dict[str, Any]) -> str:
        """Gera contrato baseado no template e dados fornecidos"""
        pass
    
    @abstractmethod
    def analyze_compliance(self, contract_text: str) -> List[Dict[str, Any]]:
        """Analisa conformidade do contrato"""
        pass
```

### GoogleDocsService
```python
# docs_integration_app/interfaces.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class GoogleDocsServiceInterface(ABC):
    @abstractmethod
    def create_document(self, title: str, content: str) -> str:
        """Cria documento no Google Docs e retorna o ID"""
        pass
    
    @abstractmethod
    def update_document(self, doc_id: str, content: str) -> bool:
        """Atualiza documento existente"""
        pass
    
    @abstractmethod
    def format_document(self, doc_id: str, formatting_instructions: Dict[str, Any]) -> bool:
        """Aplica formatação ao documento (headings, estilos)"""
        pass
    
    @abstractmethod
    def get_document_content(self, doc_id: str) -> str:
        """Obtém conteúdo do documento"""
        pass
```

### PDFService
```python
# pdf_processing_app/interfaces.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class PDFServiceInterface(ABC):
    @abstractmethod
    def extract_text(self, pdf_file_path: str) -> str:
        """Extrai texto de um arquivo PDF"""
        pass
    
    @abstractmethod
    def analyze_structure(self, pdf_text: str) -> Dict[str, Any]:
        """Analisa estrutura do contrato em PDF"""
        pass
```

## Implementações

### OpenAIService
```python
# ai_integration_app/services.py
import openai
from typing import Dict, Any, List
from .interfaces import AIServiceInterface
from .prompts import (
    CONTEXT_ANALYSIS_PROMPT, 
    QUESTION_GENERATION_PROMPT, 
    CONTRACT_GENERATION_PROMPT,
    COMPLIANCE_ANALYSIS_PROMPT
)

class OpenAIService(AIServiceInterface):
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        openai.api_key = api_key
    
    def analyze_context(self, transcript: str, additional_info: str) -> Dict[str, Any]:
        prompt = CONTEXT_ANALYSIS_PROMPT.format(
            transcript=transcript,
            additional_info=additional_info
        )
        
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Você é um assistente jurídico especializado em contratos."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1
        )
        
        # Processar a resposta para extrair dados estruturados
        try:
            return self._parse_json_response(response.choices[0].message.content)
        except Exception as e:
            # Fallback para estrutura básica em caso de erro
            return {"extracted_data": {}, "error": str(e)}
    
    def generate_questions(self, context: Dict[str, Any]) -> List[Dict[str, str]]:
        prompt = QUESTION_GENERATION_PROMPT.format(context=context)
        
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Você é um assistente jurídico especializado em contratos."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        
        try:
            return self._parse_json_response(response.choices[0].message.content)
        except Exception as e:
            return [{"question": "Ocorreu um erro ao gerar perguntas", "error": str(e)}]
    
    def generate_contract(self, template_id: str, data: Dict[str, Any]) -> str:
        # Obter template do banco de dados
        from contracts_app.models import ContractTemplate
        template = ContractTemplate.objects.get(id=template_id)
        
        prompt = CONTRACT_GENERATION_PROMPT.format(
            template=template.content,
            data=data
        )
        
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Você é um assistente jurídico especializado em contratos."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        
        return response.choices[0].message.content
    
    def analyze_compliance(self, contract_text: str) -> List[Dict[str, Any]]:
        prompt = COMPLIANCE_ANALYSIS_PROMPT.format(contract=contract_text)
        
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Você é um assistente jurídico especializado em contratos."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        
        try:
            return self._parse_json_response(response.choices[0].message.content)
        except Exception as e:
            return [{"issue": "Ocorreu um erro na análise", "error": str(e)}]
    
    def _parse_json_response(self, response_text: str) -> Any:
        import json
        import re
        
        # Tenta encontrar JSON entre triplas crases
        json_match = re.search(r'```json\n([\s\S]*?)\n```', response_text)
        if json_match:
            return json.loads(json_match.group(1))
        
        # Tenta encontrar JSON entre crases simples
        json_match = re.search(r'`([\s\S]*?)`', response_text)
        if json_match:
            return json.loads(json_match.group(1))
        
        # Tenta carregar a resposta completa como JSON
        try:
            return json.loads(response_text)
        except:
            # Tenta encontrar qualquer estrutura JSON na resposta
            try:
                json_like = re.search(r'(\{.*\}|\[.*\])', response_text, re.DOTALL)
                if json_like:
                    return json.loads(json_like.group(1))
            except:
                pass
            
            raise ValueError("Não foi possível extrair JSON da resposta")
```

### GoogleDocsServiceImpl
```python
# docs_integration_app/services.py
from typing import Dict, Any
from google.oauth2 import service_account
from googleapiclient.discovery import build
from .interfaces import GoogleDocsServiceInterface

class GoogleDocsService(GoogleDocsServiceInterface):
    def __init__(self, credentials_path: str):
        self.credentials = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=['https://www.googleapis.com/auth/documents']
        )
        self.service = build('docs', 'v1', credentials=self.credentials)
    
    def create_document(self, title: str, content: str) -> str:
        """Cria documento no Google Docs e retorna o ID"""
        document = self.service.documents().create(body={'title': title}).execute()
        doc_id = document.get('documentId')
        
        # Insere o conteúdo
        self.update_document(doc_id, content)
        
        return doc_id
    
    def update_document(self, doc_id: str, content: str) -> bool:
        """Atualiza documento existente"""
        requests = [
            {
                'insertText': {
                    'location': {
                        'index': 1,
                    },
                    'text': content
                }
            }
        ]
        
        self.service.documents().batchUpdate(
            documentId=doc_id, 
            body={'requests': requests}
        ).execute()
        
        return True
    
    def format_document(self, doc_id: str, formatting_instructions: Dict[str, Any]) -> bool:
        """Aplica formatação ao documento (headings, estilos)"""
        # Obtém o documento para análise
        document = self.service.documents().get(documentId=doc_id).execute()
        
        # Prepara requests de formatação com base na análise do documento
        requests = self._prepare_formatting_requests(document, formatting_instructions)
        
        # Executa as requisições de formatação
        if requests:
            self.service.documents().batchUpdate(
                documentId=doc_id, 
                body={'requests': requests}
            ).execute()
        
        return True
    
    def get_document_content(self, doc_id: str) -> str:
        """Obtém conteúdo do documento"""
        document = self.service.documents().get(documentId=doc_id).execute()
        content = ""
        
        for element in document.get('body').get('content'):
            if 'paragraph' in element:
                for paragraph_element in element.get('paragraph').get('elements'):
                    if 'textRun' in paragraph_element:
                        content += paragraph_element.get('textRun').get('content')
        
        return content
    
    def _prepare_formatting_requests(self, document, formatting_instructions):
        """Prepara requisições de formatação baseadas nas instruções"""
        requests = []
        
        # Implementação para identificar headings e aplicar estilos
        # Este é um exemplo simplificado e deve ser expandido
        for instruction in formatting_instructions.get('heading_styles', []):
            # Localiza texto que corresponde ao padrão de heading
            # e aplica o estilo correspondente
            pass
        
        return requests
```

### PDFServiceImpl
```python
# pdf_processing_app/services.py
import PyPDF2
from typing import Dict, Any
from .interfaces import PDFServiceInterface

class PDFService(PDFServiceInterface):
    def extract_text(self, pdf_file_path: str) -> str:
        """Extrai texto de um arquivo PDF"""
        text = ""
        with open(pdf_file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page_num in range(len(reader.pages)):
                text += reader.pages[page_num].extract_text()
        
        return text
    
    def analyze_structure(self, pdf_text: str) -> Dict[str, Any]:
        """Análise básica da estrutura do contrato em PDF"""
        import re
        
        # Identificar cabeçalho
        header_match = re.search(r'^(.*?)(?=CLÁUSULA|Cláusula|CLAUSULA|Clausula)', pdf_text, re.DOTALL)
        header = header_match.group(1).strip() if header_match else ""
        
        # Identificar cláusulas
        clauses = []
        clause_pattern = r'(CLÁUSULA|Cláusula|CLAUSULA|Clausula)\s+(\w+|[0-9]+)[\.:\s-]+([^\n]+)(?:\n|$)(.*?)(?=(CLÁUSULA|Cláusula|CLAUSULA|Clausula)|$)'
        for match in re.finditer(clause_pattern, pdf_text, re.DOTALL):
            clausula_type = match.group(1)
            clausula_num = match.group(2)
            clausula_title = match.group(3).strip()
            clausula_content = match.group(4).strip()
            
            clauses.append({
                'number': clausula_num,
                'title': clausula_title,
                'content': clausula_content
            })
        
        # Identificar assinaturas e partes finais
        # Este é um exemplo básico e deve ser expandido
        signatures_match = re.search(r'(Assinaturas|ASSINATURAS|assinaturas|Assinatura|ASSINATURA)(.*?)$', pdf_text, re.DOTALL)
        signatures = signatures_match.group(2).strip() if signatures_match else ""
        
        return {
            'header': header,
            'clauses': clauses,
            'signatures': signatures
        }
```

## Casos de Uso

### ContractCreationUseCase
```python
# contracts_app/use_cases.py
from typing import Dict, Any
from .models import Contract, ContractContext, ContractTemplate
from ai_integration_app.interfaces import AIServiceInterface
from docs_integration_app.interfaces import GoogleDocsServiceInterface

class ContractCreationUseCase:
    def __init__(
        self, 
        ai_service: AIServiceInterface,
        docs_service: GoogleDocsServiceInterface
    ):
        self.ai_service = ai_service
        self.docs_service = docs_service
    
    def create_contract(self, user_id: int, template_id: int, title: str) -> int:
        """Cria um novo contrato e retorna seu ID"""
        template = ContractTemplate.objects.get(id=template_id)
        
        contract = Contract.objects.create(
            title=title,
            template=template,
            creator_id=user_id,
            status='draft'
        )
        
        # Inicializa o contexto vazio
        ContractContext.objects.create(contract=contract)
        
        return contract.id
    
    def process_context(self, contract_id: int, transcript: str, additional_info: str) -> Dict[str, Any]:
        """Processa informações de contexto e atualiza o contrato"""
        contract = Contract.objects.get(id=contract_id)
        context = ContractContext.objects.get(contract=contract)
        
        # Atualiza o contexto com as informações fornecidas
        context.transcript = transcript
        context.additional_info = additional_info
        
        # Usa IA para extrair dados relevantes
        extracted_data = self.ai_service.analyze_context(transcript, additional_info)
        context.extracted_data = extracted_data
        
        # Atualiza campos específicos com base nos dados extraídos
        if 'company_name' in extracted_data:
            context.company_name = extracted_data['company_name']
        if 'company_address' in extracted_data:
            context.company_address = extracted_data['company_address']
        if 'company_cnpj' in extracted_data:
            context.company_cnpj = extracted_data['company_cnpj']
        if 'representatives' in extracted_data:
            context.representatives = extracted_data['representatives']
        if 'quote_value' in extracted_data:
            context.quote_value = extracted_data['quote_value']
        if 'total_quotes' in extracted_data:
            context.total_quotes = extracted_data['total_quotes']
        if 'option_period' in extracted_data:
            context.option_period = extracted_data['option_period']
        
        context.save()
        
        # Atualiza os dados do template no contrato
        contract.template_data.update(extracted_data)
        contract.save()
        
        return {
            'contract_id': contract.id,
            'extracted_data': extracted_data
        }
    
    def generate_questions(self, contract_id: int) -> Dict[str, Any]:
        """Gera perguntas baseadas no contexto atual do contrato"""
        contract = Contract.objects.get(id=contract_id)
        context = ContractContext.objects.get(contract=contract)
        
        # Prepara o contexto para a IA
        ai_context = {
            'transcript': context.transcript,
            'additional_info': context.additional_info,
            'extracted_data': context.extracted_data,
            'contract_type': 'Opção de Compra de Quotas'
        }
        
        # Gera perguntas usando IA
        questions = self.ai_service.generate_questions(ai_context)
        
        return {
            'contract_id': contract.id,
            'questions': questions
        }
    
    def update_context_with_answers(self, contract_id: int, answers: Dict[str, Any]) -> Dict[str, Any]:
        """Atualiza o contexto com as respostas do usuário"""
        contract = Contract.objects.get(id=contract_id)
        context = ContractContext.objects.get(contract=contract)
        
        # Atualiza os dados extraídos com as respostas
        updated_data = context.extracted_data.copy()
        updated_data.update(answers)
        context.extracted_data = updated_data
        
        # Atualiza campos específicos se presentes nas respostas
        fields_mapping = {
            'company_name': 'company_name',
            'company_address': 'company_address',
            'company_cnpj': 'company_cnpj',
            'representatives': 'representatives',
            'quote_value': 'quote_value',
            'total_quotes': 'total_quotes',
            'option_period': 'option_period'
        }
        
        for answer_key, model_field in fields_mapping.items():
            if answer_key in answers:
                setattr(context, model_field, answers[answer_key])
        
        context.save()
        
        # Atualiza os dados do template no contrato
        contract.template_data.update(answers)
        contract.save()
        
        return {
            'contract_id': contract.id,
            'updated_data': updated_data
        }
    
    def generate_contract_document(self, contract_id: int) -> Dict[str, Any]:
        """Gera o documento de contrato e o salva no Google Docs"""
        contract = Contract.objects.get(id=contract_id)
        
        # Gera o conteúdo do contrato usando IA
        contract_content = self.ai_service.generate_contract(
            str(contract.template.id), 
            contract.template_data
        )
        
        # Cria documento no Google Docs
        doc_id = self.docs_service.create_document(
            title=contract.title,
            content=contract_content
        )
        
        # Atualiza o contrato com o ID do documento
        contract.google_doc_id = doc_id
        contract.status = 'analyzing'
        contract.save()
        
        # Aplica formatação ao documento
        formatting_instructions = {
            'heading_styles': [
                {'text': 'CLÁUSULA', 'style': 'HEADING_1'},
                {'text': 'Subcláusula', 'style': 'HEADING_2'}
            ]
        }
        self.docs_service.format_document(doc_id, formatting_instructions)
        
        return {
            'contract_id': contract.id,
            'google_doc_id': doc_id,
            'document_url': f"https://docs.google.com/document/d/{doc_id}/edit"
        }
    
    def analyze_compliance(self, contract_id: int) -> Dict[str, Any]:
        """Analisa a conformidade do contrato atual"""
        contract = Contract.objects.get(id=contract_id)
        
        # Obtém o conteúdo atual do documento
        if contract.google_doc_id:
            contract_content = self.docs_service.get_document_content(contract.google_doc_id)
        else:
            # Caso ainda não tenha sido gerado o documento
            contract_content = self.ai_service.generate_contract(
                str(contract.template.id), 
                contract.template_data
            )
        
        # Analisa conformidade usando IA
        compliance_issues = self.ai_service.analyze_compliance(contract_content)
        
        return {
            'contract_id': contract.id,
            'issues': compliance_issues
        }
```

## APIs REST

```python
# contracts_app/api.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.conf import settings

from .models import Contract, ContractContext, ContractTemplate
from .serializers import (
    ContractSerializer, 
    ContractContextSerializer,
    ContractTemplateSerializer
)
from .use_cases import ContractCreationUseCase

from ai_integration_app.services import OpenAIService
from docs_integration_app.services import GoogleDocsService

class ContractViewSet(viewsets.ModelViewSet):
    queryset = Contract.objects.all()
    serializer_class = ContractSerializer
    
    def get_use_case(self):
        """Instancia e retorna o caso de uso com suas dependências"""
        ai_service = OpenAIService(
            api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL
        )
        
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
```

## Prompts Pré-configurados

```python
# ai_integration_app/prompts.py

# Análise de contexto
CONTEXT_ANALYSIS_PROMPT = """
Você é um especialista em contratos de Opção de Compra de Quotas. Analise a transcrição e as informações adicionais abaixo e extraia todos os dados relevantes para a criação de um contrato deste tipo.

TRANSCRIÇÃO:
{transcript}

INFORMAÇÕES ADICIONAIS:
{additional_info}

Retorne um JSON com todos os dados relevantes que você conseguir identificar, incluindo (se disponível):
- company_name: Nome da empresa
- company_address: Endereço da empresa
- company_cnpj: CNPJ da empresa
- representatives: Lista de representantes com nome e cargo
- quote_value: Valor das quotas
- total_quotes: Número total de quotas
- option_period: Período da opção em meses
- outros campos relevantes que você identificar

Formato da resposta:
```json
{
  "company_name": "...",
  "company_address": "...",
  ...
}
```
"""

# Geração de perguntas
QUESTION_GENERATION_PROMPT = """
Com base nas informações abaixo sobre um contrato de Opção de Compra de Quotas, gere perguntas para coletar dados essenciais que estão faltando ou precisam ser confirmados.

CONTEXTO ATUAL:
{context}

Gere uma lista de perguntas específicas e diretas para completar as informações necessárias para o contrato. Não faça perguntas sobre informações que já estão claramente fornecidas no contexto.

Retorne um array JSON de objetos com as chaves "question" (a pergunta) e "field" (o campo ao qual a resposta se refere).

Formato da resposta:
```json
[
  {
    "question": "Qual é o nome completo da empresa?",
    "field": "company_name"
  },
  ...
]
```
"""

# Geração de contrato
CONTRACT_GENERATION_PROMPT = """
Você é um advogado especializado na redação de contratos de Opção de Compra de Quotas. Usando o template abaixo e os dados fornecidos, crie um contrato completo e bem formatado.

TEMPLATE:
{template}

DADOS:
{data}

Substitua todos os placeholders entre colchetes (ex: [company_name]) pelos dados correspondentes fornecidos. Mantenha a formatação estruturada com títulos claros para as cláusulas. Use "CLÁUSULA PRIMEIRA", "CLÁUSULA SEGUNDA", etc.

Certifique-se de que o documento esteja profissionalmente formatado e pronto para ser assinado. Não inclua comentários, notas ou explicações no texto final - apenas o conteúdo do contrato.
"""

# Análise de conformidade
COMPLIANCE_ANALYSIS_PROMPT = """
Analise o contrato de Opção de Compra de Quotas abaixo e identifique possíveis problemas, ambiguidades, contradições, ou cláusulas faltantes. Verifique se o contrato está em conformidade com as melhores práticas jurídicas.

CONTRATO:
{contract}

Forneça uma análise detalhada em formato JSON listando todos os problemas encontrados, onde cada item deve conter:
- section: A seção ou cláusula do contrato onde o problema foi encontrado
- issue_type: O tipo de problema (missing, ambiguity, contradiction, risk)
- description: Descrição detalhada do problema
- suggestion: Sugestão concreta para resolver o problema

Formato da resposta:
```json
[
  {
    "section": "CLÁUSULA TERCEIRA - Prazo",
    "issue_type": "ambiguity",
    "description": "O prazo para exercício da opção não está claramente definido",
    "suggestion": "Especificar uma data exata ou um período preciso para o exercício da opção"
  },
  ...
]
```
"""
```

## Configuração

### settings.py (Principais Configurações)
```python
# advogado_ai/settings.py

# Configurações de IA
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
OPENAI_MODEL = os.environ.get('OPENAI_MODEL', 'gpt-4')
ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY')
ANTHROPIC_MODEL = os.environ.get('ANTHROPIC_MODEL', 'claude-3-opus-20240229')

# Configurações do Google Docs
GOOGLE_CREDENTIALS_PATH = os.environ.get('GOOGLE_CREDENTIALS_PATH', 'credentials.json')

# Configuração para upload de arquivos
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# Tamanho máximo de upload (100MB)
DATA_UPLOAD_MAX_MEMORY_SIZE = 104857600

# Configurações para PDF processing
ALLOWED_UPLOAD_EXTENSIONS = ['.pdf']
```

## Testes Unitários

### Exemplo de Teste para AI Service
```python
# tests/unit/ai_integration_app/test_openai_service.py
import json
import pytest
from unittest.mock import Mock, patch
from ai_integration_app.services import OpenAIService

class TestOpenAIService:
    
    @pytest.fixture
    def service(self):
        return OpenAIService(api_key="test_key", model="gpt-4")
    
    @patch('openai.ChatCompletion.create')
    def test_analyze_context(self, mock_openai_create, service):
        # Configurar mock
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = json.dumps({
            "company_name": "Empresa Teste LTDA",
            "company_address": "Rua Teste, 123",
            "company_cnpj": "12.345.678/0001-90",
            "representatives": [
                {"name": "João Silva", "role": "Diretor"}
            ],
            "quote_value": 1000.00,
            "total_quotes": 10000,
            "option_period": 24
        })
        mock_openai_create.return_value = mock_response
        
        # Executar
        result = service.analyze_context(
            "A empresa Empresa Teste LTDA deseja vender quotas.",
            "O valor da quota é R$ 1.000,00."
        )
        
        # Verificar
        assert mock_openai_create.called
        assert result["company_name"] == "Empresa Teste LTDA"
        assert result["quote_value"] == 1000.00
        assert result["option_period"] == 24
```

### Exemplo de Teste para Contract Creation Use Case
```python
# tests/unit/contracts_app/test_use_cases.py
import pytest
from unittest.mock import Mock
from contracts_app.use_cases import ContractCreationUseCase
from contracts_app.models import Contract, ContractContext, ContractTemplate
from django.contrib.auth import get_user_model

User = get_user_model()

@pytest.mark.django_db
class TestContractCreationUseCase:
    
    @pytest.fixture
    def mock_ai_service(self):
        service = Mock()
        service.analyze_context.return_value = {
            "company_name": "Empresa Teste LTDA",
            "quote_value": 1000.00
        }
        service.generate_questions.return_value = [
            {"question": "Qual o prazo da opção?", "field": "option_period"}
        ]
        service.generate_contract.return_value = "CONTRATO DE OPÇÃO DE COMPRA DE QUOTAS..."
        return service
    
    @pytest.fixture
    def mock_docs_service(self):
        service = Mock()
        service.create_document.return_value = "abc123"
        service.get_document_content.return_value = "CONTRATO DE OPÇÃO DE COMPRA DE QUOTAS..."
        return service
    
    @pytest.fixture
    def template(self):
        return ContractTemplate.objects.create(
            name="Opção de Compra de Quotas",
            description="Template para contratos de opção de compra de quotas",
            content="CONTRATO DE OPÇÃO DE COMPRA...[company_name]...[quote_value]..."
        )
    
    @pytest.fixture
    def user(self):
        return User.objects.create_user(username='testuser', password='password')
    
    @pytest.fixture
    def use_case(self, mock_ai_service, mock_docs_service):
        return ContractCreationUseCase(
            ai_service=mock_ai_service,
            docs_service=mock_docs_service
        )
    
    def test_create_contract(self, use_case, template, user):
        # Executar
        contract_id = use_case.create_contract(user.id, template.id, "Contrato de Opção - Empresa X")
        
        # Verificar
        contract = Contract.objects.get(id=contract_id)
        assert contract.title == "Contrato de Opção - Empresa X"
        assert contract.template_id == template.id
        assert contract.creator_id == user.id
        assert contract.status == 'draft'
        
        # Verificar que o contexto foi criado
        context = ContractContext.objects.get(contract_id=contract_id)
        assert context is not None
    
    def test_process_context(self, use_case, template, user, mock_ai_service):
        # Preparar
        contract = Contract.objects.create(
            title="Contrato Teste",
            template=template,
            creator=user,
            status='draft'
        )
        context = ContractContext.objects.create(contract=contract)
        
        # Executar
        result = use_case.process_context(
            contract.id, 
            "Transcrição de teste", 
            "Informação adicional"
        )
        
        # Verificar
        mock_ai_service.analyze_context.assert_called_once()
        updated_context = ContractContext.objects.get(id=context.id)
        assert updated_context.transcript == "Transcrição de teste"
        assert updated_context.additional_info == "Informação adicional"
        assert updated_context.company_name == "Empresa Teste LTDA"
        assert updated_context.quote_value == 1000.00
        
        # Verificar resultado
        assert result['contract_id'] == contract.id
        assert 'extracted_data' in result
```

## Integração com Frontend

A aplicação frontend em React será estruturada para consumir as APIs do backend Django. Abaixo estão os principais componentes e hooks necessários:

```javascript
// Hooks para integração com API
const useContract = (contractId) => {
  const [contract, setContract] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  useEffect(() => {
    const fetchContract = async () => {
      try {
        const response = await api.get(`/contracts/${contractId}/`);
        setContract(response.data);
      } catch (err) {
        setError(err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchContract();
  }, [contractId]);
  
  // Função para atualizar o contrato
  const updateContract = async (data) => {
    try {
      const response = await api.patch(`/contracts/${contractId}/`, data);
      setContract(response.data);
      return response.data;
    } catch (err) {
      setError(err);
      throw err;
    }
  };
  
  return { contract, loading, error, updateContract };
};

// Exemplo de componente para upload de transcrição
const TranscriptUpload = ({ contractId, onUploadComplete }) => {
  const [transcript, setTranscript] = useState("");
  const [additionalInfo, setAdditionalInfo] = useState("");
  const [uploading, setUploading] = useState(false);
  
  const handleSubmit = async (e) => {
    e.preventDefault();
    setUploading(true);
    
    try {
      const response = await api.post(`/contracts/${contractId}/process_context/`, {
        transcript,
        additional_info: additionalInfo
      });
      
      onUploadComplete(response.data);
    } catch (err) {
      console.error("Error processing context:", err);
    } finally {
      setUploading(false);
    }
  };
  
  return (
    <form onSubmit={handleSubmit}>
      <div className="mb-4">
        <label className="block text-gray-700 mb-2">Transcrição da Reunião</label>
        <textarea
          className="w-full px-3 py-2 border rounded-lg"
          rows={10}
          value={transcript}
          onChange={(e) => setTranscript(e.target.value)}
          placeholder="Cole aqui a transcrição da reunião com o cliente..."
        />
      </div>
      
      <div className="mb-4">
        <label className="block text-gray-700 mb-2">Informações Adicionais</label>
        <textarea
          className="w-full px-3 py-2 border rounded-lg"
          rows={5}
          value={additionalInfo}
          onChange={(e) => setAdditionalInfo(e.target.value)}
          placeholder="Adicione informações complementares que possam ser úteis..."
        />
      </div>
      
      <button
        type="submit"
        className="bg-blue-500 text-white px-4 py-2 rounded-lg"
        disabled={uploading}
      >
        {uploading ? "Processando..." : "Processar Informações"}
      </button>
    </form>
  );
};

// Exemplo de componente para exibir e responder questionário
const ContractQuestionnaire = ({ contractId, onComplete }) => {
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  
  useEffect(() => {
    const fetchQuestions = async () => {
      try {
        const response = await api.get(`/contracts/${contractId}/generate_questions/`);
        setQuestions(response.data.questions);
      } catch (err) {
        console.error("Error fetching questions:", err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchQuestions();
  }, [contractId]);
  
  const handleAnswerChange = (field, value) => {
    setAnswers(prev => ({
      ...prev,
      [field]: value
    }));
  };
  
  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    
    try {
      const response = await api.post(`/contracts/${contractId}/update_with_answers/`, {
        answers
      });
      
      onComplete(response.data);
    } catch (err) {
      console.error("Error submitting answers:", err);
    } finally {
      setSubmitting(false);
    }
  };
  
  if (loading) return <div>Carregando questionário...</div>;
  
  return (
    <form onSubmit={handleSubmit}>
      <h2 className="text-xl font-bold mb-4">Questionário</h2>
      
      {questions.map((q, index) => (
        <div key={index} className="mb-4">
          <label className="block text-gray-700 mb-2">{q.question}</label>
          <input
            type="text"
            className="w-full px-3 py-2 border rounded-lg"
            value={answers[q.field] || ""}
            onChange={(e) => handleAnswerChange(q.field, e.target.value)}
          />
        </div>
      ))}
      
      <button
        type="submit"
        className="bg-blue-500 text-white px-4 py-2 rounded-lg"
        disabled={submitting}
      >
        {submitting ? "Enviando..." : "Enviar Respostas"}
      </button>
    </form>
  );
};

// Exemplo de componente para visualizar contrato no Google Docs
const ContractViewer = ({ contractId }) => {
  const [documentUrl, setDocumentUrl] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [issues, setIssues] = useState([]);
  
  useEffect(() => {
    const fetchContract = async () => {
      try {
        const response = await api.get(`/contracts/${contractId}/`);
        if (response.data.google_doc_id) {
          setDocumentUrl(`https://docs.google.com/document/d/${response.data.google_doc_id}/edit`);
        }
      } catch (err) {
        console.error("Error fetching contract:", err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchContract();
  }, [contractId]);
  
  const handleGenerateDocument = async () => {
    setLoading(true);
    
    try {
      const response = await api.post(`/contracts/${contractId}/generate_document/`);
      setDocumentUrl(response.data.document_url);
    } catch (err) {
      console.error("Error generating document:", err);
    } finally {
      setLoading(false);
    }
  };
  
  const handleAnalyzeCompliance = async () => {
    setAnalyzing(true);
    
    try {
      const response = await api.get(`/contracts/${contractId}/analyze_compliance/`);
      setIssues(response.data.issues);
    } catch (err) {
      console.error("Error analyzing compliance:", err);
    } finally {
      setAnalyzing(false);
    }
  };
  
  if (loading) return <div>Carregando...</div>;
  
  return (
    <div>
      {!documentUrl ? (
        <button
          onClick={handleGenerateDocument}
          className="bg-green-500 text-white px-4 py-2 rounded-lg"
        >
          Gerar Documento
        </button>
      ) : (
        <>
          <div className="mb-4">
            <h2 className="text-xl font-bold mb-2">Documento Gerado</h2>
            <p>
              <a 
                href={documentUrl} 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-blue-500 underline"
              >
                Abrir no Google Docs
              </a>
            </p>
          </div>
          
          <div className="mb-4">
            <button
              onClick={handleAnalyzeCompliance}
              className="bg-blue-500 text-white px-4 py-2 rounded-lg"
              disabled={analyzing}
            >
              {analyzing ? "Analisando..." : "Analisar Conformidade"}
            </button>
          </div>
          
          {issues.length > 0 && (
            <div className="mt-4">
              <h3 className="text-lg font-bold mb-2">Problemas Identificados</h3>
              <ul className="list-disc pl-5">
                {issues.map((issue, index) => (
                  <li key={index} className="mb-2">
                    <strong>{issue.section}</strong>: {issue.description}
                    <p className="text-green-600 mt-1">Sugestão: {issue.suggestion}</p>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
};
```

## Requisitos Técnicos

### Sistema
- Python 3.8+
- Node.js 16+
- PostgreSQL 12+

### Dependências Backend
- Django 4.0+
- Django REST Framework 3.14+
- PyPDF2
- google-api-python-client
- google-auth
- openai
- anthropic
- psycopg2-binary
- python-dotenv
- pytest
- pytest-django

### Dependências Frontend
- React 18+
- Axios
- TailwindCSS
- React Router

## Próximos Passos Após MVP

Após o lançamento e validação do MVP, as próximas etapas incluem:

1. Expandir para outros tipos de contratos além de "Opção de Compra de Quotas"
2. Implementar fluxos de aprovação por líderes
3. Adicionar envio automático de e-mails
4. Desenvolver ferramentas de acompanhamento pós-assinatura
5. Integrar com plataformas de assinatura digital
6. Oferecer suporte a mais idiomas

## Considerações de Segurança

1. Todas as chaves de API devem ser armazenadas em variáveis de ambiente, nunca no código
2. Implementar autenticação JWT com refresh tokens
3. Utilizar HTTPS em todos os ambientes
4. Validar e sanitizar todas as entradas de usuário
5. Implementar rate limiting nas APIs
6. Garantir que os pdfs carregados sejam verificados quanto a malware
7. Configurar CORS adequadamente

## Implantação

### Ambientes
- Desenvolvimento: Servidor local ou AWS/GCP
- Homologação: AWS/GCP com domínio separado
- Produção: AWS/GCP com escalabilidade automática

### CI/CD
- GitHub Actions para automação de testes
- Docker para containers
- Kubernetes para orquestração em produção

## Conclusão

Este MVP do Advogado AI representa uma solução focada para simplificar a criação de contratos de Opção de Compra de Quotas, utilizando tecnologias de IA e integrações com Google Docs. A arquitetura modular permite fácil expansão para outros tipos de contratos e funcionalidades adicionais no futuro.

A aplicação segue princípios SOLID, com clara separação de responsabilidades e uso extensivo de interfaces para garantir testabilidade e manutenibilidade. A implementação de testes unitários garante a qualidade do código e facilita futuras extensões.