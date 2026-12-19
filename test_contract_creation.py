#!/usr/bin/env python
import os
import sys
import django
import json
import shutil
import re
import tempfile
from datetime import datetime
from pathlib import Path
from django.test import TestCase
from unittest.mock import patch, MagicMock
import inspect

# Configurar o ambiente Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'django_project.settings')
django.setup()

# Importar os modelos e serviços necessários
from django.contrib.auth import get_user_model
from contracts_app.models import Contract, ContractTemplate, ContractContext, ContractParties
from contracts_app.use_cases import ContractCreationUseCase
from ai_integration_app.interfaces import AIServiceInterface
from docs_integration_app.interfaces import GoogleDocsServiceInterface

# Tentar importar reportlab para geração de PDFs
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    print("Biblioteca reportlab não encontrada. Será usado um PDF simples.")

# Classe para capturar interações entre usuário e IA
class InteractionRecorder:
    """
    Classe para gravar interações entre usuário e IA para mockagem futura
    """
    def __init__(self, interaction_file=None):
        """
        Inicializa o gravador de interações
        
        Args:
            interaction_file (str): Caminho do arquivo onde as interações serão salvas
        """
        self.interactions = []
        self.interaction_file = interaction_file or "tests_outputs/mou_interactions.txt"
        # Verificar se o arquivo já existe e carregar se existir
        self._load_interactions()
        # Flag para indicar se já encontramos as partes
        self.parties_loaded = False
        self.parties_data = None
    
    def record_user_input(self, prompt, user_input):
        """
        Registra uma entrada do usuário
        
        Args:
            prompt (str): A pergunta ou contexto apresentado ao usuário
            user_input (str): A resposta do usuário
        """
        self.interactions.append({
            'type': 'user_input',
            'prompt': prompt,
            'response': user_input,
            'timestamp': datetime.now().isoformat()
        })
        self._save_interactions()
    
    def record_ai_response(self, context, ai_response):
        """
        Registra uma resposta da IA
        
        Args:
            context (str): O contexto ou pergunta enviada para a IA
            ai_response (str ou dict): A resposta da IA
        """
        self.interactions.append({
            'type': 'ai_response',
            'context': context,
            'response': ai_response,
            'timestamp': datetime.now().isoformat()
        })
        self._save_interactions()
    
    def _save_interactions(self):
        """Salva as interações no arquivo"""
        # Garantir que o diretório exista
        os.makedirs(os.path.dirname(self.interaction_file), exist_ok=True)
        
        with open(self.interaction_file, 'w', encoding='utf-8') as f:
            json.dump(self.interactions, f, ensure_ascii=False, indent=2)
    
    def _load_interactions(self):
        """Carrega interações salvas anteriormente, se existirem"""
        if os.path.exists(self.interaction_file):
            try:
                with open(self.interaction_file, 'r', encoding='utf-8') as f:
                    self.interactions = json.load(f)
            except json.JSONDecodeError:
                print(f"Erro ao carregar arquivo de interações: {self.interaction_file}")
                self.interactions = []
        else:
            self.interactions = []
    
    def get_ai_response_for_context(self, context_key, default=None):
        """
        Busca uma resposta de IA com base no contexto
        
        Args:
            context_key (str): Palavra-chave ou identificador do contexto
            default: Valor padrão caso não encontre
            
        Returns:
            A resposta da IA ou o valor padrão
        """
        for interaction in self.interactions:
            if interaction['type'] == 'ai_response' and context_key in str(interaction['context']):
                return interaction['response']
        return default
    
    def get_user_input_for_prompt(self, prompt_key, default=None):
        """
        Busca uma entrada de usuário com base na pergunta
        
        Args:
            prompt_key (str): Palavra-chave ou identificador da pergunta
            default: Valor padrão caso não encontre
            
        Returns:
            A entrada do usuário ou o valor padrão
        """
        # Simplificar a chave para facilitar a correspondência
        prompt_key_simple = prompt_key.lower().strip().replace("?", "").replace(":", "")
        
        for interaction in self.interactions:
            if interaction['type'] == 'user_input':
                # Simplificar o prompt armazenado também
                stored_prompt = interaction['prompt'].lower().strip().replace("?", "").replace(":", "")
                
                # Verificar correspondência aproximada
                if prompt_key_simple == stored_prompt or prompt_key_simple in stored_prompt or stored_prompt in prompt_key_simple:
                    print(f"Encontrada correspondência para o prompt: '{prompt_key}'")
                    return interaction['response']
                
                # Para perguntas específicas, verificar palavras-chave
                if "nome" in prompt_key_simple and "nome" in stored_prompt:
                    return interaction['response']
                if "cnpj" in prompt_key_simple and "cnpj" in stored_prompt:
                    return interaction['response']
                if "endereço" in prompt_key_simple and "endereço" in stored_prompt:
                    return interaction['response']
                if "representante" in prompt_key_simple and "representante" in stored_prompt:
                    return interaction['response']
                if "cargo" in prompt_key_simple and "cargo" in stored_prompt:
                    return interaction['response']
                
        return default

    def get_parties_data(self):
        """
        Busca os dados das partes no arquivo de interações
        
        Returns:
            dict: Dados das partes ou None se não encontrar
        """
        if self.parties_loaded:
            return self.parties_data
            
        for interaction in self.interactions:
            if interaction['type'] == 'user_input' and 'prompt' in interaction and 'Forneça as informações das partes' in interaction['prompt']:
                if isinstance(interaction['response'], dict) and 'part1' in interaction['response'] and 'part2' in interaction['response']:
                    print("Carregando dados das partes do arquivo de interações...")
                    self.parties_data = interaction['response']
                    self.parties_loaded = True
                    return self.parties_data
        
        return None
        
    def get_response_by_id(self, question_id, default=None):
        """
        Busca uma resposta com base no ID da pergunta
        
        Args:
            question_id (str): ID da pergunta (por exemplo, 'prazo_mou')
            default: Valor padrão caso não encontre
            
        Returns:
            A resposta para a pergunta específica ou o valor padrão
        """
        # Construir mapeamento de perguntas específicas do MOU
        mou_questions = {
            'prazo_mou': ['prazo do mou', 'vigência', 'duração'],
            'prazo_confidencialidade': ['prazo de confidencialidade', 'período de sigilo'],
            'metodo_resolucao_disputas': ['método de resolução', 'resolução de disputas', 'arbitragem'],
            'local_resolucao_disputas': ['local para resolução', 'cidade de arbitragem'],
            'comite_gestor': ['comitê gestor', 'formação do comitê'],
            'reunioes_comite': ['frequência de reuniões', 'periodicidade'],
            'criterios_conclusao': ['critérios para conclusão', 'projeto concluído'],
            'propriedade_intelectual': ['propriedade intelectual', 'divisão da propriedade'],
            'divulgacao_marketing': ['divulgação', 'marketing', 'publicidade'],
            'numero_vias': ['quantas vias', 'número de vias']
        }
        
        # Se o ID está no mapeamento, buscar por keywords relacionadas
        if question_id in mou_questions:
            keywords = mou_questions[question_id]
            
            # Buscar nas interações
            for interaction in self.interactions:
                if interaction['type'] == 'user_input':
                    question = interaction['prompt'].lower()
                    
                    # Verificar se alguma keyword está na pergunta
                    if any(keyword in question for keyword in keywords):
                        answer = interaction['response']
                        if answer:  # Se a resposta não for vazia
                            print(f"Encontrada resposta específica para '{question_id}': {answer[:50]}..." if len(str(answer)) > 50 else f"Encontrada resposta específica para '{question_id}': {answer}")
                            return answer
        
        # Se não encontrou por ID, tentar método padrão
        return self.get_user_input_for_prompt(question_id, default)

