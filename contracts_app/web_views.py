from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.http import HttpResponseRedirect
from django.urls import reverse
import os
import logging
from django.utils.safestring import mark_safe

from .models import Contract, ContractTemplate, ContractContext, Document, ContractParties
from .forms import ContractForm, ContractContextForm, DocumentUploadForm, QuestionnaireForm, PartyInfoForm, RepresentativeForm, ContractPartiesForm
from .use_cases import ContractCreationUseCase

from ai_integration_app.services import OpenAIService, ClaudeService
from docs_integration_app.services import GoogleDocsService

def get_use_case():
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

def home(request):
    """Página inicial"""
    if request.user.is_authenticated:
        # Para usuários autenticados, mostrar seus contratos recentes
        recent_contracts = Contract.objects.filter(creator=request.user).order_by('-created_at')[:5]
        contract_count = Contract.objects.filter(creator=request.user).count()
        return render(request, 'contracts/home.html', {
            'recent_contracts': recent_contracts,
            'contract_count': contract_count,
        })
    else:
        # Para usuários não autenticados, mostrar página de apresentação
        return render(request, 'contracts/landing.html')

@login_required
def contract_list(request):
    """Lista de contratos do usuário"""
    contracts = Contract.objects.filter(creator=request.user).order_by('-created_at')
    return render(request, 'contracts/contract_list.html', {'contracts': contracts})

@login_required
def contract_create(request):
    """Criação de um novo contrato"""
    if request.method == 'POST':
        form = ContractForm(request.POST)
        if form.is_valid():
            # Inicializar o serviço de IA apenas quando for realmente necessário
            use_case = get_use_case()
            contract_id = use_case.create_contract(
                user_id=request.user.id,
                template_id=form.cleaned_data['template'].id,
                title=form.cleaned_data['title']
            )
            
            messages.success(request, 'Contrato criado com sucesso!')
            return redirect('contract_context', pk=contract_id)
    else:
        form = ContractForm()
    
    templates = ContractTemplate.objects.filter(active=True)
    return render(request, 'contracts/contract_create.html', {
        'form': form,
        'templates': templates,
    })

@login_required
def contract_detail(request, pk):
    """Detalhes do contrato"""
    contract = get_object_or_404(Contract, pk=pk, creator=request.user)
    documents = Document.objects.filter(contract=contract)
    
    # Determinar qual a próxima etapa no fluxo
    next_step = None
    current_step = None
    
    # Verificar se tem contexto
    has_context = hasattr(contract, 'context') and contract.context.transcript
    # Verificar se tem informações das partes
    has_parties = hasattr(contract, 'parties') and contract.parties.is_complete
    
    # Determinar a etapa atual com base no status e nas flags
    if not has_context:
        # Se não tem contexto, é a primeira etapa
        next_step = 'context'
    elif contract.status == 'draft':
        # Se tiver contexto mas ainda estiver em rascunho, está na etapa de contexto ou indo para o questionário
        current_step = 'context'
        next_step = 'questions'
    elif not has_parties:
        # Se tiver passado pelas perguntas mas ainda não tem partes, está indo para as partes
        current_step = 'questions'
        next_step = 'parties'
    elif contract.status == 'processing':
        # Se tiver partes e estiver em processamento, está indo para a geração
        current_step = 'parties'
        next_step = 'generate'
    elif contract.status == 'reviewing':
        # Se estiver em revisão, está na etapa de geração indo para análise
        current_step = 'generate'
        next_step = 'analyze'
    elif contract.status == 'analyzing':
        # Se estiver em análise, está na etapa de análise
        current_step = 'analyze'
    elif contract.status == 'completed':
        # Se estiver completo, passou por todas as etapas
        current_step = 'completed'
    
    # Criar URL do documento do Google Drive se existir
    document_url = None
    if contract.google_doc_id:
        document_url = f"https://drive.google.com/file/d/{contract.google_doc_id}/view"
    
    return render(request, 'contracts/contract_detail.html', {
        'contract': contract,
        'current_step': current_step,
        'next_step': next_step,
        'documents': documents,
        'document_url': document_url,
        'has_google_doc': contract.google_doc_id is not None,
    })

