from django.conf import settings
import os
import json
import re
import openai
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import io
import logging

# Se já existir código, mantenha-o e adicione a nova classe abaixo
# ... existing code ...

class MouProcessorService:
    """
    Serviço para processar templates de MOU e substituir as variáveis pelos valores fornecidos
    """
    
    @staticmethod
    def process_mou_template(template_content, answers):
        """
        Processa o conteúdo do template de MOU, substituindo as variáveis pelos valores fornecidos
        
        Args:
            template_content (str): Conteúdo do template de MOU
            answers (dict): Dicionário com as respostas para as perguntas do template
            
        Returns:
            tuple: (str, dict) Conteúdo do MOU com as variáveis substituídas e dicionário de substituições
        """
        logger = logging.getLogger(__name__)
        
        logger.info(f"Processando template de MOU com {len(answers)} respostas")
        logger.info(f"Respostas disponíveis: {list(answers.keys())}")
        
        # Variável para rastrear todas as substituições
        substitutions = {}
        
        # Verificar se o template contém variáveis no formato [VARIÁVEL]
        template_variables = re.findall(r'\[([A-Z_]+)\]', template_content)
        if template_variables:
            print(f"Variáveis encontradas no template: {template_variables}")
            # Inicializar dicionário de substituições
            for var in template_variables:
                substitutions[f"[{var}]"] = {"valor_original": f"[{var}]", "valor_substituido": None, "fonte": None}
        else:
            print("AVISO: Nenhuma variável no formato [VARIÁVEL] encontrada no template!")
            
        processed_content = template_content
        
        # Mapeamento de IDs de perguntas para variáveis no template
        mapping = {
            # PARTE 1
            "parte1_nome": "[NOME_COMPLETO_PARTE_1]",
            "parte1_nacionalidade": "[nacionalidade]",
            "parte1_estado_civil": "[estado civil]",
            "parte1_profissao": "[profissão]",
            "parte1_rg": "[NÚMERO_RG]",
            "parte1_cpf": "[NÚMERO_CPF]",
            "parte1_cnpj": "[NÚMERO_CNPJ]",
            "parte1_endereco": "[ENDEREÇO_COMPLETO]",
            "parte1_rep_nome": "[NOME_REPRESENTANTE]",
            "parte1_rep_cargo": "[CARGO]",
            
            # PARTE 2
            "parte2_nome": "[NOME_EMPRESA]",
            "parte2_cnpj": "[NÚMERO_CNPJ]",
            "parte2_endereco": "[ENDEREÇO_COMPLETO]",
            "parte2_rep_nome": "[NOME_REPRESENTANTE]",
            "parte2_rep_cargo": "[CARGO]",
            "parte2_rep_nacionalidade": "[nacionalidade]",
            "parte2_rep_estado_civil": "[estado civil]",
            "parte2_rep_profissao": "[profissão]",
            "parte2_rep_rg": "[NÚMERO_RG]",
            "parte2_rep_cpf": "[NÚMERO_CPF]",
            
            # PARTE 3
            "parte3_nome": "[NOME_EMPRESA]",
            "parte3_cnpj": "[NÚMERO_CNPJ]",
            "parte3_endereco": "[ENDEREÇO_COMPLETO]",
            "parte3_rep_nome": "[NOME_REPRESENTANTE]",
            "parte3_rep_nacionalidade": "[nacionalidade]",
            "parte3_rep_estado_civil": "[estado civil]",
            "parte3_rep_profissao": "[profissão]",
            "parte3_rep_rg": "[NÚMERO_RG]",
            "parte3_rep_cpf": "[NÚMERO_CPF]",
            
            # PARTE 4
            "parte4_nome": "[NOME_COMPLETO_PARTE_4]",
            "parte4_nacionalidade": "[nacionalidade]",
            "parte4_estado_civil": "[estado civil]",
            "parte4_profissao": "[profissão]",
            "parte4_rg": "[NÚMERO_RG]",
            "parte4_cpf": "[NÚMERO_CPF]",
            "parte4_endereco": "[ENDEREÇO_COMPLETO]",
            
            # INTERVENIENTE 1
            "interveniente1_nome": "[NOME_EMPRESA]",
            "interveniente1_cnpj": "[NÚMERO_CNPJ]",
            "interveniente1_endereco": "[ENDEREÇO_COMPLETO]",
            "interveniente1_rep_nome": "[NOME_REPRESENTANTE]",
            "interveniente1_rep_nacionalidade": "[nacionalidade]",
            "interveniente1_rep_estado_civil": "[estado civil]",
            "interveniente1_rep_profissao": "[profissão]",
            "interveniente1_rep_rg": "[NÚMERO_RG]",
            "interveniente1_rep_cpf": "[NÚMERO_CPF]",
            
            # INTERVENIENTE 2
            "interveniente2_nome": "[NOME_COMPLETO]",
            "interveniente2_nacionalidade": "[nacionalidade]",
            "interveniente2_estado_civil": "[estado civil]",
            "interveniente2_profissao": "[profissão]",
            "interveniente2_rg": "[NÚMERO_RG]",
            "interveniente2_cpf": "[NÚMERO_CPF]",
            "interveniente2_endereco": "[ENDEREÇO_COMPLETO]",
            
            # INTERVENIENTE 3
            "interveniente3_nome": "[NOME_COMPLETO]",
            "interveniente3_nacionalidade": "[nacionalidade]",
            "interveniente3_estado_civil": "[estado civil]",
            "interveniente3_profissao": "[profissão]",
            "interveniente3_rg": "[NÚMERO_RG]",
            "interveniente3_cpf": "[NÚMERO_CPF]",
            "interveniente3_endereco": "[ENDEREÇO_COMPLETO]",
            
            # PRAZOS E OUTROS
            "prazo_exercicio": "[PRAZO]",
            "prazo_registro_marca": "[PRAZO]",
            "prazo_mou": "[PRAZO]",
            "prazo_confidencialidade": "[PRAZO]",
            "metodo_resolucao_disputas": "[MÉTODO DE RESOLUÇÃO DE DISPUTAS]",
            "local_resolucao_disputas": "[LOCAL]",
            "comite_gestor": "[NÚMERO]",
            "reunioes_comite": "[FREQUÊNCIA]",
            "criterios_conclusao": "[CRITÉRIOS]",
            "propriedade_intelectual": "[DIVISÃO]",
            "divulgacao_marketing": "[REGRAS]",
            "numero_vias": "[NÚMERO]",
            "local_assinatura": "[LOCAL]",
            "data_assinatura": "[DATA]",
            "testemunha1_nome": "[NOME_TESTEMUNHA_1]",
            "testemunha1_cpf": "[CPF_TESTEMUNHA_1]",
            "testemunha2_nome": "[NOME_TESTEMUNHA_2]",
            "testemunha2_cpf": "[CPF_TESTEMUNHA_2]"
        }
        
        # Criar um dicionário inverso para facilitar a substituição
        inverse_mapping = {}
        for key, value in mapping.items():
            if value not in inverse_mapping:
                inverse_mapping[value] = []
            inverse_mapping[value].append(key)
        
        # Substituição das variáveis, considerando casos especiais como seções repetidas
        for answer_id, answer_value in answers.items():
            if answer_id in mapping and answer_value:  # Só substitui se o valor não for vazio
                variable = mapping[answer_id]
                logger.info(f"Substituindo variável {variable} pelo valor '{answer_value}' (chave: {answer_id})")
                
                # Registrar a substituição
                if variable in substitutions:
                    substitutions[variable]["valor_substituido"] = answer_value
                    substitutions[variable]["fonte"] = f"answers['{answer_id}']"
                
                # Casos especiais onde a mesma variável aparece em diferentes partes do documento
                if answer_id.startswith("parte2_") and not answer_id.startswith("parte2_rep_"):
                    # PARTE 2 aparece no início e na seção de assinaturas
                    pattern = r'(?s)(\*\*PARTE 2:\*\*.*?' + re.escape(variable) + r'.*?)(\*\*PARTE 3:)'
                    replacement = lambda m: m.group(1).replace(variable, answer_value) + m.group(2)
                    processed_content = re.sub(pattern, replacement, processed_content)
                    
                    # Também substituir na seção de assinaturas
                    pattern = r'(\*\*PARTE 2:\*\* __+\n' + re.escape(variable) + r')'
                    replacement = f"**PARTE 2:** __________________________\n{answer_value}"
                    processed_content = re.sub(pattern, replacement, processed_content)
                elif answer_id.startswith("parte3_") and not answer_id.startswith("parte3_rep_"):
                    # Similar para PARTE 3
                    pattern = r'(?s)(\*\*PARTE 3:\*\*.*?' + re.escape(variable) + r'.*?)(\*\*PARTE 4:)'
                    replacement = lambda m: m.group(1).replace(variable, answer_value) + m.group(2)
                    processed_content = re.sub(pattern, replacement, processed_content)
                    
                    # Também substituir na seção de assinaturas
                    pattern = r'(\*\*PARTE 3:\*\* __+\n' + re.escape(variable) + r')'
                    replacement = f"**PARTE 3:** __________________________\n{answer_value}"
                    processed_content = re.sub(pattern, replacement, processed_content)
                elif answer_id.startswith("interveniente1_") and not answer_id.startswith("interveniente1_rep_"):
                    # Similar para INTERVENIENTE 1
                    pattern = r'(?s)(\*\*INTERVENIENTE 1:\*\*.*?' + re.escape(variable) + r'.*?)(\*\*INTERVENIENTE 2:)'
                    replacement = lambda m: m.group(1).replace(variable, answer_value) + m.group(2)
                    processed_content = re.sub(pattern, replacement, processed_content)
                    
                    # Também substituir na seção de assinaturas
                    pattern = r'(\*\*INTERVENIENTE 1:\*\* __+\n' + re.escape(variable) + r')'
                    replacement = f"**INTERVENIENTE 1:** __________________________\n{answer_value}"
                    processed_content = re.sub(pattern, replacement, processed_content)
                else:
                    # Substituição padrão para as demais variáveis
                    processed_content = processed_content.replace(variable, answer_value)
        
        # Verificar se ainda existem variáveis não substituídas e substituí-las por valores padrão
        for variable, keys in inverse_mapping.items():
            if variable in processed_content:
                # Verificar se alguma das chaves associadas tem valor em answers
                has_value = False
                for key in keys:
                    if key in answers and answers[key]:
                        has_value = True
                        break
                
                # Caso especial para a variável NOME_EMPRESA
                if variable == "[NOME_EMPRESA]" and "parte2_nome" in answers and answers["parte2_nome"]:
                    processed_content = processed_content.replace(variable, answers["parte2_nome"])
                    
                    # Registrar a substituição
                    if variable in substitutions:
                        substitutions[variable]["valor_substituido"] = answers["parte2_nome"]
                        substitutions[variable]["fonte"] = "answers['parte2_nome'] (caso especial NOME_EMPRESA)"
                    
                    continue
                elif variable == "[NOME_COMPLETO_PARTE_1]" and "parte1_nome" in answers and answers["parte1_nome"]:
                    processed_content = processed_content.replace(variable, answers["parte1_nome"])
                    
                    # Registrar a substituição
                    if variable in substitutions:
                        substitutions[variable]["valor_substituido"] = answers["parte1_nome"]
                        substitutions[variable]["fonte"] = "answers['parte1_nome'] (caso especial NOME_COMPLETO_PARTE_1)"
                    
                    continue
                    
                # Se não tiver valor, substituir por um valor padrão
                if not has_value:
                    default_value = None
                    if "NOME" in variable:
                        default_value = "[Nome não informado]"
                    elif "CPF" in variable:
                        default_value = "[CPF não informado]"
                    elif "CNPJ" in variable:
                        default_value = "[CNPJ não informado]"
                    elif "RG" in variable:
                        default_value = "[RG não informado]"
                    elif "ENDEREÇO" in variable:
                        default_value = "[Endereço não informado]"
                    elif "nacionalidade" in variable:
                        default_value = "brasileiro(a)"
                    elif "estado civil" in variable:
                        default_value = "solteiro(a)"
                    elif "profissão" in variable:
                        default_value = "profissional"
                    elif "PRAZO" in variable:
                        default_value = "12 (doze) meses"
                    elif "MÉTODO" in variable:
                        default_value = "arbitragem"
                    elif "LOCAL" in variable:
                        default_value = "São Paulo/SP"
                    elif "NÚMERO" in variable:
                        default_value = "3 (três)"
                    elif "DATA" in variable:
                        from datetime import datetime
                        default_value = datetime.now().strftime("%d/%m/%Y")
                    else:
                        default_value = "[Informação não fornecida]"
                    
                    processed_content = processed_content.replace(variable, default_value)
                    
                    # Registrar a substituição
                    if variable in substitutions:
                        substitutions[variable]["valor_substituido"] = default_value
                        substitutions[variable]["fonte"] = "Valor padrão"
        
        # Converter markdown para texto formatado para o Google Docs
        processed_content = MouProcessorService._convert_markdown_to_google_docs_format(processed_content)
        
        # Verificar no final se ainda existem variáveis não substituídas
        final_variables = re.findall(r'\[([A-Z_]+)\]', processed_content)
        if final_variables:
            print(f"AVISO: Variáveis não substituídas no documento final: {final_variables}")
            
            # Registrar variáveis não substituídas
            for var in final_variables:
                var_tag = f"[{var}]"
                if var_tag in substitutions:
                    substitutions[var_tag]["valor_substituido"] = "NÃO SUBSTITUÍDO"
                    substitutions[var_tag]["fonte"] = "Falha na substituição"
        else:
            print("Todas as variáveis foram substituídas com sucesso!")
        
        # Imprimir relatório de substituições
        print("\n=== RELATÓRIO DE SUBSTITUIÇÕES DE VARIÁVEIS ===")
        print("Variável Original | Valor Substituído | Fonte do Valor")
        print("-" * 80)
        for var, data in substitutions.items():
            valor_subst = data["valor_substituido"] or "NÃO SUBSTITUÍDO"
            fonte = data["fonte"] or "Nenhuma"
            print(f"{var} | {valor_subst} | {fonte}")
        print("-" * 80)
        
        # Retornar tanto o conteúdo processado quanto o dicionário de substituições
        return processed_content, substitutions
        
    @staticmethod
    def _convert_markdown_to_google_docs_format(markdown_content):
        """
        Converte o conteúdo markdown para um formato adequado para o Google Docs
        
        Args:
            markdown_content (str): Conteúdo em formato markdown
            
        Returns:
            str: Conteúdo formatado para o Google Docs
        """
        # Preservar a formatação markdown, mas fazer ajustes para compatibilidade com Google Docs
        
        # Processar listas não ordenadas (- Item → • Item)
        content = re.sub(r'^(\s*)[-*]\s+(.+)$', r'\1• \2', markdown_content, flags=re.MULTILINE)
        
        # Remover completamente os símbolos # dos títulos, mantendo apenas o texto
        # Exemplo: "# Título" -> "Título"
        content = re.sub(r'^(#{1,6})\s+(.+)$', r'\2', content, flags=re.MULTILINE)
        
        # Garantir que listas ordenadas tenham espaçamento adequado (já mantém números como estão)
        content = re.sub(r'^(\s*\d+\.)([^ ])', r'\1 \2', content, flags=re.MULTILINE)
        
        # Adicionar quebras de linha extras após títulos para melhor formatação
        # Não precisamos disso agora que removemos os #, mas mantemos o código para referência
        # content = re.sub(r'^(#+.*)$', r'\1\n', content, flags=re.MULTILINE)
        
        # Garantir que parágrafos tenham espaçamento adequado
        content = re.sub(r'([^\n])\n([^\n•\d])', r'\1\n\n\2', content)
        
        # Remover caracteres de escape desnecessários
        content = re.sub(r'\\([*_#])', r'\1', content)
        
        # Adicionar mais espaço ao redor dos títulos para melhor separação visual
        # Identificamos títulos como linhas que começavam com # antes da substituição
        # Agora vamos adicionar linhas em branco antes e depois de parágrafos curtos (potenciais títulos)
        lines = content.split('\n')
        formatted_lines = []
        
        for i, line in enumerate(lines):
            # Se a linha não estiver vazia e for relativamente curta (provável título)
            if line and len(line.strip()) < 100 and not line.strip().startswith('•') and not re.match(r'^\d+\.', line.strip()):
                # Adicionar uma linha em branco antes, se não for a primeira linha e a anterior não estiver vazia
                if i > 0 and lines[i-1].strip():
                    formatted_lines.append('')
                    
                # Adicionar a linha
                formatted_lines.append(line)
                
                # Adicionar uma linha em branco depois, se não for a última linha e a próxima não estiver vazia
                if i < len(lines) - 1 and lines[i+1].strip():
                    formatted_lines.append('')
            else:
                # Adicionar a linha normalmente
                formatted_lines.append(line)
        
        content = '\n'.join(formatted_lines)
        
        return content