# Mock das interfaces necessárias para o caso de uso
class RecordingAIService(AIServiceInterface):
    """
    Serviço de IA que grava as interações para testes e mockagem
    """
    
    def __init__(self, recorder, use_mock=False, use_interactions_file=True):
        """
        Inicializa o serviço de IA
        
        Args:
            recorder (InteractionRecorder): Gravador de interações
            use_mock (bool): Se True, usa respostas mockadas pré-definidas
            use_interactions_file (bool): Se True, prioriza o uso das interações salvas no arquivo
        """
        self.recorder = recorder
        self.use_mock = use_mock
        self.use_interactions_file = use_interactions_file
    
    def analyze_context(self, transcript, additional_info=None):
        """
        Analisa o contexto da negociação
        
        Args:
            transcript (str): Transcrição da negociação
            additional_info (str): Informações adicionais
            
        Returns:
            dict: Dados extraídos do contexto
        """
        context = f"ANÁLISE DE CONTEXTO: {transcript[:50]}..."
        
        # Verificar se existe resposta salva no arquivo de interações
        if self.use_interactions_file:
            saved_response = self.recorder.get_ai_response_for_context('ANÁLISE DE CONTEXTO', None)
            if saved_response:
                print("Usando resposta salva do arquivo de interações para análise de contexto")
                return saved_response
        
        # Verificar se deve usar mock
        if self.use_mock:
            mock_response = self.recorder.get_ai_response_for_context('ANÁLISE DE CONTEXTO', None)
            if mock_response:
                return mock_response
        
        # Gerar resposta real (substituir por chamada real à API em produção)
        response = {
            "partes": ["TechCorp", "InvestGroup", "Comitê Gestor"],
            "objeto": "Desenvolvimento conjunto de uma plataforma de gestão financeira com IA",
            "datas": ["12 meses para desenvolvimento", "entregas parciais a cada 3 meses"],
            "valores": ["R$ 1.500.000,00 de investimento inicial", "60% InvestGroup", "40% TechCorp"],
            "obrigacoes": [
                "Formar comitê gestor", 
                "Entregar relatórios trimestrais",
                "Desenvolver plataforma de gestão financeira"
            ],
            "informacoes_adicionais": "Plataforma para automatizar análises de investimentos e oferecer recomendações personalizadas."
        }
        
        # Registrar a interação
        self.recorder.record_ai_response(context, response)
        
        return response
    
    def generate_questions(self, context):
        """
        Gera perguntas com base no contexto
        
        Args:
            context (dict): Contexto extraído
            
        Returns:
            list: Lista de perguntas geradas
        """
        context_key = f"GERAÇÃO DE PERGUNTAS: {str(context)[:100]}..."
        
        # Verificar se existe resposta salva no arquivo de interações
        if self.use_interactions_file:
            saved_response = self.recorder.get_ai_response_for_context('GERAÇÃO DE PERGUNTAS', None)
            if saved_response:
                print("Usando resposta salva do arquivo de interações para geração de perguntas")
                return saved_response
        
        # Verificar se deve usar mock
        if self.use_mock:
            mock_response = self.recorder.get_ai_response_for_context('GERAÇÃO DE PERGUNTAS', None)
            if mock_response:
                return mock_response
        
        # Gerar resposta real (substituir por chamada real à API em produção)
        questions = [
            {"id": "prazo_mou", "question": "Qual o prazo do MOU?"},
            {"id": "prazo_confidencialidade", "question": "Qual o prazo de confidencialidade?"},
            {"id": "metodo_resolucao_disputas", "question": "Qual o método de resolução de disputas?"},
            {"id": "local_resolucao_disputas", "question": "Qual o local para resolução de disputas?"},
            {"id": "comite_gestor", "question": "Como será formado o comitê gestor?"},
            {"id": "reunioes_comite", "question": "Qual a frequência de reuniões do comitê gestor?"},
            {"id": "criterios_conclusao", "question": "Quais são os critérios para conclusão do projeto?"},
            {"id": "propriedade_intelectual", "question": "Como será a divisão da propriedade intelectual?"},
            {"id": "divulgacao_marketing", "question": "Quais as regras para divulgação de marketing?"},
            {"id": "numero_vias", "question": "Em quantas vias será assinado o MOU?"}
        ]
        
        # Registrar a interação
        self.recorder.record_ai_response(context_key, questions)
        
        return questions
    
    def generate_contract(self, template_id, data):
        """
        Gera o contrato a partir do template e dados
        
        Args:
            template_id (str): ID do template
            data (dict): Dados para preenchimento do template
            
        Returns:
            str: Conteúdo do contrato gerado
        """
        context_key = f"GERAÇÃO DE CONTRATO: template_id={template_id}, data_keys={list(data.keys())[:5]}..."
        
        # Verificar se existe resposta salva no arquivo de interações
        if self.use_interactions_file:
            saved_response = self.recorder.get_ai_response_for_context('GERAÇÃO DE CONTRATO', None)
            if saved_response:
                print("Usando resposta salva do arquivo de interações para geração de contrato")
                return saved_response
        
        # Verificar se deve usar mock
        if self.use_mock:
            # Buscar resposta mockada
            mock_response = self.recorder.get_ai_response_for_context('GERAÇÃO DE CONTRATO', None)
            if mock_response:
                return mock_response
        
        # Obter o template do banco de dados
        try:
            from contracts_app.models import ContractTemplate
            template = ContractTemplate.objects.get(id=int(template_id))
            template_content = template.content
            
            # Usar o serviço de processamento de MOU para substituir as variáveis
            from contracts_app.services import MouProcessorService
            contract_text = MouProcessorService.process_mou_template(template_content, data)
            
            # Registrar a interação
            self.recorder.record_ai_response(context_key, contract_text)
            
            return contract_text
        except Exception as e:
            print(f"Erro ao obter template: {str(e)}")
            
            # Fallback para o contrato hardcoded (para compatibilidade)
            contract_text = f"""# Memorando de Entendimento (MOU)

## Partes
1. **{data.get('parte1_nome', 'TechCorp Desenvolvimento de Software S.A.')}**
   - CNPJ: {data.get('parte1_cnpj', '12.345.678/0001-90')}
   - Endereço: {data.get('parte1_endereco', 'Av. Paulista, 1000, 10º andar, São Paulo/SP')}
   - Representante: {data.get('parte1_rep_nome', 'Maria Santos')}

2. **{data.get('parte2_nome', 'InvestGroup Participações e Investimentos Ltda.')}**
   - CNPJ: {data.get('parte2_cnpj', '98.765.432/0001-21')}
   - Endereço: {data.get('parte2_endereco', 'Rua Faria Lima, 500, 15º andar, São Paulo/SP')}
   - Representante: {data.get('parte2_rep_nome', 'Carlos Oliveira')}

## Objeto
{data.get('objeto', 'Desenvolvimento conjunto de uma plataforma de gestão financeira com IA')}

## Contextualização
As partes firmam o presente Memorando de Entendimento ("MOU") com o objetivo de estabelecer os princípios e condições básicas que nortearão a negociação e desenvolvimento de uma plataforma de gestão financeira utilizando inteligência artificial.

A plataforma terá como principais funcionalidades a automatização de análises de investimentos e a oferta de recomendações personalizadas aos usuários com base em dados de mercado e no perfil do investidor.

## Investimento e Participação
- Valor total do investimento inicial: R$ 1.500.000,00 (um milhão e quinhentos mil reais)
- Distribuição da participação:
  - InvestGroup: 60% (sessenta por cento)
  - TechCorp: 40% (quarenta por cento)

## Vigência
O presente MOU terá vigência de {data.get('prazo_mou', '12 meses')}, podendo ser prorrogado mediante acordo escrito entre as partes.

## Confidencialidade
As partes se comprometem a manter confidencialidade sobre todas as informações compartilhadas durante a vigência deste MOU e por um período adicional de {data.get('prazo_confidencialidade', '24 meses')} após seu término.

## Governança
Será constituído um comitê gestor com {data.get('comite_gestor', '3 representantes de cada empresa')}, que se reunirá {data.get('reunioes_comite', 'quinzenalmente')} para acompanhamento do projeto.

## Cronograma
O desenvolvimento do projeto seguirá o seguinte cronograma:
- Planejamento inicial: 30 dias
- Desenvolvimento de protótipo: 90 dias
- Lançamento de MVP (Minimum Viable Product): 180 dias
- Versão final da plataforma: 360 dias

## Critérios de Conclusão
O projeto será considerado concluído quando {data.get('criterios_conclusao', 'a plataforma estiver operacional com todas as funcionalidades listadas no Anexo I e receber aprovação do comitê gestor')}.

## Propriedade Intelectual
A propriedade intelectual desenvolvida no âmbito deste projeto será {data.get('propriedade_intelectual', 'compartilhada igualmente entre as partes')}.

## Divulgação e Marketing
Qualquer divulgação sobre o projeto ou uso das marcas das partes deverá ser {data.get('divulgacao_marketing', 'previamente aprovada por escrito por ambas as partes')}.

## Resolução de Disputas
Quaisquer controvérsias decorrentes deste instrumento serão resolvidas por meio de {data.get('metodo_resolucao_disputas', 'arbitragem')}, a ser realizada na cidade de {data.get('local_resolucao_disputas', 'São Paulo/SP')}.

## Disposições Gerais
Este MOU não constitui uma sociedade, joint venture ou qualquer outra forma de associação legal entre as partes, tampouco cria obrigações vinculantes além daquelas expressamente aqui previstas.

## Assinaturas
Este memorando será assinado em {data.get('numero_vias', '3 (três)')} vias de igual teor e forma.

Local: {data.get('local_assinatura', 'São Paulo/SP')}
Data: {data.get('data_assinatura', datetime.now().strftime("%d/%m/%Y"))}

___________________________
{data.get('parte1_rep_nome', 'Maria Santos')}
{data.get('parte1_rep_cargo', 'CEO')}
{data.get('parte1_nome', 'TechCorp Desenvolvimento de Software S.A.')}

___________________________
{data.get('parte2_rep_nome', 'Carlos Oliveira')}
{data.get('parte2_rep_cargo', 'Presidente')}
{data.get('parte2_nome', 'InvestGroup Participações e Investimentos Ltda.')}

TESTEMUNHAS:

1. ___________________________
   Nome: {data.get('testemunha1_nome', 'Ana Pereira')}
   CPF: {data.get('testemunha1_cpf', '111.222.333-44')}

2. ___________________________
   Nome: {data.get('testemunha2_nome', 'Roberto Santos')}
   CPF: {data.get('testemunha2_cpf', '555.666.777-88')}
"""
        
        # Registrar a interação
        self.recorder.record_ai_response(context_key, contract_text)
        
        return contract_text
    
    def analyze_compliance(self, contract_text):
        """
        Analisa a conformidade do contrato
        
        Args:
            contract_text (str): Texto do contrato
            
        Returns:
            list: Lista de problemas de conformidade encontrados
        """
        context_key = f"ANÁLISE DE CONFORMIDADE: {contract_text[:100]}..."
        
        # Verificar se existe resposta salva no arquivo de interações
        if self.use_interactions_file:
            saved_response = self.recorder.get_ai_response_for_context('ANÁLISE DE CONFORMIDADE', None)
            if saved_response:
                print("Usando resposta salva do arquivo de interações para análise de conformidade")
                return saved_response
        
        if self.use_mock:
            # Buscar resposta mockada
            mock_response = self.recorder.get_ai_response_for_context('ANÁLISE DE CONFORMIDADE', None)
            if mock_response:
                return mock_response
        
        # Gerar resposta real (substituir por chamada real à API em produção)
        issues = [
            {
                "type": "suggestion",
                "text": "Considere adicionar uma cláusula sobre propriedade intelectual mais detalhada",
                "severity": "low"
            },
            {
                "type": "suggestion",
                "text": "Recomenda-se especificar com mais clareza os entregáveis de cada fase do projeto",
                "severity": "medium"
            },
            {
                "type": "info",
                "text": "A cláusula de confidencialidade está adequada às práticas de mercado",
                "severity": "info"
            }
        ]
        
        # Registrar a interação
        self.recorder.record_ai_response(context_key, issues)
        
        return issues