@login_required
def contract_context(request, pk):
    """Etapa 1: Adição do contexto da negociação"""
    contract = get_object_or_404(Contract, pk=pk, creator=request.user)
    
    # Verificar se já existe um contexto ou criar novo
    try:
        context = contract.context
    except ContractContext.DoesNotExist:
        context = ContractContext.objects.create(contract=contract)
    
    if request.method == 'POST':
        form = ContractContextForm(request.POST, instance=context)
        if form.is_valid():
            # Salvar context
            context_obj = form.save(commit=False)
            
            # Salvar os rótulos das partes no campo parties_labels
            parties_labels = {
                'part1': form.cleaned_data['party_a'],
                'part2': form.cleaned_data['party_b']
            }
            
            # Adicionar interveniente se preenchido
            if form.cleaned_data.get('intervenient_1'):
                parties_labels['interveniente1'] = form.cleaned_data['intervenient_1']
            
            context_obj.parties_labels = parties_labels
            context_obj.save()
            
            # Criar ou atualizar objeto ContractParties com os rótulos iniciais
            try:
                parties = contract.parties
            except ContractParties.DoesNotExist:
                parties = ContractParties.objects.create(contract=contract)
            
            # Inicializar o dicionário parties_data se estiver vazio
            if not parties.parties_data:
                parties.parties_data = {}
            
            # Adicionar as partes ao parties_data com nomes preenchidos e outros campos vazios
            for party_key, party_label in parties_labels.items():
                if party_key not in parties.parties_data:
                    parties.parties_data[party_key] = {
                        'name': party_label,
                        'representatives': []
                    }
            
            parties.save()
            
            # Processar o contexto com IA
            use_case = get_use_case()
            result = use_case.process_context(
                contract_id=contract.id,
                transcript=form.cleaned_data['transcript'],
                additional_info=form.cleaned_data['additional_info']
            )
            
            messages.success(request, 'Contexto processado com sucesso!')
            return redirect('contract_questions', pk=contract.id)
    else:
        form = ContractContextForm(instance=context)
    
    return render(request, 'contracts/contract_context.html', {
        'contract': contract,
        'form': form,
    })

@login_required
def contract_questions(request, pk):
    """Etapa 2: Responder questionário baseado no contexto"""
    contract = get_object_or_404(Contract, pk=pk, creator=request.user)
    
    # Variáveis iniciais para o template
    questions = []
    
    if request.method == 'POST':
        # Primeiro obter as perguntas para validar as respostas
        use_case = get_use_case()
        result = use_case.generate_questions(contract_id=contract.id)
        questions = result.get('questions', [])
        
        # Criar formulário dinâmico com as perguntas
        form = QuestionnaireForm(request.POST, questions=questions)
        if form.is_valid():
            # Processar respostas
            answers = {}
            for field_name, value in form.cleaned_data.items():
                answers[field_name] = value
            
            # Atualizar o contexto com as respostas
            use_case.update_context_with_answers(contract_id=contract.id, answers=answers)
            
            messages.success(request, 'Respostas processadas com sucesso!')
            return redirect('contract_parties', pk=contract.id)
    else:
        # Para GET, só buscar as perguntas se o formulário for exibido
        use_case = get_use_case()
        result = use_case.generate_questions(contract_id=contract.id)
        questions = result.get('questions', [])
        form = QuestionnaireForm(questions=questions)
    
    return render(request, 'contracts/contract_questions.html', {
        'contract': contract,
        'form': form,
        'questions': questions
    })