class OpenAIService:
    """
    Serviço para interagir com a API da OpenAI
    """
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
    
    def extract_context(self, transcript):
        """
        Extrai contexto relevante de um texto
        
        Args:
            transcript (str): Texto a ser analisado
            
        Returns:
            dict: Contexto extraído
        """
        prompt = f"""
        Com base no seguinte texto, identifique e extraia as informações mais relevantes para um contrato:
        
        {transcript}
        
        Formate a sua resposta como JSON com os seguintes campos:
        - partes: lista com os nomes das partes envolvidas
        - objeto: descrição do objeto do contrato
        - datas: datas importantes mencionadas
        - valores: valores financeiros mencionados
        - obrigacoes: obrigações das partes
        - informacoes_adicionais: outras informações relevantes
        """
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Você é um assistente especializado em análise jurídica e extração de informações."},
                {"role": "user", "content": prompt}
            ]
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            return result
        except:
            return {
                "partes": [],
                "objeto": "",
                "datas": [],
                "valores": [],
                "obrigacoes": [],
                "informacoes_adicionais": response.choices[0].message.content
            }
    
    def generate_questions(self, template_content, context):
        """
        Gera perguntas relevantes com base no template e no contexto
        
        Args:
            template_content (str): Conteúdo do template
            context (dict): Contexto extraído do texto
            
        Returns:
            list: Lista de perguntas geradas
        """
        prompt = f"""
        Analise o seguinte template de contrato e o contexto extraído, e gere perguntas adicionais que precisam ser respondidas para completar o contrato:
        
        === TEMPLATE ===
        {template_content[:2000]}...
        
        === CONTEXTO ===
        {json.dumps(context, indent=2, ensure_ascii=False)}
        
        Gere uma lista JSON de perguntas objetivas. Cada pergunta deve ter os seguintes campos:
        - id: identificador único para a pergunta
        - question: texto da pergunta
        - context: informações do contexto que podem ajudar a responder
        """
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Você é um assistente especializado em análise de contratos."},
                {"role": "user", "content": prompt}
            ]
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            return result
        except:
            return []
    
    def analyze_compliance(self, contract_content):
        """
        Analisa a conformidade do contrato
        
        Args:
            contract_content (str): Conteúdo do contrato
            
        Returns:
            dict: Análise de conformidade
        """
        prompt = f"""
        Analise o seguinte contrato e identifique possíveis problemas ou melhorias:
        
        {contract_content[:4000]}...
        
        Formate sua resposta como JSON com os seguintes campos:
        - problemas: lista de problemas identificados, cada um com descrição e gravidade (alta, média, baixa)
        - melhorias: sugestões de melhorias para o contrato
        - analise_geral: avaliação geral do contrato
        """
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "Você é um assistente especializado em análise jurídica e revisão de contratos."},
                {"role": "user", "content": prompt}
            ]
        )
        
        try:
            result = json.loads(response.choices[0].message.content)
            return result
        except:
            return {
                "problemas": [],
                "melhorias": [],
                "analise_geral": response.choices[0].message.content
            }