# Mock para o serviço de PDF
class MockPDFService:
    def markdown_to_pdf(self, markdown_content, output_path):
        """
        Converte o conteúdo markdown para um PDF.
        Usa a biblioteca reportlab se disponível, ou gera um PDF simples.
        """
        print(f"Gerando PDF em: {output_path}")
        print(f"Primeiros 200 caracteres do conteúdo: {markdown_content[:200]}")
        
        # Verificar se existem variáveis não substituídas
        import re
        variables = re.findall(r'\[([A-Z_]+)\]', markdown_content)
        if variables:
            print(f"\nATENÇÃO: Variáveis não substituídas encontradas no documento final:")
            for var in variables:
                print(f"  - [{var}]")
            print("\nIsso pode indicar um problema no mapeamento de variáveis ou nas respostas fornecidas.")
            print("Verifique o arquivo contracts_app/services.py e o mapeamento em MouProcessorService.")
        
        try:
            if REPORTLAB_AVAILABLE:
                return self._generate_with_reportlab(markdown_content, output_path)
            else:
                return self._generate_simple_pdf(markdown_content, output_path)
        except Exception as e:
            print(f"Erro ao gerar PDF: {str(e)}")
            # Tentar método alternativo em caso de erro
            try:
                return self._generate_simple_pdf(markdown_content, output_path)
            except Exception as e2:
                print(f"Erro ao gerar PDF simples: {str(e2)}")
                return None
                
    def _generate_with_reportlab(self, markdown_content, output_path):
        """Gera um PDF usando reportlab com formatação do Markdown."""
        # Converter marcadores markdown para estilo reportlab
        # Esta é uma conversão simples, você pode melhorá-la conforme necessário
        lines = markdown_content.split('\n')
        
        # Configurar o documento
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        story = []
        
        # Obter estilos
        styles = getSampleStyleSheet()
        title_style = styles['Title']
        heading1_style = styles['Heading1']
        heading2_style = styles['Heading2']
        normal_style = styles['Normal']
        
        # Adicionar estilos personalizados
        styles.add(ParagraphStyle(
            name='Bold',
            parent=styles['Normal'],
            fontName='Helvetica-Bold'
        ))
        
        # Processar as linhas
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                story.append(Spacer(1, 12))
                continue
                
            # Cabeçalhos principais (Título)
            if line.startswith('# '):
                story.append(Paragraph(line[2:], title_style))
                story.append(Spacer(1, 12))
            
            # Cabeçalhos de seção
            elif line.startswith('## '):
                current_section = line[3:]
                story.append(Paragraph(current_section, heading1_style))
                story.append(Spacer(1, 10))
            
            # Itens com marcadores
            elif line.startswith('- '):
                story.append(Paragraph(f"• {line[2:]}", normal_style))
            
            # Linhas de assinatura
            elif line.startswith('___'):
                story.append(Paragraph("_______________________", normal_style))
            
            # Texto em negrito
            elif '**' in line:
                parts = line.split('**')
                styled_text = ''
                for i, part in enumerate(parts):
                    if i % 2 == 1:  # Texto entre ** (negrito)
                        styled_text += f"<b>{part}</b>"
                    else:
                        styled_text += part
                story.append(Paragraph(styled_text, normal_style))
            
            # Texto normal
            else:
                story.append(Paragraph(line, normal_style))
        
        # Construir o documento
        doc.build(story)
        
        print(f"PDF gerado com reportlab: {output_path}")
        return output_path
    
    def _generate_simple_pdf(self, markdown_content, output_path):
        """Gera um PDF simples com conteúdo básico mas visível."""
        # Um PDF mínimo com texto visível
        c = canvas.Canvas(output_path, pagesize=A4)
        width, height = A4
        
        # Destacar variáveis não substituídas
        import re
        variables = re.findall(r'\[([A-Z_]+)\]', markdown_content)
        for var in variables:
            pattern = f"\\[{var}\\]"
            replacement = f"*** NÃO SUBSTITUÍDO: [{var}] ***"
            markdown_content = re.sub(pattern, replacement, markdown_content)
        
        # Configurar o título
        c.setFont("Helvetica-Bold", 18)
        title = "CONTRATO - DOCUMENTO GERADO EM TESTE"
        c.drawString(72, height - 72, title)
        
        # Adicionar o conteúdo do contrato
        c.setFont("Helvetica", 10)
        y = height - 100
        
        # Separar as linhas do markdown
        lines = markdown_content.split('\n')
        for line in lines:
            # Pular para a próxima página se necessário
            if y < 72:
                c.showPage()
                y = height - 72
                c.setFont("Helvetica", 10)
            
            # Tratar cabeçalhos
            if line.startswith('# '):
                c.setFont("Helvetica-Bold", 16)
                c.drawString(72, y, line[2:])
                c.setFont("Helvetica", 10)
                y -= 24
            elif line.startswith('## '):
                c.setFont("Helvetica-Bold", 14)
                c.drawString(72, y, line[3:])
                c.setFont("Helvetica", 10)
                y -= 20
            # Tratar lista com marcadores
            elif line.startswith('- '):
                c.drawString(72, y, f"• {line[2:]}")
                y -= 16
            # Pular linhas vazias
            elif not line.strip():
                y -= 12
            # Texto normal
            else:
                # Remover marcadores de formatação markdown simples
                line = line.replace('**', '')
                c.drawString(72, y, line)
                y -= 16
                
        # Adicionar rodapé
        c.setFont("Helvetica-Italic", 8)
        c.drawString(72, 36, f"Documento gerado para testes em {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        c.drawString(72, 24, "Este documento é uma simulação e não possui valor legal.")
        
        # Finalizar o documento
        c.save()
        
        print(f"PDF simples gerado: {output_path}")
        return output_path

class LocalFileDocsService(GoogleDocsServiceInterface):
    """Serviço que salva documentos localmente em vez de no Google Docs"""
    
    def __init__(self):
        # Criar diretório de saída se não existir
        self.output_dir = Path("tests_outputs")
        self.output_dir.mkdir(exist_ok=True)
    
    def create_document(self, title, content, user_email=None, public_access=False):
        # Cria um arquivo local
        file_id = f"doc_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        file_path = self.output_dir / f"{file_id}.txt"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"TÍTULO: {title}\n\n")
            f.write(content)
        
        return file_id
    
    def update_document(self, doc_id, content):
        # Atualiza um arquivo local
        file_path = self.output_dir / f"{doc_id}.txt"
        
        with open(file_path, 'a', encoding='utf-8') as f:
            f.write("\n\n----- ATUALIZAÇÃO -----\n\n")
            f.write(content)
            
        return True
    
    def share_document(self, doc_id, user_email):
        # Simulação de compartilhamento (registra em um arquivo)
        file_path = self.output_dir / f"{doc_id}_shared.txt"
        
        with open(file_path, 'a', encoding='utf-8') as f:
            f.write(f"Documento {doc_id} compartilhado com {user_email} em {datetime.now()}\n")
            
        return True
    
    def get_document_content(self, doc_id):
        # Obtém o conteúdo de um arquivo local
        file_path = self.output_dir / f"{doc_id}.txt"
        
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        return ""
    
    def format_document(self, doc_id, formatting_instructions):
        # Simula formatação (registra as instruções em um arquivo)
        file_path = self.output_dir / f"{doc_id}_formatting.txt"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"Instruções de formatação para {doc_id}:\n")
            f.write(json.dumps(formatting_instructions, indent=2))
            
        return True
    
    def upload_pdf(self, pdf_path, title, user_email=None, public_access=False):
        # Copia o PDF para o diretório de saída com nome especial
        file_id = f"pdf_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        try:
            # Verificar se o arquivo existe
            if not os.path.exists(pdf_path):
                print(f"Arquivo PDF não encontrado: {pdf_path}")
                return None
            
            # Copiar o arquivo em modo binário
            dest_path = self.output_dir / f"{file_id}.pdf"
            
            # Em vez de abrir e escrever o conteúdo, vamos usar shutil.copy2
            # que preserva todos os metadados e trata corretamente arquivos binários
            shutil.copy2(pdf_path, dest_path)
            
            print(f"PDF copiado com sucesso para: {dest_path}")
            
            # Se há email do usuário, simular compartilhamento
            if user_email:
                share_path = self.output_dir / f"{file_id}_shared.txt"
                with open(share_path, 'w', encoding='utf-8') as f:
                    f.write(f"PDF {file_id} compartilhado com {user_email} em {datetime.now()}\n")
            
            # Retorna o ID do arquivo como se fosse um ID do Google Drive
            return file_id
            
        except Exception as e:
            print(f"Erro ao copiar PDF: {str(e)}")
            return None
    
    def get_document_url(self, doc_id):
        # Retorna o caminho local do arquivo
        return str(self.output_dir / f"{doc_id}.pdf")

