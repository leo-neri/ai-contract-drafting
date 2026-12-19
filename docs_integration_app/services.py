from typing import Dict, Any
import os
import logging
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from .interfaces import GoogleDocsServiceInterface
import re
import mimetypes
from googleapiclient.http import MediaFileUpload
import json

# Configuração de logging
logger = logging.getLogger(__name__)

class GoogleDocsService(GoogleDocsServiceInterface):
    def __init__(self, credentials_path: str):
        logger.info(f"Inicializando GoogleDocsService com credenciais em: {credentials_path}")
        
        # Verificar se o arquivo de credenciais existe
        if not os.path.exists(credentials_path):
            error_msg = f"Arquivo de credenciais não encontrado: {credentials_path}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)
            
        try:
            # Adicionar escopo para o Drive API para gerenciar permissões
            self.credentials = service_account.Credentials.from_service_account_file(
                credentials_path,
                scopes=[
                    'https://www.googleapis.com/auth/documents',
                    'https://www.googleapis.com/auth/drive'  # Necessário para gerenciar permissões
                ]
            )
            self.docs_service = build('docs', 'v1', credentials=self.credentials)
            self.drive_service = build('drive', 'v3', credentials=self.credentials)
            logger.info("Serviços Google Docs e Drive inicializados com sucesso")
        except Exception as e:
            error_msg = f"Erro ao inicializar os serviços Google: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg)
    
    def create_document(self, title: str, content: str, user_email: str = None, public_access: bool = False) -> str:
        """
        Cria documento no Google Docs e retorna o ID
        
        Args:
            title: Título do documento
            content: Conteúdo do documento
            user_email: Email do usuário para compartilhar o documento (opcional)
            public_access: Se True, torna o documento acessível publicamente (somente leitura)
            
        Returns:
            str: ID do documento criado ou None se ocorrer erro
        """
        logger.info(f"Tentando criar documento com título: {title}")
        
        try:
            # Pré-processar o conteúdo Markdown para substituir marcações de lista
            content = self._preprocess_markdown_content(content)
            
            # Criar documento vazio
            document = {
                'title': title
            }
            doc = self.docs_service.documents().create(body=document).execute()
            document_id = doc.get('documentId')
            logger.info(f"Documento criado com ID: {document_id}")
            
            # Inserir conteúdo com formatação
            requests = self._markdown_to_doc_requests(content)
            self.docs_service.documents().batchUpdate(
                documentId=document_id,
                body={'requests': requests}
            ).execute()
            logger.info(f"Conteúdo inserido no documento {document_id}")
            
            # Compartilhar documento se necessário
            if user_email:
                self.share_document(document_id, user_email)
                
            # Tornar documento público se solicitado
            if public_access:
                self._make_document_public(document_id)
                
            return document_id
            
        except HttpError as e:
            error_msg = f"Erro HTTP ao criar documento no Google Docs: {str(e)}"
            logger.error(error_msg)
            if hasattr(e, 'resp') and e.resp.status == 403:
                logger.error("Erro de permissão. Verifique se a conta de serviço tem permissão para criar documentos.")
            return None
        except Exception as e:
            error_msg = f"Erro inesperado ao criar documento no Google Docs: {str(e)}"
            logger.error(error_msg)
            return None
    
    def share_document(self, doc_id: str, user_email: str) -> bool:
        """
        Compartilha um documento com um usuário específico
        
        Args:
            doc_id: ID do documento
            user_email: Email do usuário para conceder acesso
            
        Returns:
            bool: True se o compartilhamento foi bem-sucedido, False caso contrário
        """
        logger.info(f"Compartilhando documento {doc_id} com o usuário {user_email}")
        
        try:
            # Criar permissão para o usuário (editor)
            permission = {
                'type': 'user',
                'role': 'writer',
                'emailAddress': user_email
            }
            
            # Adicionar permissão
            self.drive_service.permissions().create(
                fileId=doc_id,
                body=permission,
                sendNotificationEmail=False
            ).execute()
            
            logger.info(f"Documento {doc_id} compartilhado com sucesso com {user_email}")
            return True
            
        except HttpError as e:
            error_msg = f"Erro HTTP ao compartilhar documento: {str(e)}"
            logger.error(error_msg)
            if hasattr(e, 'resp') and e.resp.status == 404:
                logger.error(f"Documento {doc_id} não encontrado")
            return False
        except Exception as e:
            error_msg = f"Erro inesperado ao compartilhar documento: {str(e)}"
            logger.error(error_msg)
            return False
    
    def update_document(self, doc_id: str, content: str) -> bool:
        """Atualiza o conteúdo de um documento existente"""
        logger.info(f"Tentando atualizar documento com ID: {doc_id}")
        
        try:
            # Pré-processar o conteúdo Markdown para substituir marcações de lista
            content = self._preprocess_markdown_content(content)
            
            # Primeiro, limpar o documento existente
            document = self.docs_service.documents().get(documentId=doc_id).execute()
            
            # Se o documento já tem conteúdo, precisamos limpá-lo
            if 'body' in document and 'content' in document['body'] and len(document['body']['content']) > 1:
                # Obter o tamanho do conteúdo (excluindo o parágrafo final obrigatório)
                end_index = document['body']['content'][-1]['endIndex'] - 1
                
                # Criar requisição para deletar todo o conteúdo
                requests = [
                    {
                        'deleteContentRange': {
                            'range': {
                                'startIndex': 1,
                                'endIndex': end_index
                            }
                        }
                    }
                ]
                
                self.docs_service.documents().batchUpdate(
                    documentId=doc_id, 
                    body={'requests': requests}
                ).execute()
                
                logger.info(f"Conteúdo existente do documento {doc_id} foi limpo")
            
            # Agora, inserir o novo conteúdo com formatação markdown
            requests = self._markdown_to_doc_requests(content)
            
            self.docs_service.documents().batchUpdate(
                documentId=doc_id, 
                body={'requests': requests}
            ).execute()
            
            logger.info(f"Documento {doc_id} atualizado com sucesso")
            return True
            
        except Exception as e:
            error_msg = f"Erro ao atualizar documento {doc_id}: {str(e)}"
            logger.error(error_msg)
            return False
    
    def format_document(self, doc_id: str, formatting_instructions: Dict[str, Any]) -> bool:
        """Aplica formatação ao documento (headings, estilos)"""
        logger.info(f"Tentando formatar documento com ID: {doc_id}")
        
        try:
            # Obtém o documento para análise
            document = self.docs_service.documents().get(documentId=doc_id).execute()
            
            # Prepara requests de formatação com base na análise do documento
            requests = self._prepare_formatting_requests(document, formatting_instructions)
            
            # Executa as requisições de formatação
            if requests:
                self.docs_service.documents().batchUpdate(
                    documentId=doc_id, 
                    body={'requests': requests}
                ).execute()
            
            logger.info(f"Documento {doc_id} formatado com sucesso")
            return True
            
        except Exception as e:
            error_msg = f"Erro ao formatar documento {doc_id}: {str(e)}"
            logger.error(error_msg)
            return False
    
    def get_document_content(self, doc_id: str) -> str:
        """Obtém conteúdo do documento"""
        logger.info(f"Tentando obter conteúdo do documento com ID: {doc_id}")
        
        try:
            document = self.docs_service.documents().get(documentId=doc_id).execute()
            content = ""
            
            for element in document.get('body').get('content'):
                if 'paragraph' in element:
                    for paragraph_element in element.get('paragraph').get('elements'):
                        if 'textRun' in paragraph_element:
                            content += paragraph_element.get('textRun').get('content')
            
            logger.info(f"Conteúdo do documento {doc_id} obtido com sucesso")
            return content
            
        except Exception as e:
            error_msg = f"Erro ao obter conteúdo do documento {doc_id}: {str(e)}"
            logger.error(error_msg)
            return ""
    
    def _prepare_formatting_requests(self, document: Dict[str, Any], formatting_instructions: Dict[str, Any]) -> list:
        """Prepara requisições de formatação baseadas nas instruções"""
        requests = []
        
        # Implementação para identificar headings e aplicar estilos
        for instruction in formatting_instructions.get('heading_styles', []):
            heading_text = instruction.get('text')
            heading_style = instruction.get('style')
            
            # Procura por texto que corresponde ao padrão de heading
            for element in document.get('body').get('content'):
                if 'paragraph' in element:
                    paragraph = element.get('paragraph')
                    for text_element in paragraph.get('elements'):
                        if 'textRun' in text_element:
                            text = text_element.get('textRun').get('content')
                            if heading_text in text:
                                # Aplica estilo de heading
                                requests.append({
                                    'updateParagraphStyle': {
                                        'range': {
                                            'startIndex': element.get('startIndex'),
                                            'endIndex': element.get('endIndex')
                                        },
                                        'paragraphStyle': {
                                            'namedStyleType': heading_style
                                        },
                                        'fields': 'namedStyleType'
                                    }
                                })
        
        return requests 
    
    def _make_document_public(self, doc_id: str) -> bool:
        """
        Torna um documento acessível para qualquer pessoa com o link (somente leitura)
        
        Args:
            doc_id: ID do documento
            
        Returns:
            bool: True se a operação foi bem-sucedida, False caso contrário
        """
        try:
            # Criar permissão para acesso público (somente leitura)
            permission = {
                'type': 'anyone',
                'role': 'reader'
            }
            
            # Adicionar permissão
            self.drive_service.permissions().create(
                fileId=doc_id,
                body=permission,
                sendNotificationEmail=False
            ).execute()
            
            logger.info(f"Documento {doc_id} configurado para acesso público (somente leitura)")
            return True
        except Exception as e:
            logger.error(f"Erro ao tornar documento público: {str(e)}")
            return False
    
    def _preprocess_markdown_content(self, markdown_content: str) -> str:
        """
        Pré-processa conteúdo markdown, substituindo marcações de lista por caracteres Unicode
        e realizando outros ajustes para garantir compatibilidade com o Google Docs
        
        Args:
            markdown_content: Conteúdo em formato markdown
            
        Returns:
            str: Conteúdo pré-processado
        """
        # Processar listas não ordenadas (substitui "- Item" por "• Item")
        processed_content = re.sub(r'^(\s*)[-*]\s+(.+)$', r'\1• \2', markdown_content, flags=re.MULTILINE)
        
        # Processar listas ordenadas (mantém números como estão)
        # Não precisamos modificar aqui, pois "1. Item" já funciona bem no Google Docs
        
        # Garantir que cabeçalhos tenham espaço após #
        processed_content = re.sub(r'^(#+)([^ ])', r'\1 \2', processed_content, flags=re.MULTILINE)
        
        # Adicionar quebras de linha extras após cabeçalhos para melhor formatação
        processed_content = re.sub(r'^(#+.*)$', r'\1\n', processed_content, flags=re.MULTILINE)
        
        # Garantir que parágrafos tenham espaçamento adequado
        processed_content = re.sub(r'([^\n])\n([^\n#•\d])', r'\1\n\n\2', processed_content)
        
        return processed_content
    
    def _markdown_to_doc_requests(self, markdown_content: str) -> list:
        """
        Converte conteúdo markdown em requisições de formatação para o Google Docs
        
        Args:
            markdown_content: Conteúdo em formato markdown
            
        Returns:
            list: Lista de requisições para a API do Google Docs
        """
        logger.info("Convertendo markdown para requisições do Google Docs")
        
        # Pré-processar o markdown para identificar e marcar títulos antes de inseri-los
        # Usamos uma estrutura de metadados para rastrear títulos e sua formatação
        metadata = {
            'headings': []
        }
        
        # Identificar títulos (linhas que começam com #)
        heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
        for match in heading_pattern.finditer(markdown_content):
            level = len(match.group(1))
            title_text = match.group(2)
            
            metadata['headings'].append({
                'text': title_text,
                'level': level,
                'original': match.group(0),
                'start': match.start(),
                'end': match.end()
            })
        
        # Remover os marcadores # dos títulos no texto base
        processed_text = heading_pattern.sub(r'\2', markdown_content)
        
        # Primeiro, inserir o texto sem formatação
        requests = [
            {
                'insertText': {
                    'location': {
                        'index': 1
                    },
                    'text': processed_text
                }
            }
        ]
        
        # Mapeamento para rastrear posições no texto
        text_map = []
        current_index = 1  # Índice inicial no documento Google Docs
        
        # Processar o texto linha por linha para criar o mapeamento
        for line in processed_text.split('\n'):
            text_map.append({
                'text': line,
                'start_index': current_index,
                'end_index': current_index + len(line)
            })
            current_index += len(line) + 1  # +1 para o caractere de nova linha
        
        # Detectar linhas que são títulos (baseado no metadados coletado anteriormente)
        for line_info in text_map:
            line = line_info['text'].strip()
            
            # Verificar se esta linha é um dos títulos identificados anteriormente
            is_heading = False
            heading_level = 0
            
            for heading in metadata['headings']:
                if line == heading['text']:
                    is_heading = True
                    heading_level = heading['level']
                    break
            
            if is_heading and heading_level > 0:
                # Calcular tamanho da fonte com base no nível do cabeçalho
                font_size = 20 - ((heading_level - 1) * 2)
                
                # Aplicar estilo de cabeçalho
                requests.append({
                    'updateParagraphStyle': {
                        'range': {
                            'startIndex': line_info['start_index'],
                            'endIndex': line_info['end_index']
                        },
                        'paragraphStyle': {
                            'namedStyleType': f'HEADING_{heading_level}',
                            'spaceAbove': {'magnitude': 10, 'unit': 'PT'},
                            'spaceBelow': {'magnitude': 10, 'unit': 'PT'}
                        },
                        'fields': 'namedStyleType,spaceAbove,spaceBelow'
                    }
                })
                
                # Aplicar formatação de texto para o cabeçalho
                if line and line_info['end_index'] > line_info['start_index']:
                    requests.append({
                        'updateTextStyle': {
                            'range': {
                                'startIndex': line_info['start_index'],
                                'endIndex': line_info['end_index']
                            },
                            'textStyle': {
                                'bold': True,
                                'fontSize': {
                                    'magnitude': font_size,
                                    'unit': 'PT'
                                }
                            },
                            'fields': 'bold,fontSize'
                        }
                    })
        
        # Processar formatação em linha (negrito, itálico, etc.)
        for line_info in text_map:
            line = line_info['text']
            start_index = line_info['start_index']
            
            # Processar negrito (**texto** ou __texto__)
            for bold_match in re.finditer(r'(\*\*|__)(.*?)(\*\*|__)', line):
                bold_text = bold_match.group(2)
                bold_start = start_index + bold_match.start(2)
                bold_end = start_index + bold_match.end(2)
                
                # Verificar se o intervalo não está vazio
                if bold_end > bold_start and bold_text.strip():
                    requests.append({
                        'updateTextStyle': {
                            'range': {
                                'startIndex': bold_start,
                                'endIndex': bold_end
                            },
                            'textStyle': {
                                'bold': True
                            },
                            'fields': 'bold'
                        }
                    })
            
            # Processar itálico (*texto* ou _texto_)
            for italic_match in re.finditer(r'(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)|(?<!_)_(?!_)(.*?)(?<!_)_(?!_)', line):
                # Capturar o grupo que contém o texto (pode ser grupo 1 ou 2)
                italic_text = italic_match.group(1) if italic_match.group(1) else italic_match.group(2)
                
                # Se o texto está vazio, pular
                if not italic_text or not italic_text.strip():
                    continue
                    
                # Calcular a posição com base no grupo que foi capturado
                if italic_match.group(1):
                    italic_start = start_index + italic_match.start(1)
                    italic_end = start_index + italic_match.end(1)
                else:
                    italic_start = start_index + italic_match.start(2)
                    italic_end = start_index + italic_match.end(2)
                
                # Verificar se o intervalo não está vazio
                if italic_end > italic_start:
                    requests.append({
                        'updateTextStyle': {
                            'range': {
                                'startIndex': italic_start,
                                'endIndex': italic_end
                            },
                            'textStyle': {
                                'italic': True
                            },
                            'fields': 'italic'
                        }
                    })
            
            # Processar links [texto](url)
            for link_match in re.finditer(r'\[(.*?)\]\((.*?)\)', line):
                link_text = link_match.group(1)
                link_url = link_match.group(2)
                
                # Se o texto do link está vazio, pular
                if not link_text or not link_text.strip():
                    continue
                    
                link_start = start_index + link_match.start(1)
                link_end = start_index + link_match.end(1)
                
                # Verificar se o intervalo não está vazio
                if link_end > link_start:
                    requests.append({
                        'updateTextStyle': {
                            'range': {
                                'startIndex': link_start,
                                'endIndex': link_end
                            },
                            'textStyle': {
                                'link': {
                                    'url': link_url
                                }
                            },
                            'fields': 'link'
                        }
                    })
        
        logger.info(f"Geradas {len(requests)} requisições de formatação para o documento")
        return requests 

    def upload_pdf(self, pdf_path: str, title: str, user_email: str = None, public_access: bool = False) -> str:
        """
        Faz upload de um arquivo PDF para o Google Drive
        
        Args:
            pdf_path: Caminho local do arquivo PDF
            title: Título do arquivo no Google Drive
            user_email: Email do usuário para compartilhar o arquivo (opcional)
            public_access: Se True, torna o arquivo acessível publicamente
            
        Returns:
            str: ID do arquivo no Google Drive ou None em caso de erro
        """
        logger.info(f"Tentando fazer upload do PDF: {pdf_path} como '{title}'")
        
        try:
            # Verificar se o arquivo existe
            if not os.path.exists(pdf_path):
                logger.error(f"O arquivo {pdf_path} não existe")
                return None
                
            # Criar metadados do arquivo
            file_metadata = {
                'name': title,
                'mimeType': 'application/pdf'
            }
            
            # Criar objeto MediaFileUpload para upload
            media = MediaFileUpload(
                pdf_path,
                mimetype='application/pdf',
                resumable=True
            )
            
            # Fazer upload do arquivo
            file = self.drive_service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            file_id = file.get('id')
            logger.info(f"PDF enviado com sucesso. ID: {file_id}")
            
            # Compartilhar com usuário específico, se necessário
            if user_email:
                try:
                    permission = {
                        'type': 'user',
                        'role': 'writer',  # Permissão para editar
                        'emailAddress': user_email
                    }
                    
                    self.drive_service.permissions().create(
                        fileId=file_id,
                        body=permission,
                        sendNotificationEmail=True
                    ).execute()
                    
                    logger.info(f"PDF compartilhado com {user_email}")
                except Exception as e:
                    logger.error(f"Erro ao compartilhar PDF com {user_email}: {str(e)}")
            
            # Tornar o arquivo público, se necessário
            if public_access:
                try:
                    permission = {
                        'type': 'anyone',
                        'role': 'reader'  # Somente leitura
                    }
                    
                    self.drive_service.permissions().create(
                        fileId=file_id,
                        body=permission
                    ).execute()
                    
                    logger.info(f"PDF tornado público")
                except Exception as e:
                    logger.error(f"Erro ao tornar o PDF público: {str(e)}")
            
            return file_id
            
        except Exception as e:
            logger.exception(f"Erro ao fazer upload do PDF: {str(e)}")
            return None 