class GoogleDocsService:
    """
    Serviço para interagir com a API do Google Docs
    """
    
    def __init__(self):
        self.credentials = service_account.Credentials.from_service_account_file(
            settings.GOOGLE_CREDENTIALS_PATH,
            scopes=['https://www.googleapis.com/auth/documents', 'https://www.googleapis.com/auth/drive']
        )
        self.docs_service = build('docs', 'v1', credentials=self.credentials)
        self.drive_service = build('drive', 'v3', credentials=self.credentials)
    
    def create_document(self, title, content):
        """
        Cria um documento no Google Docs
        
        Args:
            title (str): Título do documento
            content (str): Conteúdo do documento
            
        Returns:
            str: ID do documento criado
        """
        document = {
            'title': title
        }
        
        doc = self.docs_service.documents().create(body=document).execute()
        document_id = doc.get('documentId')
        
        # Converter markdown para texto formatado
        requests = self._markdown_to_doc_requests(content)
        
        self.docs_service.documents().batchUpdate(
            documentId=document_id,
            body={'requests': requests}
        ).execute()
        
        return document_id
    
    def _markdown_to_doc_requests(self, markdown_content):
        """
        Converte markdown para requisições de formatação do Google Docs
        
        Args:
            markdown_content (str): Conteúdo em markdown
            
        Returns:
            list: Lista de requisições para formatação
        """
        # Primeiro, inserir o texto sem formatação
        processed_text = re.sub(r'#+ |((\*\*)|__)(.*?)((\*\*)|__)', r'\3', markdown_content)
        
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
        
        # Adicionar formatação para títulos
        text = processed_text
        index = 1
        
        # Formatar títulos
        for match in re.finditer(r'^(#+) (.*)$', markdown_content, re.MULTILINE):
            level = len(match.group(1))
            title_text = match.group(2)
            
            # Encontrar o índice no texto já limpo
            title_index = text.find(title_text, index - 1)
            
            # Verificar se o título foi encontrado e não é vazio
            if title_index != -1 and len(title_text.strip()) > 0:
                requests.append({
                    'updateTextStyle': {
                        'range': {
                            'startIndex': title_index + 1,
                            'endIndex': title_index + len(title_text) + 1
                        },
                        'textStyle': {
                            'bold': True,
                            'fontSize': {
                                'magnitude': 18 - (level - 1) * 2,
                                'unit': 'PT'
                            }
                        },
                        'fields': 'bold,fontSize'
                    }
                })
                index = title_index + len(title_text)
        
        # Formatar negrito
        for match in re.finditer(r'(\*\*|__)(.*?)(\*\*|__)', markdown_content):
            bold_text = match.group(2)
            
            # Pular se o texto for vazio
            if not bold_text or not bold_text.strip():
                continue
            
            # Encontrar o índice no texto já limpo
            bold_index = text.find(bold_text, index - 1)
            
            # Verificar se foi encontrado e não é vazio
            if bold_index != -1 and len(bold_text.strip()) > 0:
                requests.append({
                    'updateTextStyle': {
                        'range': {
                            'startIndex': bold_index + 1,
                            'endIndex': bold_index + len(bold_text) + 1
                        },
                        'textStyle': {
                            'bold': True
                        },
                        'fields': 'bold'
                    }
                })
                index = bold_index + len(bold_text)
        
        return requests
    
    def get_document_download_link(self, document_id):
        """
        Obtém o link para download do documento
        
        Args:
            document_id (str): ID do documento
            
        Returns:
            str: Link para download do documento
        """
        # Configurar permissões de compartilhamento (qualquer pessoa pode visualizar)
        self.drive_service.permissions().create(
            fileId=document_id,
            body={
                'type': 'anyone',
                'role': 'reader'
            }
        ).execute()
        
        # Obter o link para download
        return f"https://docs.google.com/document/d/{document_id}/export?format=pdf"
    
    def export_document_as_pdf(self, document_id):
        """
        Exporta o documento como PDF
        
        Args:
            document_id (str): ID do documento
            
        Returns:
            bytes: Conteúdo do PDF
        """
        request = self.drive_service.files().export_media(fileId=document_id, mimeType='application/pdf')
        file = io.BytesIO()
        downloader = MediaIoBaseDownload(file, request)
        done = False
        while done is False:
            status, done = downloader.next_chunk()
        
        return file.getvalue() 