User = get_user_model()

# Função auxiliar para capturar entrada do usuário de forma segura
def get_user_input(prompt_text, multiline=False, use_saved_inputs=True, recorder=None):
    """
    Obtém entrada do usuário com suporte a múltiplas linhas
    
    Args:
        prompt_text (str): Texto do prompt
        multiline (bool): Se True, permite entrada de múltiplas linhas
        use_saved_inputs (bool): Se True, tenta usar entradas salvas no arquivo
        recorder (InteractionRecorder): Gravador de interações para buscar entradas salvas
        
    Returns:
        str: Entrada do usuário
    """
    # Se deve usar entradas salvas
    if use_saved_inputs and recorder:
        saved_input = recorder.get_user_input_for_prompt(prompt_text, None)
        if saved_input:
            print(f"{prompt_text}")
            print(f"[Usando resposta salva]: {saved_input[:50]}..." if len(str(saved_input)) > 50 else f"[Usando resposta salva]: {saved_input}")
            return saved_input
    
    # Se não encontrou entrada salva, pedir ao usuário
    print(f"{prompt_text}")
    
    if multiline:
        print("(Digite seu texto em múltiplas linhas. Para finalizar, digite CTRL+Z no Windows ou CTRL+D no Linux/Mac e pressione Enter)")
        sys.stdout.flush()  # Garantir que o prompt seja exibido
        
        lines = []
        try:
            while True:
                line = input()
                # Verificar comando de saída
                if line.lower() in ["sair", "exit", "fim", "end", "ok", "done", "pronto"]:
                    break
                lines.append(line)
        except EOFError:
            # CTRL+D foi pressionado
            pass
        except KeyboardInterrupt:
            print("\nOperação cancelada pelo usuário.")
            sys.exit(0)
        
        return "\n".join(lines)
    else:
        sys.stdout.flush()  # Garantir que o prompt seja exibido
        try:
            user_input = input().strip()
            return user_input
        except EOFError:
            print("Erro ao ler entrada. Usando valor padrão.")
            return "Valor padrão devido a erro de entrada"
        except KeyboardInterrupt:
            print("\nOperação cancelada pelo usuário.")
            sys.exit(0)

