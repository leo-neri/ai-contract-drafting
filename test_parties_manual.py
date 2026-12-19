#!/usr/bin/env python
import os
import sys
import django

# Configurar o ambiente Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'django_project.settings')
django.setup()

# Importar os modelos e serviços necessários
from django.contrib.auth import get_user_model
from contracts_app.models import Contract, ContractTemplate, ContractContext, ContractParties
from contracts_app.web_views import contract_parties
from django.test.client import RequestFactory
from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.middleware import SessionMiddleware

User = get_user_model()

# Configuração do teste
USERNAME = 'admin'  # Substituir pelo nome de usuário existente
CONTRACT_ID = None  # Substituir pelo ID do contrato a ser testado

def add_middleware_to_request(request):
    """Adiciona middleware necessários ao objeto request para teste"""
    middleware = SessionMiddleware(lambda x: None)
    middleware.process_request(request)
    request.session.save()
    
    # Adiciona suporte para messages
    messages = FallbackStorage(request)
    setattr(request, '_messages', messages)
    
    return request

def test_parties_identification(contract_id=None):
    """Testa a identificação das partes no contrato"""
    print("Teste de identificação das partes no contrato")
    
    # Obter usuário para o teste
    try:
        user = User.objects.get(username=USERNAME)
        print(f"Usuário para teste: {user.username}")
    except User.DoesNotExist:
        print(f"Usuário {USERNAME} não encontrado. Por favor, crie um usuário.")
        return
    
    # Se não for fornecido ID do contrato, cria um novo contrato de teste
    if contract_id is None:
        # Obter template de MOU
        try:
            template = ContractTemplate.objects.get(name__icontains='Memorando')
            print(f"Template: {template.name}")
        except ContractTemplate.DoesNotExist:
            print("Template de MOU não encontrado.")
            return
            
        # Criar contrato
        contract = Contract.objects.create(
            title="Teste de Identificação de Partes",
            creator=user,
            template=template,
            status='draft'
        )
        contract_id = contract.id
        print(f"Contrato de teste criado com ID: {contract_id}")
        
        # Adicionar contexto com dados ficticios que simulam a extração da IA
        context_transcript = """
        Memorando de Entendimento (MOU) entre Empresa ABC Tecnologia e XYZ Investimentos
        para desenvolvimento de software financeiro.
        
        A Empresa ABC Tecnologia, líder em soluções de software, e a XYZ Investimentos, 
        especializada em serviços financeiros, desejam colaborar no desenvolvimento de
        um sistema de gestão de investimentos.
        
        O acordo terá duração de 12 meses e será supervisionado por um comitê gestor
        com representantes de ambas as empresas. A Consultoria Financeira JKL atuará
        como consultora independente no projeto.
        """
        
        extracted_data = {
            "partes": [
                "Empresa ABC Tecnologia", 
                "XYZ Investimentos", 
                "Consultoria Financeira JKL",
                "Comitê Gestor do Projeto"
            ],
            "objeto": "Desenvolvimento de sistema de gestão de investimentos",
            "datas": ["12 meses"],
            "obrigacoes": ["Formar comitê gestor", "Desenvolver sistema"]
        }
        
        ContractContext.objects.create(
            contract=contract,
            transcript=context_transcript,
            extracted_data=extracted_data
        )
        print("Contexto adicionado ao contrato")
    else:
        # Se for fornecido ID, obter o contrato existente
        try:
            contract = Contract.objects.get(id=contract_id)
            print(f"Usando contrato existente com ID: {contract_id}")
        except Contract.DoesNotExist:
            print(f"Contrato com ID {contract_id} não encontrado")
            return
    
    # Simular uma requisição para a view contract_parties
    factory = RequestFactory()
    request = factory.get(f'/contracts/{contract_id}/parties/')
    request.user = user
    request = add_middleware_to_request(request)
    
    # Chamar a view diretamente para inspecionar o contexto
    response = contract_parties(request, pk=contract_id)
    
    # Imprimir informações do contexto
    if hasattr(response, 'context_data'):
        context = response.context_data
    else:
        # Para SimpleTemplateResponse
        context = response.context
    
    if context:
        print("\n=== TESTE DA IDENTIFICAÇÃO DAS PARTES ===")
        
        if 'party_names' in context:
            print("\nNomes das partes identificadas:")
            for party_type, name in context['party_names'].items():
                print(f"  {party_type}: {name}")
        
        if 'party_descriptions' in context:
            print("\nDescrições das partes:")
            for party_type, desc in context['party_descriptions'].items():
                print(f"  {party_type}: {desc}")
        
        if 'party_types' in context:
            print("\nTipos de partes (rótulos para os formulários):")
            for party_type in context['party_types']:
                print(f"  {party_type}")
        
        if 'context_info' in context:
            print("\nInformações de contexto:")
            for key, value in context['context_info'].items():
                print(f"  {key}: {value}")
    else:
        print("Não foi possível obter o contexto da resposta")
    
    print(f"\nPara testar no navegador acesse: http://localhost:8000/contracts/{contract_id}/parties/")
    
    return contract_id

if __name__ == "__main__":
    # Se for fornecido um ID como argumento da linha de comando, usa-o
    if len(sys.argv) > 1:
        try:
            contract_id = int(sys.argv[1])
        except ValueError:
            print("ID de contrato inválido. Deve ser um número inteiro.")
            sys.exit(1)
    else:
        contract_id = CONTRACT_ID  # Usa o ID configurado no início do script
    
    test_parties_identification(contract_id) 