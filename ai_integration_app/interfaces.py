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