def generate_substitution_report(contract, doc_url, output_dir="tests_outputs"):
    """
    Gera um relatório detalhado das substituições de variáveis
    
    Args:
        contract: Objeto do contrato
        doc_url: URL ou caminho do documento gerado
        output_dir: Diretório onde salvar o relatório
    
    Returns:
        str: Caminho do arquivo de relatório gerado
    """
    try:
        # Criar nome de arquivo baseado na data/hora
        report_path = os.path.join(output_dir, f"substituicoes_{datetime.now().strftime('%Y%m%d%H%M%S')}.txt")
        
        # Garantir que o diretório existe
        os.makedirs(output_dir, exist_ok=True)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("=== RELATÓRIO DE SUBSTITUIÇÕES DE VARIÁVEIS ===\n\n")
            
            # Informações gerais do contrato
            f.write(f"Contrato ID: {contract.id}\n")
            f.write(f"Título: {contract.title}\n")
            f.write(f"Template: {contract.template.name}\n")
            f.write(f"Status: {contract.status}\n\n")
            
            # Analisar o template em busca de variáveis
            template_content = contract.template.content
            template_variables = re.findall(r'\[([A-Z_]+)\]', template_content)
            
            f.write(f"Total de variáveis no template: {len(template_variables)}\n")
            f.write("Variáveis encontradas no template:\n")
            for var in template_variables:
                f.write(f"- [{var}]\n")
            
            f.write("\n=== DADOS USADOS PARA SUBSTITUIÇÃO ===\n\n")
            
            # Mostrar dados do template
            f.write("Dados do Template:\n")
            for key, value in contract.template_data.items():
                f.write(f"- {key}: {value}\n")
            
            f.write("\n=== RESULTADO DAS SUBSTITUIÇÕES ===\n\n")
            f.write("Variável | Chave Correspondente | Valor Usado | Resultado\n")
            f.write("-" * 80 + "\n")
            
            # Analisar dados usando o mapeamento
            from contracts_app.services import MouProcessorService
            
            # Verificar se existem substituições já calculadas no template_data
            if '_substituicoes' in contract.template_data:
                f.write("\n=== SUBSTITUIÇÕES SALVAS NO CONTRATO ===\n\n")
                f.write("Variável | Valor Original | Valor Substituído | Fonte\n")
                f.write("-" * 80 + "\n")
                
                substituicoes = contract.template_data['_substituicoes']
                for var, data in substituicoes.items():
                    valor_original = data.get('valor_original', 'N/A')
                    valor_substituido = data.get('valor_substituido', 'N/A')
                    fonte = data.get('fonte', 'N/A')
                    f.write(f"{var} | {valor_original} | {valor_substituido} | {fonte}\n")
                    
                f.write("\n")
            
            # Extrair mapeamento de variáveis do MouProcessorService
            mapping = {}
            inverse_mapping = {}
            
            try:
                # Tentar obter o mapeamento por reflexão
                source = inspect.getsource(MouProcessorService.process_mou_template)
                mapping_section = re.search(r'mapping\s*=\s*\{([^}]+)\}', source, re.DOTALL)
                if mapping_section:
                    mapping_text = mapping_section.group(1)
                    pattern = r'"([^"]+)":\s*"([^"]+)"'
                    for match in re.finditer(pattern, mapping_text):
                        key, value = match.groups()
                        mapping[key] = value
                        if value not in inverse_mapping:
                            inverse_mapping[value] = []
                        inverse_mapping[value].append(key)
            except Exception as e:
                f.write(f"Erro ao extrair mapeamento: {str(e)}\n")
            
            # Para cada variável no template, verificar o resultado
            for var in template_variables:
                var_tag = f"[{var}]"
                keys = inverse_mapping.get(var_tag, [])
                
                # Verificar se alguma das chaves tem valor
                used_key = None
                used_value = None
                
                for key in keys:
                    if key in contract.template_data and contract.template_data[key]:
                        used_key = key
                        used_value = contract.template_data[key]
                        break
                
                # Casos especiais
                if var == "NOME_EMPRESA" and "parte2_nome" in contract.template_data:
                    used_key = "parte2_nome (caso especial)"
                    used_value = contract.template_data["parte2_nome"]
                elif var == "NOME_COMPLETO_PARTE_1" and "parte1_nome" in contract.template_data:
                    used_key = "parte1_nome (caso especial)"
                    used_value = contract.template_data["parte1_nome"]
                
                # Verificar o resultado
                result = "Substituído" if used_value else "Não substituído"
                
                f.write(f"[{var}] | {used_key or 'Nenhuma'} | {used_value or 'Nenhum'} | {result}\n")
            
            # Adicionar as informações das partes
            if hasattr(contract, 'parties') and contract.parties:
                f.write("\n=== DADOS DAS PARTES ===\n\n")
                f.write(json.dumps(contract.parties.parties_data, indent=2, ensure_ascii=False))
        
        print(f"\nRelatório detalhado de substituições gerado: {report_path}")
        return report_path
            
    except Exception as e:
        print(f"Erro ao gerar relatório de substituições: {str(e)}")
        return None

