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
        
    @abstractmethod
    def markdown_to_pdf(self, markdown_content: str, output_path: str) -> str:
        """Converte conteúdo markdown para arquivo PDF
        
        Args:
            markdown_content: Conteúdo markdown
            output_path: Caminho onde o arquivo PDF será salvo
            
        Returns:
            str: Caminho do arquivo PDF gerado
        """
        pass 