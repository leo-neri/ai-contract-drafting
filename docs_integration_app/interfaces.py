from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List

class GoogleDocsServiceInterface(ABC):
    @abstractmethod
    def create_document(self, title: str, content: str, user_email: str = None, public_access: bool = False) -> str:
        """Cria um documento no Google Docs e retorna o ID"""
        pass
    
    @abstractmethod
    def update_document(self, doc_id: str, content: str) -> bool:
        """Atualiza o conteúdo de um documento existente"""
        pass
    
    @abstractmethod
    def share_document(self, doc_id: str, user_email: str) -> bool:
        """Compartilha um documento com um usuário específico"""
        pass
    
    @abstractmethod
    def get_document_content(self, doc_id: str) -> str:
        """Obtém o conteúdo de um documento"""
        pass
    
    @abstractmethod
    def format_document(self, doc_id: str, formatting_instructions: Dict) -> bool:
        """Aplica formatação ao documento"""
        pass
        
    @abstractmethod
    def upload_pdf(self, pdf_path: str, title: str, user_email: str = None, public_access: bool = False) -> str:
        """Faz upload de um arquivo PDF para o Google Drive e retorna o ID do arquivo
        
        Args:
            pdf_path: Caminho local do arquivo PDF
            title: Título do arquivo no Google Drive
            user_email: Email do usuário para compartilhar o arquivo (opcional)
            public_access: Se True, torna o arquivo acessível publicamente
            
        Returns:
            str: ID do arquivo no Google Drive ou None em caso de erro
        """
        pass 