@login_required
def contract_generate(request, pk):
    """Etapa 3: Gerar documento de contrato"""
    logger = logging.getLogger(__name__)
    
    contract = get_object_or_404(Contract, pk=pk, creator=request.user)
    error_message = None
    
    # Verificar se o contrato já tem documento gerado
    if contract.google_doc_id:
        document_url = f"https://docs.google.com/document/d/{contract.google_doc_id}/edit"
        logger.info(f"Contrato já possui documento: {contract.google_doc_id}")
        return render(request, 'contracts/contract_generate.html', {
            'contract': contract,
            'already_generated': True,
            'document_url': document_url
        })
    
    if request.method == 'POST':
        try:
            # Gerar documento usando o caso de uso - inicialização da IA apenas quando necessário
            logger.info(f"Gerando documento para contrato ID: {pk}")
            use_case = get_use_case()
            result = use_case.generate_contract_document(contract_id=contract.id)
            
            error_message = result.get('error_message')
            document_url = result.get('document_url')
            google_doc_id = result.get('google_doc_id')
            
            if document_url and google_doc_id:
                success_message = f'Documento gerado com sucesso! <a href="{document_url}" target="_blank">Clique aqui para visualizar</a>'
                messages.success(request, mark_safe(success_message))
                
                # Redirecionar para a página de detalhes
                return redirect('contract_detail', contract.id)
            else:
                messages.error(request, f'Erro ao gerar documento: {error_message}')
            
        except Exception as e:
            logger.exception(f"Erro inesperado ao gerar documento: {str(e)}")
            messages.error(request, f"Ocorreu um erro inesperado: {str(e)}")
            error_message = str(e)
    
    return render(request, 'contracts/contract_generate.html', {
        'contract': contract,
        'error_message': error_message
    })

@login_required
def contract_analyze(request, pk):
    """Analisa a conformidade do contrato"""
    contract = get_object_or_404(Contract, pk=pk, creator=request.user)
    
    # Verificar se existe documento vinculado
    document_url = None
    if contract.google_doc_id:
        document_url = f"https://docs.google.com/document/d/{contract.google_doc_id}/edit"
    else:
        if contract.status == 'reviewing':
            messages.warning(
                request,
                'Não encontramos um documento associado a este contrato. Tente gerar o documento novamente.'
            )
    
    # Variáveis iniciais
    issues = []
    
    if request.method == 'POST' or request.GET.get('auto_analyze'):
        # Analisar conformidade do contrato apenas quando solicitado explicitamente
        try:
            use_case = get_use_case()
            result = use_case.analyze_compliance(contract_id=contract.id)
            issues = result.get('issues', [])
            logger.info(f"Análise de conformidade concluída para contrato ID {pk}: {len(issues)} problemas encontrados")
        except Exception as e:
            logger.error(f"Erro ao analisar conformidade do contrato ID {pk}: {str(e)}")
            issues = []
            messages.error(
                request,
                f"Não foi possível analisar o contrato completamente: {str(e)}"
            )
    
    if request.method == 'POST':
        # Processar ação sobre documento
        action = request.POST.get('action', '')
        
        if action == 'approve':
            contract.status = 'completed'
            contract.save()
            messages.success(request, 'Contrato aprovado e finalizado com sucesso!')
            return redirect('contract_detail', pk=contract.id)
        elif action == 'reject':
            # Voltar para edição
            contract.status = 'draft'
            contract.save()
            messages.info(request, 'Contrato devolvido para edição.')
            return redirect('contract_detail', pk=contract.id)
    
    return render(request, 'contracts/contract_analyze.html', {
        'contract': contract,
        'issues': issues,
        'document_url': document_url
    })

@login_required
def document_upload(request, pk):
    """Upload de documentos para o contrato"""
    contract = get_object_or_404(Contract, pk=pk, creator=request.user)
    
    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.contract = contract
            document.save()
            
            # Processar o PDF se for o caso
            if document.content_type == 'application/pdf':
                from pdf_processing_app.services import PDFService
                pdf_service = PDFService()
                document.extracted_text = pdf_service.extract_text(document.file.path)
                document.save()
            
            messages.success(request, 'Documento enviado com sucesso!')
            return redirect('contract_detail', pk=contract.id)
    else:
        form = DocumentUploadForm()
    
    documents = Document.objects.filter(contract=contract)
    return render(request, 'contracts/document_upload.html', {
        'contract': contract,
        'form': form,
        'documents': documents,
    })