# Função principal interativa
def main():
    """
    Fluxo interativo de criação de MOU
    """
    print("\n=== SIMULADOR DE CRIAÇÃO DE MOU ===")
    print("Este script irá guiá-lo pelo processo de criação de um MOU, capturando suas entradas e as respostas da IA.")
    print("As interações serão gravadas para uso em testes futuros.\n")
    
    # Inicializar gravador de interações
    recorder = InteractionRecorder("tests_outputs/mou_interactions.txt")
    
    # Adicionar respostas fixas para perguntas cruciais
    if len(recorder.interactions) > 0:
        # Verificar se já existe resposta para o prazo do MOU
        prazo_mou_found = False
        prazo_conf_found = False
        parties_found = False
        
        for interaction in recorder.interactions:
            if interaction['type'] == 'user_input' and 'prazo do MOU' in interaction['prompt']:
                prazo_mou_found = True
            if interaction['type'] == 'user_input' and 'prazo de confidencialidade' in interaction['prompt']:
                prazo_conf_found = True
            if interaction['type'] == 'user_input' and 'Forneça as informações das partes' in interaction['prompt']:
                if isinstance(interaction['response'], dict) and 'part1' in interaction['response'] and 'part2' in interaction['response']:
                    parties_found = True
        
        # Adicionar respostas fixas se não existirem
        if not prazo_mou_found:
            recorder.record_user_input("Qual o prazo do MOU?", "12 meses")
            print("Adicionada resposta padrão para o prazo do MOU: 12 meses")
        
        if not prazo_conf_found:
            recorder.record_user_input("Qual o prazo de confidencialidade?", "24 meses")
            print("Adicionada resposta padrão para o prazo de confidencialidade: 24 meses")
        
        # Adicionar informações das partes
        if not parties_found:
            default_parties = {
                "part1": {
                    "name": "TechSolutions Ltda.",
                    "cnpj": "12.345.678/0001-90",
                    "address": "Rua Inovação Tecnológica, 1024, 10º andar, Bairro Novo Horizonte, São Paulo - SP",
                    "representatives": [
                        {
                            "name": "Thiago Moreira",
                            "role": "CEO"
                        }
                    ]
                },
                "part2": {
                    "name": "JurídTech Consultoria Jurídica S.A.",
                    "cnpj": "98.765.432/0001-21",
                    "address": "Avenida Jurisprudência, 505, Edifício Legal Tower, Salas 1001-1005, Rio de Janeiro - RJ",
                    "representatives": [
                        {
                            "name": "Mariana Costa",
                            "role": "CEO"
                        }
                    ]
                }
            }
            recorder.record_user_input("Forneça as informações das partes", default_parties)
            print("Adicionados dados padrão para as partes")
    
    # Definir se deve usar entradas salvas
    use_saved = input("Deseja usar as entradas salvas do arquivo de interações? (s/n): ").lower().startswith('s')
    
    # Inicializar IA
    ai_service = RecordingAIService(recorder, use_interactions_file=use_saved)
    
    # Criar usuário e template
    try:
        email = "user@example.com"
        username = email.split('@')[0]
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            user = User.objects.create_user(
                username=username,
                email=email,
                password="senha_teste",
                is_staff=True
            )
        
        # Template de MOU
        try:
            template = ContractTemplate.objects.get(name="Memorando de Entendimento (MOU)")
            # Atualizar o template para garantir que esteja usando o formato correto de variáveis
            if "{{" in template.content or "}}" in template.content:
                print("Atualizando o template para usar o formato correto de variáveis...")
                template.content = """# Memorando de Entendimento (MOU)

## Partes
1. **[NOME_COMPLETO_PARTE_1]**
   - CNPJ: [NÚMERO_CNPJ]
   - Endereço: [ENDEREÇO_COMPLETO]
   - Representante: [NOME_REPRESENTANTE]

2. **[NOME_EMPRESA]**
   - CNPJ: [NÚMERO_CNPJ]
   - Endereço: [ENDEREÇO_COMPLETO]
   - Representante: [NOME_REPRESENTANTE]

## Objeto
Desenvolvimento conjunto de uma plataforma de gestão financeira com IA

## Contextualização
As partes firmam o presente Memorando de Entendimento ("MOU") com o objetivo de estabelecer os princípios e condições básicas que nortearão a negociação e desenvolvimento de uma plataforma de gestão financeira utilizando inteligência artificial.

A plataforma terá como principais funcionalidades a automatização de análises de investimentos e a oferta de recomendações personalizadas aos usuários com base em dados de mercado e no perfil do investidor.

## Investimento e Participação
- Valor total do investimento inicial: R$ 1.500.000,00 (um milhão e quinhentos mil reais)
- Distribuição da participação:
  - InvestGroup: 60% (sessenta por cento)
  - TechCorp: 40% (quarenta por cento)

## Vigência
O presente MOU terá vigência de [PRAZO], podendo ser prorrogado mediante acordo escrito entre as partes.

## Confidencialidade
As partes se comprometem a manter confidencialidade sobre todas as informações compartilhadas durante a vigência deste MOU e por um período adicional de [PRAZO] após seu término.

## Governança
Será constituído um comitê gestor com [NÚMERO] representantes de cada empresa, que se reunirá [FREQUÊNCIA] para acompanhamento do projeto.

## Cronograma
O desenvolvimento do projeto seguirá o seguinte cronograma:
- Planejamento inicial: 30 dias
- Desenvolvimento de protótipo: 90 dias
- Lançamento de MVP (Minimum Viable Product): 180 dias
- Versão final da plataforma: 360 dias

## Critérios de Conclusão
O projeto será considerado concluído quando [CRITÉRIOS].

## Propriedade Intelectual
A propriedade intelectual desenvolvida no âmbito deste projeto será [DIVISÃO].

## Divulgação e Marketing
Qualquer divulgação sobre o projeto ou uso das marcas das partes deverá ser [REGRAS].

## Resolução de Disputas
Quaisquer controvérsias decorrentes deste instrumento serão resolvidas por meio de [MÉTODO DE RESOLUÇÃO DE DISPUTAS], a ser realizada na cidade de [LOCAL].

## Disposições Gerais
Este MOU não constitui uma sociedade, joint venture ou qualquer outra forma de associação legal entre as partes, tampouco cria obrigações vinculantes além daquelas expressamente aqui previstas.

## Assinaturas
Este memorando será assinado em [NÚMERO] vias de igual teor e forma.

Local: [LOCAL]
Data: [DATA]

___________________________
[NOME_REPRESENTANTE]
[CARGO]
[NOME_COMPLETO_PARTE_1]

___________________________
[NOME_REPRESENTANTE]
[CARGO]
[NOME_EMPRESA]

TESTEMUNHAS:

1. ___________________________
   Nome: [NOME_TESTEMUNHA_1]
   CPF: [CPF_TESTEMUNHA_1]

2. ___________________________
   Nome: [NOME_TESTEMUNHA_2]
   CPF: [CPF_TESTEMUNHA_2]
"""
                template.save()
                print("Template atualizado com sucesso!")
        except ContractTemplate.DoesNotExist:
            template = ContractTemplate.objects.create(
                name="Memorando de Entendimento (MOU)",
                description="Template para testes de Memorando de Entendimento",
                content="""# Memorando de Entendimento (MOU)

## Partes
1. **[NOME_COMPLETO_PARTE_1]**
   - CNPJ: [NÚMERO_CNPJ]
   - Endereço: [ENDEREÇO_COMPLETO]
   - Representante: [NOME_REPRESENTANTE]

2. **[NOME_EMPRESA]**
   - CNPJ: [NÚMERO_CNPJ]
   - Endereço: [ENDEREÇO_COMPLETO]
   - Representante: [NOME_REPRESENTANTE]

## Objeto
Desenvolvimento conjunto de uma plataforma de gestão financeira com IA

## Contextualização
As partes firmam o presente Memorando de Entendimento ("MOU") com o objetivo de estabelecer os princípios e condições básicas que nortearão a negociação e desenvolvimento de uma plataforma de gestão financeira utilizando inteligência artificial.

A plataforma terá como principais funcionalidades a automatização de análises de investimentos e a oferta de recomendações personalizadas aos usuários com base em dados de mercado e no perfil do investidor.

## Investimento e Participação
- Valor total do investimento inicial: R$ 1.500.000,00 (um milhão e quinhentos mil reais)
- Distribuição da participação:
  - InvestGroup: 60% (sessenta por cento)
  - TechCorp: 40% (quarenta por cento)

## Vigência
O presente MOU terá vigência de [PRAZO], podendo ser prorrogado mediante acordo escrito entre as partes.

## Confidencialidade
As partes se comprometem a manter confidencialidade sobre todas as informações compartilhadas durante a vigência deste MOU e por um período adicional de [PRAZO] após seu término.

## Governança
Será constituído um comitê gestor com [NÚMERO] representantes de cada empresa, que se reunirá [FREQUÊNCIA] para acompanhamento do projeto.

## Cronograma
O desenvolvimento do projeto seguirá o seguinte cronograma:
- Planejamento inicial: 30 dias
- Desenvolvimento de protótipo: 90 dias
- Lançamento de MVP (Minimum Viable Product): 180 dias
- Versão final da plataforma: 360 dias

## Critérios de Conclusão
O projeto será considerado concluído quando [CRITÉRIOS].

## Propriedade Intelectual
A propriedade intelectual desenvolvida no âmbito deste projeto será [DIVISÃO].

## Divulgação e Marketing
Qualquer divulgação sobre o projeto ou uso das marcas das partes deverá ser [REGRAS].

## Resolução de Disputas
Quaisquer controvérsias decorrentes deste instrumento serão resolvidas por meio de [MÉTODO DE RESOLUÇÃO DE DISPUTAS], a ser realizada na cidade de [LOCAL].

## Disposições Gerais
Este MOU não constitui uma sociedade, joint venture ou qualquer outra forma de associação legal entre as partes, tampouco cria obrigações vinculantes além daquelas expressamente aqui previstas.

## Assinaturas
Este memorando será assinado em [NÚMERO] vias de igual teor e forma.

Local: [LOCAL]
Data: [DATA]

___________________________
[NOME_REPRESENTANTE]
[CARGO]
[NOME_COMPLETO_PARTE_1]

___________________________
[NOME_REPRESENTANTE]
[CARGO]
[NOME_EMPRESA]

TESTEMUNHAS:

1. ___________________________
   Nome: [NOME_TESTEMUNHA_1]
   CPF: [CPF_TESTEMUNHA_1]

2. ___________________________
   Nome: [NOME_TESTEMUNHA_2]
   CPF: [CPF_TESTEMUNHA_2]
""",
                active=True,
                context_analysis_prompt="Analisar contexto para MOU",
                question_generation_prompt="Gerar perguntas para MOU",
                contract_generation_prompt="Gerar contrato de MOU",
                compliance_analysis_prompt="Analisar conformidade do MOU"
            )
        
        # Criar contrato
        contract = Contract.objects.create(
            title="Teste Interativo - MOU TechCorp e InvestGroup",
            creator=user,
            template=template,
            status='draft',
            template_data={}
        )
        print(f"Contrato criado com ID: {contract.id}")
        
        # 1. Obter contexto
        print("\n=== ETAPA 1: CONTEXTO DA NEGOCIAÇÃO ===")
        transcript = get_user_input("Por favor, descreva o contexto da negociação para o MOU:", multiline=True, use_saved_inputs=use_saved, recorder=recorder)
        recorder.record_user_input("Por favor, descreva o contexto da negociação para o MOU:", transcript)
        
        additional_info = get_user_input("\nInformações adicionais que possam ser relevantes:", multiline=True, use_saved_inputs=use_saved, recorder=recorder)
        recorder.record_user_input("Informações adicionais que possam ser relevantes:", additional_info)
        
        # Criar o objeto de contexto
        context = ContractContext.objects.create(
            contract=contract,
            transcript=transcript,
            additional_info=additional_info
        )
        
        # Analisar o contexto com a IA
        print("\nAnalisando o contexto...")
        extracted_data = ai_service.analyze_context(transcript, additional_info)
        context.extracted_data = extracted_data
        context.save()
        
        print("\nDados extraídos do contexto:")
        print(json.dumps(extracted_data, indent=2, ensure_ascii=False))
        
        # 2. Perguntas e respostas
        print("\n=== ETAPA 2: QUESTIONÁRIO ===")
        questions = ai_service.generate_questions(extracted_data)
        
        answers = {}
        for question in questions:
            question_id = question['id']
            question_text = question['question']
            
            # Perguntas que podem precisar de resposta multilinhas
            multiline_ids = ['criterios_conclusao', 'propriedade_intelectual', 'divulgacao_marketing']
            needs_multiline = question_id in multiline_ids
            
            if use_saved:
                # Tentar obter resposta específica pelo ID da pergunta
                answer = recorder.get_response_by_id(question_id, None)
                if answer is None:
                    # Se não encontrou por ID, tentar pelo texto da pergunta
                    answer = get_user_input(f"\n{question_text}", multiline=needs_multiline, use_saved_inputs=use_saved, recorder=recorder)
            else:
                answer = get_user_input(f"\n{question_text}", multiline=needs_multiline, use_saved_inputs=use_saved, recorder=recorder)
            
            recorder.record_user_input(question_text, answer)
            answers[question_id] = answer
        
        # Atualizar dados do template com as respostas
        contract.template_data.update(answers)
        contract.save()
        
        # 3. Informações das partes
        print("\n=== ETAPA 3: INFORMAÇÕES DAS PARTES ===")
        
        # Tentar obter dados das partes do arquivo de interações
        parties_data = None
        if use_saved:
            parties_data = recorder.get_parties_data()
        
        if parties_data:
            # Usar os dados do arquivo
            print("Usando dados das partes do arquivo de interações")
            
            # Extrair informações da parte 1
            part1 = parties_data.get('part1', {})
            parte1_nome = part1.get('name', '')
            parte1_cnpj = part1.get('cnpj', '')
            parte1_endereco = part1.get('address', '')
            parte1_rep = part1.get('representatives', [{}])[0]
            parte1_rep_nome = parte1_rep.get('name', '')
            parte1_rep_cargo = parte1_rep.get('role', '')
            
            # Extrair informações da parte 2
            part2 = parties_data.get('part2', {})
            parte2_nome = part2.get('name', '')
            parte2_cnpj = part2.get('cnpj', '')
            parte2_endereco = part2.get('address', '')
            parte2_rep = part2.get('representatives', [{}])[0]
            parte2_rep_nome = parte2_rep.get('name', '')
            parte2_rep_cargo = parte2_rep.get('role', '')
            
            # Exibir os dados carregados para verificação
            print(f"Parte 1: {parte1_nome}")
            print(f"Parte 2: {parte2_nome}")
        else:
            # Solicitar informações ao usuário
            print("Dados da Parte 1 (empresa/pessoa):")
            parte1_nome = get_user_input("Nome: ", use_saved_inputs=use_saved, recorder=recorder)
            parte1_cnpj = get_user_input("CNPJ/CPF: ", use_saved_inputs=use_saved, recorder=recorder)
            parte1_endereco = get_user_input("Endereço: ", multiline=True, use_saved_inputs=use_saved, recorder=recorder)
            parte1_rep_nome = get_user_input("Nome do representante: ", use_saved_inputs=use_saved, recorder=recorder)
            parte1_rep_cargo = get_user_input("Cargo do representante: ", use_saved_inputs=use_saved, recorder=recorder)
            
            print("\nDados da Parte 2 (empresa/pessoa):")
            parte2_nome = get_user_input("Nome: ", use_saved_inputs=use_saved, recorder=recorder)
            parte2_cnpj = get_user_input("CNPJ/CPF: ", use_saved_inputs=use_saved, recorder=recorder)
            parte2_endereco = get_user_input("Endereço: ", multiline=True, use_saved_inputs=use_saved, recorder=recorder)
            parte2_rep_nome = get_user_input("Nome do representante: ", use_saved_inputs=use_saved, recorder=recorder)
            parte2_rep_cargo = get_user_input("Cargo do representante: ", use_saved_inputs=use_saved, recorder=recorder)
        
        parties_data = {
            "part1": {
                "name": parte1_nome,
                "cnpj": parte1_cnpj,
                "address": parte1_endereco,
                "representatives": [
                    {
                        "name": parte1_rep_nome,
                        "role": parte1_rep_cargo
                    }
                ]
            },
            "part2": {
                "name": parte2_nome,
                "cnpj": parte2_cnpj,
                "address": parte2_endereco,
                "representatives": [
                    {
                        "name": parte2_rep_nome,
                        "role": parte2_rep_cargo
                    }
                ]
            }
        }
        
        # Registrar dados das partes
        recorder.record_user_input("Forneça as informações das partes", parties_data)
        
        # Criar objeto de partes
        parties = ContractParties.objects.create(
            contract=contract,
            parties_data=parties_data,
            is_complete=True
        )
        
        # Adicionar dados adicionais ao template do contrato
        contract.template_data.update({
            "parte1_nome": parte1_nome,
            "parte1_cnpj": parte1_cnpj,
            "parte1_endereco": parte1_endereco,
            "parte1_rep_nome": parte1_rep_nome,
            "parte1_rep_cargo": parte1_rep_cargo,
            "parte2_nome": parte2_nome,
            "parte2_cnpj": parte2_cnpj,
            "parte2_endereco": parte2_endereco,
            "parte2_rep_nome": parte2_rep_nome,
            "parte2_rep_cargo": parte2_rep_cargo,
            "local_assinatura": "São Paulo/SP",
            "data_assinatura": datetime.now().strftime("%d/%m/%Y"),
            "testemunha1_nome": "Ana Pereira",
            "testemunha1_cpf": "111.222.333-44",
            "testemunha2_nome": "Roberto Santos",
            "testemunha2_cpf": "555.666.777-88"
        })
        
        # Verificar quais chaves do mapping de MouProcessorService estão faltando
        try:
            from contracts_app.services import MouProcessorService
            
            # Obter mapeamento de variáveis
            mapping = {}
            for attr_name in dir(MouProcessorService):
                if attr_name == 'process_mou_template':
                    method = getattr(MouProcessorService, attr_name)
                    if hasattr(method, '__code__'):
                        code = method.__code__
                        source = inspect.getsource(method)
                        mapping_match = re.search(r'mapping\s*=\s*\{([^}]+)\}', source, re.DOTALL)
                        if mapping_match:
                            mapping_str = mapping_match.group(1)
                            print(f"Encontrado mapeamento de variáveis no método process_mou_template")
                            
                            # Extrair todos os pares chave-valor
                            pattern = r'"([^"]+)":\s*"([^"]+)"'
                            for match in re.finditer(pattern, mapping_str):
                                key, value = match.groups()
                                mapping[key] = value
            
            # Adicionar valores para variáveis cruciais que possam estar faltando
            key_values = {
                "prazo_mou": answers.get("prazo_mou", "12 meses"),
                "prazo_confidencialidade": answers.get("prazo_confidencialidade", "24 meses"),
                "metodo_resolucao_disputas": answers.get("metodo_resolucao_disputas", "arbitragem"),
                "local_resolucao_disputas": answers.get("local_resolucao_disputas", "São Paulo/SP"),
                "comite_gestor": answers.get("comite_gestor", "3 representantes de cada empresa"),
                "reunioes_comite": answers.get("reunioes_comite", "quinzenalmente"),
                "criterios_conclusao": answers.get("criterios_conclusao", "a plataforma estiver operacional com todas as funcionalidades"),
                "propriedade_intelectual": answers.get("propriedade_intelectual", "compartilhada igualmente entre as partes"),
                "divulgacao_marketing": answers.get("divulgacao_marketing", "previamente aprovada por escrito por ambas as partes"),
                "numero_vias": answers.get("numero_vias", "3 (três)"),
            }
            
            for key, value in key_values.items():
                if key not in contract.template_data or not contract.template_data[key]:
                    contract.template_data[key] = value
                    print(f"Adicionando valor padrão para '{key}': {value}")
        except Exception as e:
            print(f"Erro ao verificar variáveis faltantes: {str(e)}")
            
        contract.save()
        
        # 4. Gerar contrato
        print("\n=== ETAPA 4: GERAÇÃO DO CONTRATO ===")
        print("Gerando documento do contrato...")
        
        # Atualizar status para processamento
        contract.status = 'processing'
        contract.save()
        
        # Configurar caso de uso
        mock_app_config = MagicMock()
        mock_app_config.get_pdf_service.return_value = MockPDFService()
        
        # Gerar documento
        use_case = ContractCreationUseCase(
            ai_service=ai_service,
            docs_service=LocalFileDocsService()
        )
        
        # Gerar documento
        result = use_case.generate_contract_document(contract.id)
        
        if not result.get('error', False):
            print("Documento gerado com sucesso!")
            doc_id = result.get('google_doc_id')
            doc_url = result.get('document_url')
            
            print(f"ID do documento: {doc_id}")
            print(f"Caminho do arquivo: {doc_url}")
            
            # Gerar relatório de substituições
            generate_substitution_report(contract, doc_url)
            
            # Atualizar contrato
            contract.google_doc_id = doc_id
            contract.status = 'completed'
            contract.save()
            
            # 5. Análise de conformidade
            print("\n=== ETAPA 5: ANÁLISE DE CONFORMIDADE ===")
            compliance_issues = ai_service.analyze_compliance("Texto do contrato gerado")
            
            print("Análise de conformidade concluída:")
            for issue in compliance_issues:
                severity = issue.get('severity', 'info')
                if severity == 'high':
                    severity_text = "CRÍTICO"
                elif severity == 'medium':
                    severity_text = "ALERTA"
                elif severity == 'low':
                    severity_text = "SUGESTÃO"
                else:
                    severity_text = "INFO"
                
                print(f"[{severity_text}] {issue.get('text')}")
            
            print("\nProcesso de criação de MOU concluído com sucesso!")
        else:
            print(f"Erro ao gerar documento: {result.get('error_message')}")
        
        print(f"\nInterações gravadas em: {recorder.interaction_file}")
        
    except Exception as e:
        import traceback
        print(f"Erro durante o processo: {str(e)}")
        traceback.print_exc()

# Executar se o script for executado diretamente
if __name__ == "__main__":
    main() 