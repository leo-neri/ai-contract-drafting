import openai
import anthropic
from typing import Dict, Any, List
from .interfaces import AIServiceInterface
from contracts_app.models import ContractTemplate
import json

# Função auxiliar global para processar templates de prompt
def _process_template(template, params):
    """
    Processa um template escapando todas as chaves e restaurando apenas os parâmetros especificados.
    
    Args:
        template (str): O template a ser processado
        params (list): Lista de nomes de parâmetros que devem ser restaurados
        
    Returns:
        str: Template processado pronto para formatação
    """
    # Primeiro escapa todas as chaves
    processed = template.replace("{", "{{").replace("}", "}}")
    
    # Depois restaura apenas os parâmetros válidos
    for param in params:
        processed = processed.replace("{{" + param + "}}", "{" + param + "}")
        
    return processed

class OpenAIService(AIServiceInterface):
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        openai.api_key = api_key
    
    def analyze_context(self, transcript: str, additional_info: str, template_id: str = None) -> Dict[str, Any]:
        # Obter o template específico se fornecido, ou usar um template padrão
        if template_id:
            template = ContractTemplate.objects.get(id=template_id)
            prompt_template = template.context_analysis_prompt
        else:
            # Fallback para o primeiro template ativo
            template = ContractTemplate.objects.filter(active=True).first()
            prompt_template = template.context_analysis_prompt if template else ""
        
        # Processa o template para garantir que apenas os parâmetros válidos sejam formatados
        prompt_template = _process_template(prompt_template, ["transcript", "additional_info"])
        
        prompt = prompt_template.format(
            transcript=transcript,
            additional_info=additional_info
        )
        
        try:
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
                print(f"Erro ao processar JSON da resposta: {str(e)}")
                print(f"Resposta original: {response.choices[0].message.content}")
                # Fallback para estrutura básica em caso de erro
                return {
                    "company_name": "",
                    "company_address": "",
                    "company_cnpj": "",
                    "representatives": [],
                    "quote_value": "",
                    "total_quotes": "",
                    "option_period": "",
                    "error": str(e)
                }
        except Exception as e:
            print(f"Erro ao chamar a API da OpenAI: {str(e)}")
            # Em caso de erro na chamada da API
            return {
                "company_name": "",
                "company_address": "",
                "company_cnpj": "",
                "representatives": [],
                "quote_value": "",
                "total_quotes": "",
                "option_period": "",
                "error": str(e)
            }
    
    def generate_questions(self, context: Dict[str, Any], template_id: str = None) -> List[Dict[str, str]]:
        # Obter o template específico se fornecido, ou usar um template padrão
        if template_id:
            template = ContractTemplate.objects.get(id=template_id)
            prompt_template = template.question_generation_prompt
        else:
            # Fallback para o primeiro template ativo
            template = ContractTemplate.objects.filter(active=True).first()
            prompt_template = template.question_generation_prompt if template else ""
        
        # Processa o template para garantir que apenas os parâmetros válidos sejam formatados
        prompt_template = _process_template(prompt_template, ["context"])
        
        prompt = prompt_template.format(
            context=json.dumps(context, ensure_ascii=False, indent=2)
        )
        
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
        """
        Gera o conteúdo de um contrato usando a IA com base no template e dados fornecidos.
        
        Args:
            template_id (str): ID do template de contrato
            data (Dict[str, Any]): Dados para preencher o template
            
        Returns:
            str: Conteúdo do contrato gerado em formato markdown
        """
        # Obter template do banco de dados
        template = ContractTemplate.objects.get(id=template_id)
        
        # Usar o prompt específico do template ou o padrão se não estiver definido
        prompt_template = template.contract_generation_prompt
        if not prompt_template.strip():
            # Importamos aqui para evitar importação circular
            from ai_integration_app.prompts import CONTRACT_PROMPTS
            # Usar prompt padrão para o tipo de contrato ou o genérico
            contract_type = getattr(template, 'contract_type', 'opcao_compra_quotas')
            if contract_type in CONTRACT_PROMPTS:
                prompt_template = CONTRACT_PROMPTS[contract_type]['contract_generation']
            else:
                prompt_template = CONTRACT_PROMPTS['opcao_compra_quotas']['contract_generation']
            
        # Processa o template para garantir que apenas os parâmetros válidos sejam formatados
        prompt_template = _process_template(prompt_template, ["template", "data"])
        
        # Conteúdo do template é o corpo do contrato com placeholders
        prompt = prompt_template.format(
            template=template.content,
            data=json.dumps(data, ensure_ascii=False, indent=2)
        )
        
        # Log detalhado (removendo conteúdo muito grande)
        log_prompt = prompt
        if len(log_prompt) > 500:
            log_prompt = log_prompt[:250] + "... [conteúdo truncado] ..." + log_prompt[-250:]
        print(f"Gerando contrato para template ID {template_id} com prompt: {log_prompt}")
        
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Você é um advogado especializado na redação de contratos jurídicos."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2
        )
        
        return response.choices[0].message.content
    
    def analyze_compliance(self, contract_text: str, template_id: str = None) -> List[Dict[str, Any]]:
        # Obter o template específico se fornecido, ou usar um template padrão
        if template_id:
            template = ContractTemplate.objects.get(id=template_id)
            prompt_template = template.compliance_analysis_prompt
        else:
            # Fallback para o primeiro template ativo
            template = ContractTemplate.objects.filter(active=True).first()
            prompt_template = template.compliance_analysis_prompt if template else ""
        
        # Processa o template para garantir que apenas os parâmetros válidos sejam formatados
        prompt_template = _process_template(prompt_template, ["contract"])
        
        prompt = prompt_template.format(
            contract=contract_text
        )
        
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
        
        # Imprimir a resposta completa para depuração
        print(f"Resposta recebida: {response_text[:500]}...")
        
        # Tenta encontrar JSON entre triplas crases
        json_match = re.search(r'```json\n([\s\S]*?)\n```', response_text)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError as e:
                print(f"Erro ao decodificar JSON de triplas crases: {str(e)}")
                print(f"Conteúdo extraído: {json_match.group(1)}")
        
        # Tenta encontrar JSON entre crases simples
        json_match = re.search(r'`([\s\S]*?)`', response_text)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError as e:
                print(f"Erro ao decodificar JSON de crases simples: {str(e)}")
                print(f"Conteúdo extraído: {json_match.group(1)}")
        
        # Tenta carregar a resposta completa como JSON
        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Erro ao decodificar resposta completa como JSON: {str(e)}")
            
            # Tenta encontrar qualquer estrutura JSON na resposta
            try:
                json_like = re.search(r'(\{.*\}|\[.*\])', response_text, re.DOTALL)
                if json_like:
                    try:
                        return json.loads(json_like.group(1))
                    except json.JSONDecodeError as e2:
                        print(f"Erro ao decodificar estrutura JSON encontrada: {str(e2)}")
                        print(f"Conteúdo extraído: {json_like.group(1)}")
            except Exception as e3:
                print(f"Erro ao buscar estrutura JSON: {str(e3)}")
            
        # Último recurso: extrair manualmente os campos
        try:
            result = {}
            # Procurar por possíveis campos no formato "campo": "valor"
            field_matches = re.finditer(r'"([^"]+)":\s*"([^"]*)"', response_text)
            for match in field_matches:
                field, value = match.groups()
                result[field] = value
                
            if result:
                print(f"Extraído manualmente: {result}")
                return result
        except Exception as e:
            print(f"Erro na extração manual: {str(e)}")
        
        print("Não foi possível extrair JSON da resposta, retornando objeto vazio")
        return {}

