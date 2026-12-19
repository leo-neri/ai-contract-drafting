import json
import logging
import re
import os
import tempfile
from typing import Dict, Any, List, Optional, Tuple, Union
from .models import Contract, ContractContext, ContractTemplate
from ai_integration_app.interfaces import AIServiceInterface
from docs_integration_app.interfaces import GoogleDocsServiceInterface
from .services import MouProcessorService
from datetime import datetime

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
        
        # Se temos rótulos de partes definidos, incluí-los nos dados extraídos
        if hasattr(context, 'parties_labels') and context.parties_labels:
            # Mapeamento dos tipos de partes para o formato esperado pela IA
            parties_mapping = {
                'part1': 0,
                'part2': 1,
                'interveniente1': 2,
                'interveniente2': 3,
                'interveniente3': 4
            }
            
            # Se não existir lista de partes, criar uma
            if 'partes' not in extracted_data or not isinstance(extracted_data['partes'], list):
                extracted_data['partes'] = [''] * 5  # Inicializar com 5 posições vazias
            
            # Preencher a lista de partes com os rótulos definidos pelo usuário
            for party_type, party_label in context.parties_labels.items():
                if party_type in parties_mapping:
                    position = parties_mapping[party_type]
                    
                    # Garantir que a lista tenha tamanho suficiente
                    while len(extracted_data['partes']) <= position:
                        extracted_data['partes'].append('')
                    
                    # Definir o rótulo da parte na posição correta
                    extracted_data['partes'][position] = party_label
        
        context.extracted_data = extracted_data
        
        # Atualiza campos específicos com base nos dados extraídos
        if 'company_name' in extracted_data and extracted_data['company_name']:
            context.company_name = extracted_data['company_name']
        if 'company_address' in extracted_data and extracted_data['company_address']:
            context.company_address = extracted_data['company_address']
        if 'company_cnpj' in extracted_data and extracted_data['company_cnpj']:
            context.company_cnpj = extracted_data['company_cnpj']
        if 'representatives' in extracted_data and extracted_data['representatives']:
            context.representatives = extracted_data['representatives']
        
        # Tratamento especial para campos numéricos
        try:
            if 'quote_value' in extracted_data and extracted_data['quote_value']:
                # Tentar converter para número decimal
                value = extracted_data['quote_value']
                if isinstance(value, str):
                    # Remover caracteres não numéricos (exceto ponto e vírgula)
                    value = re.sub(r'[^\d.,]', '', value)
                    # Substituir vírgula por ponto
                    value = value.replace(',', '.')
                if value:  # Verificar se não está vazio após a limpeza
                    try:
                        from decimal import Decimal
                        context.quote_value = Decimal(value)
                    except:
                        print(f"Erro ao converter quote_value '{value}' para decimal")
        except Exception as e:
            print(f"Erro ao processar quote_value: {str(e)}")
        
        try:
            if 'total_quotes' in extracted_data and extracted_data['total_quotes']:
                # Tentar converter para número inteiro
                value = extracted_data['total_quotes']
                if isinstance(value, str):
                    # Remover caracteres não numéricos
                    value = re.sub(r'[^\d]', '', value)
                if value:  # Verificar se não está vazio após a limpeza
                    try:
                        context.total_quotes = int(value)
                    except:
                        print(f"Erro ao converter total_quotes '{value}' para inteiro")
        except Exception as e:
            print(f"Erro ao processar total_quotes: {str(e)}")
        
        try:
            if 'option_period' in extracted_data and extracted_data['option_period']:
                # Tentar converter para número inteiro
                value = extracted_data['option_period']
                if isinstance(value, str):
                    # Remover caracteres não numéricos
                    value = re.sub(r'[^\d]', '', value)
                if value:  # Verificar se não está vazio após a limpeza
                    try:
                        context.option_period = int(value)
                    except:
                        print(f"Erro ao converter option_period '{value}' para inteiro")
        except Exception as e:
            print(f"Erro ao processar option_period: {str(e)}")
        
        context.save()
        
        # Atualiza os dados do template no contrato
        contract.template_data.update(extracted_data)
        contract.save()
        
        return {
            'extracted_data': extracted_data,
            'id': context.id
        }
    
    def generate_questions(self, contract_id: int) -> Dict[str, Any]:
        """Gera perguntas baseadas no contexto atual do contrato"""
        contract = Contract.objects.get(id=contract_id)
        context = ContractContext.objects.get(contract=contract)
        
        # Verifica se o template tem perguntas pré-definidas
        if hasattr(contract.template, 'questions') and contract.template.questions:
            try:
                # Se o template tiver perguntas pré-definidas, usa-as diretamente
                questions = json.loads(contract.template.questions)
                return {
                    'contract_id': contract.id,
                    'questions': questions
                }
            except json.JSONDecodeError:
                pass  # Se houver erro no JSON, continua para o método padrão
        
        # Prepara o contexto para a IA
        ai_context = {
            'transcript': context.transcript,
            'additional_info': context.additional_info,
            'extracted_data': context.extracted_data,
            'contract_type': contract.template.name if contract.template else 'Contrato Genérico'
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
        updated_data = context.extracted_data.copy() if context.extracted_data else {}
        updated_data.update(answers)
        context.extracted_data = updated_data
        
        # Atualiza campos de texto se presentes nas respostas
        if 'company_name' in answers and answers['company_name']:
            context.company_name = answers['company_name']
        if 'company_address' in answers and answers['company_address']:
            context.company_address = answers['company_address']
        if 'company_cnpj' in answers and answers['company_cnpj']:
            context.company_cnpj = answers['company_cnpj']
        if 'representatives' in answers and answers['representatives']:
            context.representatives = answers['representatives']
            
        # Tratamento especial para campos numéricos
        try:
            if 'quote_value' in answers and answers['quote_value']:
                # Tentar converter para número decimal
                value = answers['quote_value']
                if isinstance(value, str):
                    # Remover caracteres não numéricos (exceto ponto e vírgula)
                    value = re.sub(r'[^\d.,]', '', value)
                    # Substituir vírgula por ponto
                    value = value.replace(',', '.')
                if value:  # Verificar se não está vazio após a limpeza
                    try:
                        from decimal import Decimal
                        context.quote_value = Decimal(value)
                    except:
                        print(f"Erro ao converter quote_value '{value}' para decimal")
        except Exception as e:
            print(f"Erro ao processar quote_value em answers: {str(e)}")
        
        try:
            if 'total_quotes' in answers and answers['total_quotes']:
                # Tentar converter para número inteiro
                value = answers['total_quotes']
                if isinstance(value, str):
                    # Remover caracteres não numéricos
                    value = re.sub(r'[^\d]', '', value)
                if value:  # Verificar se não está vazio após a limpeza
                    try:
                        context.total_quotes = int(value)
                    except:
                        print(f"Erro ao converter total_quotes '{value}' para inteiro")
        except Exception as e:
            print(f"Erro ao processar total_quotes em answers: {str(e)}")
        
        try:
            if 'option_period' in answers and answers['option_period']:
                # Tentar converter para número inteiro
                value = answers['option_period']
                if isinstance(value, str):
                    # Remover caracteres não numéricos
                    value = re.sub(r'[^\d]', '', value)
                if value:  # Verificar se não está vazio após a limpeza
                    try:
                        context.option_period = int(value)
                    except:
                        print(f"Erro ao converter option_period '{value}' para inteiro")
        except Exception as e:
            print(f"Erro ao processar option_period em answers: {str(e)}")
        
        context.save()
        
        # Atualiza os dados do template no contrato
        contract.template_data.update(answers)
        contract.save()
        
        return {
            'contract_id': contract.id,
            'updated_data': updated_data
        }
    
    def generate_contract_document(self, contract_id: int) -> Dict[str, Any]:
        """Gera o documento do contrato"""
        logger = logging.getLogger(__name__)
        try:
            # Verificar se o contrato existe
            contract = Contract.objects.get(id=contract_id)
            logger.info(f"Gerando documento para contrato ID: {contract_id}, título: {contract.title}")
            logger.info(f"Dados do template: {contract.template_data}")
            
            # Verificar se já existe documento gerado
            if contract.google_doc_id:
                logger.info(f"Documento já existe para contrato ID: {contract_id}, Google Doc ID: {contract.google_doc_id}")
                document_url = f"https://drive.google.com/file/d/{contract.google_doc_id}/view"
                return {
                    'contract_id': contract.id,
                    'google_doc_id': contract.google_doc_id,
                    'document_url': document_url,
                    'error': False
                }
            
            # Incorporar os dados das partes ao template_data do contrato
            if hasattr(contract, 'parties') and contract.parties:
                parties_data = contract.parties.parties_data
                
                # Mapear os dados das partes para o formato esperado pelo processador de template
                if parties_data:
                    # Parte 1
                    if 'part1' in parties_data:
                        part1 = parties_data['part1']
                        contract.template_data.update({
                            'parte1_nome': part1.get('name', ''),
                            'parte1_cpf': part1.get('cpf', ''),
                            'parte1_endereco': part1.get('address', ''),
                            'parte1_cidade': part1.get('city', ''),
                            'parte1_estado': part1.get('state', ''),
                            'parte1_cep': part1.get('zip_code', ''),
                            'parte1_email': part1.get('email', ''),
                        })
                        
                        # Representante da Parte 1
                        if 'representatives' in part1 and part1['representatives']:
                            rep = part1['representatives'][0]
                            contract.template_data.update({
                                'parte1_rep_nome': rep.get('name', ''),
                                'parte1_rep_cargo': rep.get('role', ''),
                                'parte1_rep_cpf': rep.get('cpf', ''),
                                'parte1_rep_email': rep.get('email', ''),
                                'parte1_rep_nacionalidade': rep.get('nationality', ''),
                                'parte1_rep_estado_civil': rep.get('marital_status', ''),
                                'parte1_rep_profissao': rep.get('profession', '')
                            })
                    
                    # Parte 2
                    if 'part2' in parties_data:
                        part2 = parties_data['part2']
                        contract.template_data.update({
                            'parte2_nome': part2.get('name', ''),
                            'parte2_cnpj': part2.get('cnpj', ''),
                            'parte2_cpf': part2.get('cpf', ''),
                            'parte2_endereco': part2.get('address', ''),
                            'parte2_cidade': part2.get('city', ''),
                            'parte2_estado': part2.get('state', ''),
                            'parte2_cep': part2.get('zip_code', ''),
                            'parte2_email': part2.get('email', '')
                        })
                        
                        # Representante da Parte 2
                        if 'representatives' in part2 and part2['representatives']:
                            rep = part2['representatives'][0]
                            contract.template_data.update({
                                'parte2_rep_nome': rep.get('name', ''),
                                'parte2_rep_cargo': rep.get('role', ''),
                                'parte2_rep_cpf': rep.get('cpf', ''),
                                'parte2_rep_email': rep.get('email', ''),
                                'parte2_rep_nacionalidade': rep.get('nationality', ''),
                                'parte2_rep_estado_civil': rep.get('marital_status', ''),
                                'parte2_rep_profissao': rep.get('profession', '')
                            })
                    
                    # Interveniente 1
                    if 'interveniente1' in parties_data:
                        int1 = parties_data['interveniente1']
                        contract.template_data.update({
                            'interveniente1_nome': int1.get('name', ''),
                            'interveniente1_cnpj': int1.get('cnpj', ''),
                            'interveniente1_cpf': int1.get('cpf', ''),
                            'interveniente1_endereco': int1.get('address', ''),
                            'interveniente1_cidade': int1.get('city', ''),
                            'interveniente1_estado': int1.get('state', ''),
                            'interveniente1_cep': int1.get('zip_code', ''),
                            'interveniente1_email': int1.get('email', '')
                        })
                        
                        # Representante do Interveniente 1
                        if 'representatives' in int1 and int1['representatives']:
                            rep = int1['representatives'][0]
                            contract.template_data.update({
                                'interveniente1_rep_nome': rep.get('name', ''),
                                'interveniente1_rep_cargo': rep.get('role', ''),
                                'interveniente1_rep_cpf': rep.get('cpf', ''),
                                'interveniente1_rep_email': rep.get('email', ''),
                                'interveniente1_rep_nacionalidade': rep.get('nationality', ''),
                                'interveniente1_rep_estado_civil': rep.get('marital_status', ''),
                                'interveniente1_rep_profissao': rep.get('profession', '')
                            })
                
                # Salvar as atualizações no contrato
                contract.save()
                logger.info(f"Dados das partes incorporados ao template_data do contrato {contract_id}")
            
            # Gerar o conteúdo do contrato usando IA para todos os templates
            logger.info(f"Gerando conteúdo via IA para contrato ID: {contract_id}")
            logger.info(f"Template usado: {contract.template.name} (ID: {contract.template.id})")
            logger.info(f"Modelo de IA: {self.ai_service.model}")
            
            # Verificar e incorporar dados do contexto se estiverem faltando
            if hasattr(contract, 'context') and contract.context:
                for field in ['company_name', 'company_address', 'company_cnpj', 'quote_value', 'total_quotes', 'option_period']:
                    if hasattr(contract.context, field) and getattr(contract.context, field) and field not in contract.template_data:
                        contract.template_data[field] = getattr(contract.context, field)
                        logger.info(f"Adicionado dado do contexto: {field}={getattr(contract.context, field)}")
                
                # Adicionar dados extraídos se disponíveis
                if hasattr(contract.context, 'extracted_data') and contract.context.extracted_data:
                    for key, value in contract.context.extracted_data.items():
                        if key not in contract.template_data:
                            contract.template_data[key] = value
                            logger.info(f"Adicionado dado extraído: {key}={value}")
                            
                contract.save()
            
            # Gerar o contrato
            contract_content = self.ai_service.generate_contract(
                str(contract.template.id), 
                contract.template_data
            )
            
            # Armazenar informações sobre o método de geração
            contract.template_data['_metodo_geracao'] = {
                'tipo': 'ia',
                'modelo': self.ai_service.model,
                'timestamp': datetime.now().isoformat()
            }
            contract.save()
            
            logger.info(f"Conteúdo gerado com sucesso: {len(contract_content)} caracteres")
            
            # Obter serviço de PDF
            from django.apps import apps
            pdf_service = apps.get_app_config('pdf_processing_app').get_pdf_service()
            
            # Converter markdown para PDF
            temp_dir = tempfile.gettempdir()
            pdf_path = os.path.join(temp_dir, f"contract_{contract.id}.pdf")
            
            pdf_file_path = pdf_service.markdown_to_pdf(
                markdown_content=contract_content,
                output_path=pdf_path
            )
            
            if not pdf_file_path:
                logger.error("Falha ao gerar PDF a partir do markdown")
                return {
                    'contract_id': contract.id,
                    'error': True,
                    'error_message': 'Não foi possível gerar o PDF do contrato. Verifique os logs do sistema.'
                }
                
            logger.info(f"PDF gerado com sucesso: {pdf_file_path}")
            
            # Obter email do usuário para compartilhar o documento
            user_email = contract.creator.email if contract.creator and hasattr(contract.creator, 'email') else None
            if user_email:
                logger.info(f"Documento será compartilhado com o usuário: {user_email}")
            else:
                logger.warning(f"Usuário do contrato {contract_id} não possui email. O documento não será compartilhado.")
            
            # Fazer upload do PDF para o Google Drive
            document_id = self.docs_service.upload_pdf(
                pdf_path=pdf_file_path,
                title=contract.title,
                user_email=user_email,
                public_access=True  # Habilitar acesso público como fallback
            )
            
            if not document_id:
                logger.error("Falha ao fazer upload do PDF para o Google Drive")
                return {
                    'contract_id': contract.id,
                    'error': True,
                    'error_message': 'Não foi possível fazer upload do PDF para o Google Drive. Verifique os logs do sistema.'
                }
            
            logger.info(f"PDF enviado para o Google Drive com ID: {document_id}")
            
            # Atualiza o contrato com o ID do documento
            contract.google_doc_id = document_id
            contract.status = 'reviewing'
            contract.save()
            logger.info(f"Contrato atualizado com Google Doc ID: {document_id}")
            
            # Limpar arquivo temporário
            try:
                os.remove(pdf_file_path)
                logger.info(f"Arquivo temporário removido: {pdf_file_path}")
            except Exception as e:
                logger.warning(f"Não foi possível remover o arquivo temporário {pdf_file_path}: {str(e)}")
            
            # Gerar URL do documento para retornar
            document_url = f"https://drive.google.com/file/d/{document_id}/view"
            
            return {
                'contract_id': contract.id,
                'google_doc_id': document_id,
                'document_url': document_url,
                'error': False
            }
            
        except Exception as e:
            logger.exception(f"Erro ao gerar documento para contrato ID {contract_id}: {str(e)}")
            return {
                'contract_id': contract_id,
                'error': True,
                'error_message': f"Erro ao gerar documento: {str(e)}"
            }
    
    def analyze_compliance(self, contract_id: int) -> Dict[str, Any]:
        """Analisa a conformidade do contrato atual"""
        contract = Contract.objects.get(id=contract_id)
        
        # Obtém o conteúdo atual do documento
        if contract.google_doc_id:
            contract_content = self.docs_service.get_document_content(contract.google_doc_id)
        else:
            # Verifica se é um template de MOU
            if contract.template and contract.template.name == 'Memorando de Entendimento (MOU)':
                # Processa o template de MOU usando o serviço específico
                contract_content = MouProcessorService.process_mou_template(
                    template_content=contract.template.content,
                    answers=contract.template_data
                )
            else:
                # Caso ainda não tenha sido gerado o documento para outros templates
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