@login_required
def document_detail(request, pk):
    """Detalhes do documento"""
    document = get_object_or_404(Document, pk=pk, contract__creator=request.user)
    return render(request, 'contracts/document_detail.html', {
        'document': document,
    })

@login_required
def contract_parties(request, pk):
    """Etapa: Coleta de informações detalhadas sobre partes e intervenientes"""
    logger = logging.getLogger(__name__)
    contract = get_object_or_404(Contract, pk=pk, creator=request.user)
    
    # Obtém ou cria o objeto ContractParties
    try:
        parties = contract.parties
    except ContractParties.DoesNotExist:
        parties = ContractParties.objects.create(contract=contract)
    
    # Informações sobre as partes com base no contexto
    party_names = {}
    party_descriptions = {}
    party_types = []
    context_info = {}
    
    try:
        # Usar os rótulos das partes definidos na etapa de contexto
        if hasattr(contract, 'context') and hasattr(contract.context, 'parties_labels'):
            parties_labels = contract.context.parties_labels
            for party_type, party_label in parties_labels.items():
                party_names[party_type] = party_label
                
                # Descrições personalizadas com base no tipo de parte
                if party_type == 'part1':
                    party_descriptions[party_type] = f"Parte A: {party_label}"
                elif party_type == 'part2':
                    party_descriptions[party_type] = f"Parte B: {party_label}"
                else:
                    party_descriptions[party_type] = f"Interveniente: {party_label}"
        
        # Manter o código existente para fallback e informações adicionais
        if hasattr(contract, 'context') and contract.context.extracted_data:
            # Obter dados do contexto para personalizar formulários
            context_data = contract.context.extracted_data
            
            # Extrair informações sobre o objeto do contrato
            objeto = context_data.get('objeto', '')
            context_info['objeto'] = objeto
            
            # Extrair informações detalhadas sobre as partes, apenas se não foram definidas nos rótulos
            if 'partes' in context_data and isinstance(context_data['partes'], list) and not party_names:
                partes = context_data['partes']
                
                # Mapeamento para as partes identificadas
                if len(partes) > 0:
                    # Primeira parte (geralmente contratante)
                    party_names['part1'] = partes[0]
                    party_descriptions['part1'] = f"Primeira parte identificada no contexto. Papel provável: contratante principal ou parte que está propondo o contrato."
                
                if len(partes) > 1:
                    # Segunda parte (geralmente contratada)
                    party_names['part2'] = partes[1]
                    party_descriptions['part2'] = f"Segunda parte identificada no contexto. Papel provável: contratada ou parte que fornecerá serviços/produtos."
                
                if len(partes) > 2:
                    # Intervenientes
                    party_names['interveniente1'] = partes[2]
                    party_descriptions['interveniente1'] = f"Terceira parte identificada no contexto. Papel provável: interveniente, fiador ou parte com interesse indireto."
                
                if len(partes) > 3:
                    party_names['interveniente2'] = partes[3]
                    party_descriptions['interveniente2'] = f"Quarta parte identificada no contexto. Papel provável: interveniente adicional ou testemunha."
                
                if len(partes) > 4:
                    party_names['interveniente3'] = partes[4]
                    party_descriptions['interveniente3'] = f"Quinta parte identificada no contexto. Papel provável: interveniente adicional ou observador."
    except Exception as e:
        logger.warning(f"Erro ao extrair informações do contexto: {str(e)}")
    
    # Criar Party Types personalizado com nomes e descrições das partes
    for party_type, party_label in ContractParties.PARTY_TYPES:
        party_name = party_names.get(party_type, '')
        if party_name:
            custom_label = f"{party_label} ({party_name})"
            party_types.append((party_type, custom_label))
        else:
            party_types.append((party_type, party_label))
    
    # Inicializa formulários
    party_form = PartyInfoForm()
    representative_form = RepresentativeForm()
    
    # Determinar qual aba está ativa ou qual parte está sendo editada
    active_party = request.GET.get('party', 'part1')
    
    # Pré-preencher o formulário com dados do contexto, se disponível
    if active_party in party_names and not parties.get_party_data(active_party):
        party_name = party_names.get(active_party)
        if party_name:
            party_form = PartyInfoForm(initial={'name': party_name})
    
    # Se for uma requisição POST, processar os dados do formulário
    if request.method == 'POST':
        # Identificar qual parte está sendo enviada
        submit_party = request.POST.get('party_type')
        
        if submit_party:
            # Criar formulário para os dados recebidos
            party_form = PartyInfoForm(request.POST)
            representative_form = RepresentativeForm(request.POST)
            
            # Verificar se ambos os formulários são válidos
            if party_form.is_valid() and representative_form.is_valid():
                # Combina os dados de ambos os formulários
                form_data = {**party_form.cleaned_data, **representative_form.cleaned_data}
                
                # Processa os dados no modelo
                parties_form = ContractPartiesForm(instance=parties)
                parties_form.process_party_data(submit_party, form_data)
                
                # Salva os dados
                parties.save()
                
                # Mensagem de sucesso
                party_name = dict(ContractParties.PARTY_TYPES).get(submit_party, submit_party)
                messages.success(request, f'Dados de {party_name} salvos com sucesso!')
                
                # Determinar próxima aba ou redirecionar
                if submit_party == 'part1':
                    return redirect(f'/contracts/{pk}/parties/?party=part2')
                elif submit_party == 'part2':
                    return redirect(f'/contracts/{pk}/parties/?party=interveniente1')
                else:
                    # Após salvar um interveniente, perguntar se deseja adicionar mais
                    pass
        
        # Verificar se o botão de conclusão foi pressionado
        if 'complete' in request.POST:
            parties.is_complete = True
            parties.save()
            
            # Atualizar status do contrato
            contract.status = 'processing'  # ou status adequado no fluxo
            contract.save()
            
            messages.success(request, 'Informações das partes concluídas. Você pode prosseguir!')
            return redirect('contract_generate', pk=contract.id)
    
    # Carregar dados existentes para a parte ativa
    party_data = parties.get_party_data(active_party)
    
    # Preencher formulários com dados existentes, se houver
    if party_data:
        # Extrair representante (se existir)
        representatives = party_data.get('representatives', [])
        rep_data = representatives[0] if representatives else {}
        
        # Prefixar campos do representante
        rep_form_data = {}
        for key, value in rep_data.items():
            rep_form_data[f'rep_{key}'] = value
        
        # Remover campos específicos
        party_form_data = {k: v for k, v in party_data.items() if k != 'representatives'}
        
        # Inicializar formulários com dados existentes
        party_form = PartyInfoForm(initial=party_form_data)
        representative_form = RepresentativeForm(initial=rep_form_data)
    
    # Verificar o progresso
    has_part1 = bool(parties.get_party_data('part1'))
    has_part2 = bool(parties.get_party_data('part2'))
    has_interveniente1 = bool(parties.get_party_data('interveniente1'))
    has_interveniente2 = bool(parties.get_party_data('interveniente2'))
    has_interveniente3 = bool(parties.get_party_data('interveniente3'))
    
    # Mínimo para prosseguir: ter pelo menos as duas partes principais
    can_complete = has_part1 and has_part2
    
    return render(request, 'contracts/contract_parties.html', {
        'contract': contract,
        'party_form': party_form,
        'representative_form': representative_form,
        'active_party': active_party,
        'party_types': party_types,
        'party_names': party_names,
        'party_descriptions': party_descriptions,
        'context_info': context_info,
        'has_part1': has_part1,
        'has_part2': has_part2,
        'has_interveniente1': has_interveniente1,
        'has_interveniente2': has_interveniente2,
        'has_interveniente3': has_interveniente3,
        'can_complete': can_complete,
        'is_complete': parties.is_complete,
    }) 