class ClaudeService(AIServiceInterface):
    def __init__(self, api_key: str, model: str = "claude-3-7-sonnet-20250219"):
        self.api_key = api_key
        self.model = model
        self.client = anthropic.Anthropic(api_key=api_key)
    
    def analyze_context(self, transcript: str, additional_info: str, template_id: str = None) -> Dict[str, Any]:
        # Obter o template específico se fornecido, ou usar um template padrão
        if template_id:
            template = ContractTemplate.objects.get(id=template_id)
            prompt_template = template.context_analysis_prompt
        else:
            # Fallback para o primeiro template ativo
            template = ContractTemplate.objects.filter(active=True).first()
            prompt_template = template.context_analysis_prompt if template else ""
        
        # Processa o template para garantir que apenas os parâmetros válidos sejam formatados
        prompt_template = _process_template(prompt_template, ["transcript", "additional_info"])
        
        prompt = prompt_template.format(
            transcript=transcript,
            additional_info=additional_info
        )
        
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                temperature=0.1,
                system="Você é um assistente jurídico especializado em contratos.",
                messages=[
                    {
                        "role": "user", 
                        "content": [
                            {
                                "type": "text", 
                                "text": prompt
                            }
                        ]
                    }
                ]
            )
            
            # Processar a resposta para extrair dados estruturados
            try:
                # Na API atualizada, content é uma lista de objetos de conteúdo
                content_text = ""
                for content_item in response.content:
                    if content_item.type == "text":
                        content_text += content_item.text
                
                return self._parse_json_response(content_text)
            except Exception as e:
                print(f"Erro ao processar JSON da resposta: {str(e)}")
                print(f"Resposta original: {response.content}")
                # Fallback para estrutura básica em caso de erro
                return {
                    "company_name": "",
                    "company_address": "",
                    "company_cnpj": "",
                    "representatives": [],
                    "quote_value": "",
                    "total_quotes": "",
                    "option_period": "",
                    "error": str(e)
                }
        except Exception as e:
            print(f"Erro ao chamar a API do Claude: {str(e)}")
            # Em caso de erro na chamada da API
            return {
                "company_name": "",
                "company_address": "",
                "company_cnpj": "",
                "representatives": [],
                "quote_value": "",
                "total_quotes": "",
                "option_period": "",
                "error": str(e)
            }
    
    def generate_questions(self, context: Dict[str, Any], template_id: str = None) -> List[Dict[str, str]]:
        # Obter o template específico se fornecido, ou usar um template padrão
        if template_id:
            template = ContractTemplate.objects.get(id=template_id)
            prompt_template = template.question_generation_prompt
        else:
            # Fallback para o primeiro template ativo
            template = ContractTemplate.objects.filter(active=True).first()
            prompt_template = template.question_generation_prompt if template else ""
        
        # Processa o template para garantir que apenas os parâmetros válidos sejam formatados
        prompt_template = _process_template(prompt_template, ["context"])
        
        prompt = prompt_template.format(
            context=json.dumps(context, ensure_ascii=False, indent=2)
        )
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            temperature=0.7,
            system="Você é um assistente jurídico especializado em contratos.",
            messages=[
                {
                    "role": "user", 
                    "content": [
                        {
                            "type": "text", 
                            "text": prompt
                        }
                    ]
                }
            ]
        )
        
        try:
            # Na API atualizada, content é uma lista de objetos de conteúdo
            content_text = ""
            for content_item in response.content:
                if content_item.type == "text":
                    content_text += content_item.text
            
            return self._parse_json_response(content_text)
        except Exception as e:
            return [{"question": "Ocorreu um erro ao gerar perguntas", "error": str(e)}]
    
    def generate_contract(self, template_id: str, data: Dict[str, Any]) -> str:
        """
        Gera o conteúdo de um contrato usando a IA Claude com base no template e dados fornecidos.
        
        Args:
            template_id (str): ID do template de contrato
            data (Dict[str, Any]): Dados para preencher o template
            
        Returns:
            str: Conteúdo do contrato gerado em formato markdown
        """
        # Obter template do banco de dados
        template = ContractTemplate.objects.get(id=template_id)
        
        # Usar o prompt específico do template ou o padrão se não estiver definido
        prompt_template = template.contract_generation_prompt
        if not prompt_template.strip():
            # Importamos aqui para evitar importação circular
            from ai_integration_app.prompts import CONTRACT_PROMPTS
            # Usar prompt padrão para o tipo de contrato ou o genérico
            contract_type = getattr(template, 'contract_type', 'opcao_compra_quotas')
            if contract_type in CONTRACT_PROMPTS:
                prompt_template = CONTRACT_PROMPTS[contract_type]['contract_generation']
            else:
                prompt_template = CONTRACT_PROMPTS['opcao_compra_quotas']['contract_generation']
        
        # Processa o template para garantir que apenas os parâmetros válidos sejam formatados
        prompt_template = _process_template(prompt_template, ["template", "data"])
        
        # Conteúdo do template é o corpo do contrato com placeholders
        prompt = prompt_template.format(
            template=template.content,
            data=json.dumps(data, ensure_ascii=False, indent=2)
        )
        
        # Log detalhado (removendo conteúdo muito grande)
        log_prompt = prompt
        if len(log_prompt) > 500:
            log_prompt = log_prompt[:250] + "... [conteúdo truncado] ..." + log_prompt[-250:]
        print(f"Gerando contrato via Claude para template ID {template_id} com prompt: {log_prompt}")
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            temperature=0.2,
            system="Você é um advogado especializado na redação de contratos jurídicos.",
            messages=[
                {
                    "role": "user", 
                    "content": [
                        {
                            "type": "text", 
                            "text": prompt
                        }
                    ]
                }
            ]
        )
        
        # Na API atualizada, content é uma lista de objetos de conteúdo
        content_text = ""
        for content_item in response.content:
            if content_item.type == "text":
                content_text += content_item.text
        
        return content_text
    
    def analyze_compliance(self, contract_text: str, template_id: str = None) -> List[Dict[str, Any]]:
        # Obter o template específico se fornecido, ou usar um template padrão
        if template_id:
            template = ContractTemplate.objects.get(id=template_id)
            prompt_template = template.compliance_analysis_prompt
        else:
            # Fallback para o primeiro template ativo
            template = ContractTemplate.objects.filter(active=True).first()
            prompt_template = template.compliance_analysis_prompt if template else ""
        
        # Processa o template para garantir que apenas os parâmetros válidos sejam formatados
        prompt_template = _process_template(prompt_template, ["contract"])
        
        prompt = prompt_template.format(
            contract=contract_text
        )
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=3000,
            temperature=0.2,
            system="Você é um assistente jurídico especializado em contratos.",
            messages=[
                {
                    "role": "user", 
                    "content": [
                        {
                            "type": "text", 
                            "text": prompt
                        }
                    ]
                }
            ]
        )
        
        try:
            # Na API atualizada, content é uma lista de objetos de conteúdo
            content_text = ""
            for content_item in response.content:
                if content_item.type == "text":
                    content_text += content_item.text
            
            return self._parse_json_response(content_text)
        except Exception as e:
            return [{"issue": "Ocorreu um erro na análise", "error": str(e)}]
    
    def _parse_json_response(self, response_text: str) -> Any:
        import json
        import re
        
        # Imprimir a resposta completa para depuração
        print(f"Resposta recebida: {response_text[:500]}...")
        
        # Tenta encontrar JSON entre triplas crases
        json_match = re.search(r'```json\n([\s\S]*?)\n```', response_text)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError as e:
                print(f"Erro ao decodificar JSON de triplas crases: {str(e)}")
                print(f"Conteúdo extraído: {json_match.group(1)}")
        
        # Tenta encontrar JSON entre crases simples
        json_match = re.search(r'`([\s\S]*?)`', response_text)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError as e:
                print(f"Erro ao decodificar JSON de crases simples: {str(e)}")
                print(f"Conteúdo extraído: {json_match.group(1)}")
        
        # Tenta carregar a resposta completa como JSON
        try:
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"Erro ao decodificar resposta completa como JSON: {str(e)}")
            
            # Tenta encontrar qualquer estrutura JSON na resposta
            try:
                json_like = re.search(r'(\{.*\}|\[.*\])', response_text, re.DOTALL)
                if json_like:
                    try:
                        return json.loads(json_like.group(1))
                    except json.JSONDecodeError as e2:
                        print(f"Erro ao decodificar estrutura JSON encontrada: {str(e2)}")
                        print(f"Conteúdo extraído: {json_like.group(1)}")
            except Exception as e3:
                print(f"Erro ao buscar estrutura JSON: {str(e3)}")
            
        # Último recurso: extrair manualmente os campos
        try:
            result = {}
            # Procurar por possíveis campos no formato "campo": "valor"
            field_matches = re.finditer(r'"([^"]+)":\s*"([^"]*)"', response_text)
            for match in field_matches:
                field, value = match.groups()
                result[field] = value
                
            if result:
                print(f"Extraído manualmente: {result}")
                return result
        except Exception as e:
            print(f"Erro na extração manual: {str(e)}")
        
        print("Não foi possível extrair JSON da resposta, retornando objeto vazio")
        return {} 