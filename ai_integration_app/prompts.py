"""
Prompts específicos para diferentes tipos de contratos.
Cada tipo de contrato tem seus próprios prompts para:
1. Análise de Contexto
2. Geração de Perguntas
3. Geração de Contrato
4. Análise de Conformidade
"""

# Dicionário de prompts organizados por tipo de contrato
CONTRACT_PROMPTS = {
    # Prompts para Contrato de Opção de Compra de Quotas
    'opcao_compra_quotas': {
        'context_analysis': """
Você é um especialista em contratos de Opção de Compra de Quotas. Analise a transcrição e as informações adicionais abaixo e extraia todos os dados relevantes para a criação de um contrato deste tipo.

TRANSCRIÇÃO:
{transcript}

INFORMAÇÕES ADICIONAIS:
{additional_info}

Retorne um JSON com todos os dados relevantes que você conseguir identificar, incluindo (se disponível):
- company_name: Nome da empresa
- company_address: Endereço da empresa
- company_cnpj: CNPJ da empresa
- representatives: Lista de representantes com nome e cargo
- quote_value: Valor das quotas
- total_quotes: Número total de quotas
- option_period: Período da opção em meses
- outros campos relevantes que você identificar

Exemplo do formato esperado:
```json
{{
  "company_name": "Nome da Empresa",
  "company_address": "Endereço Completo",
  "company_cnpj": "12.345.678/0001-90",
  "representatives": [
    {{"name": "Nome Completo", "role": "Cargo"}}
  ],
  "quote_value": "100000",
  "total_quotes": "1000",
  "option_period": "12"
}}
```
""",

        'question_generation': """
Com base nas informações abaixo sobre um contrato de Opção de Compra de Quotas, gere perguntas para coletar dados essenciais que estão faltando ou precisam ser confirmados.

CONTEXTO ATUAL:
{context}

Gere uma lista de perguntas específicas e diretas para completar as informações necessárias para o contrato. Não faça perguntas sobre informações que já estão claramente fornecidas no contexto.

Retorne um array JSON de objetos com as chaves "question" (a pergunta) e "field" (o campo ao qual a resposta se refere).

Exemplo do formato esperado:
```json
[
  {{
    "question": "Qual é o nome completo da empresa?",
    "field": "company_name"
  }},
  {{
    "question": "Qual é o valor de cada quota?",
    "field": "quote_value"
  }}
]
```
""",

        'contract_generation': """
Você é um advogado especializado na redação de contratos de Opção de Compra de Quotas. Usando o template abaixo e os dados fornecidos, crie um contrato completo e bem formatado.

TEMPLATE:
{template}

DADOS:
{data}

Substitua todos os placeholders entre colchetes (ex: [company_name]) pelos dados correspondentes fornecidos. Mantenha a formatação estruturada com títulos claros para as cláusulas. Use "CLÁUSULA PRIMEIRA", "CLÁUSULA SEGUNDA", etc.

Certifique-se de que o documento esteja profissionalmente formatado e pronto para ser assinado. Não inclua comentários, notas ou explicações no texto final - apenas o conteúdo do contrato.
""",

        'compliance_analysis': """
Analise o contrato de Opção de Compra de Quotas abaixo e identifique possíveis problemas, ambiguidades, contradições, ou cláusulas faltantes. Verifique se o contrato está em conformidade com as melhores práticas jurídicas.

CONTRATO:
{contract}

Forneça uma análise detalhada em formato JSON listando todos os problemas encontrados, onde cada item deve conter:
- section: A seção ou cláusula do contrato onde o problema foi encontrado
- issue_type: O tipo de problema (missing, ambiguity, contradiction, risk)
- description: Descrição detalhada do problema
- suggestion: Sugestão concreta para resolver o problema

Exemplo do formato esperado:
```json
[
  {{
    "section": "CLÁUSULA TERCEIRA - Prazo",
    "issue_type": "ambiguity",
    "description": "O prazo para exercício da opção não está claramente definido",
    "suggestion": "Especificar uma data exata ou um período preciso para o exercício da opção"
  }},
  {{
    "section": "CLÁUSULA QUINTA - Pagamento",
    "issue_type": "missing",
    "description": "Não há menção sobre a forma de pagamento para exercício da opção",
    "suggestion": "Adicionar detalhes sobre métodos de pagamento aceitos e prazos"
  }}
]
```
"""
    },
    
    # Prompts para Memorando de Entendimento (MOU)
    'memorando_entendimento': {
        'context_analysis': """
Você é um especialista em Memorandos de Entendimento (MOU). Analise a transcrição e as informações adicionais abaixo e extraia todos os dados relevantes para a criação de um MOU.

TRANSCRIÇÃO:
{transcript}

INFORMAÇÕES ADICIONAIS:
{additional_info}

Retorne um JSON com todos os dados relevantes que você conseguir identificar, incluindo (se disponível):
- parties: Lista com nomes das partes envolvidas
- party_representatives: Lista de representantes com nome, cargo e a parte que representam
- project_name: Nome do projeto ou iniciativa
- project_description: Descrição detalhada do projeto
- objectives: Objetivos principais do memorando
- duration: Duração prevista da colaboração
- confidentiality: Informações sobre confidencialidade
- termination_conditions: Condições para término do acordo
- outros campos relevantes que você identificar

Exemplo do formato esperado:
```json
{{
  "parties": ["Empresa A Ltda.", "Organização B S.A."],
  "party_representatives": [
    {{"name": "Nome do Representante 1", "role": "Diretor", "party": "Empresa A Ltda."}},
    {{"name": "Nome do Representante 2", "role": "CEO", "party": "Organização B S.A."}}
  ],
  "project_name": "Projeto de Colaboração Tecnológica",
  "project_description": "Desenvolvimento conjunto de uma plataforma de análise de dados",
  "objectives": ["Compartilhar tecnologias", "Criar produto inovador", "Expandir mercado"],
  "duration": "12 meses",
  "confidentiality": "Todas as informações trocadas durante o projeto são confidenciais por 3 anos",
  "termination_conditions": "Aviso prévio de 30 dias por qualquer das partes"
}}
```
""",

        'question_generation': """
Com base nas informações abaixo sobre um Memorando de Entendimento (MOU), gere perguntas para coletar dados essenciais que estão faltando ou precisam ser confirmados.

CONTEXTO ATUAL:
{context}

Gere uma lista de perguntas específicas e diretas para completar as informações necessárias para o memorando. Não faça perguntas sobre informações que já estão claramente fornecidas no contexto.

Retorne um array JSON de objetos com as chaves "question" (a pergunta) e "field" (o campo ao qual a resposta se refere).

Exemplo do formato esperado:
```json
[
  {{
    "question": "Quais são os nomes completos das organizações envolvidas neste memorando?",
    "field": "parties"
  }},
  {{
    "question": "Qual é o prazo de duração previsto para este acordo de colaboração?",
    "field": "duration"
  }},
  {{
    "question": "Quais são os principais objetivos que este memorando pretende alcançar?",
    "field": "objectives"
  }}
]
```
""",

        'contract_generation': """
Você é um advogado especializado na redação de Memorandos de Entendimento (MOU). Usando o template abaixo e os dados fornecidos, crie um memorando completo e bem formatado.

TEMPLATE:
{template}

DADOS:
{data}

Substitua todos os placeholders entre colchetes (ex: [parties]) pelos dados correspondentes fornecidos. Mantenha a formatação estruturada com títulos claros para os itens. Use "CONSIDERANDO", "RESOLVEM", e numere claramente as cláusulas.

Certifique-se de que o documento:
- Tenha linguagem clara e não-vinculativa (típica de um MOU)
- Detalhe claramente as intenções das partes
- Especifique o que não constitui obrigação legal
- Estabeleça as condições de confidencialidade
- Defina o prazo e as condições de término
- Seja profissionalmente formatado e pronto para ser assinado

Não inclua comentários, notas ou explicações no texto final - apenas o conteúdo do memorando.
""",

        'compliance_analysis': """
Analise o Memorando de Entendimento (MOU) abaixo e identifique possíveis problemas, ambiguidades, contradições, ou itens faltantes. Verifique se o memorando está em conformidade com as melhores práticas jurídicas.

MEMORANDO:
{contract}

Forneça uma análise detalhada em formato JSON listando todos os problemas encontrados, onde cada item deve conter:
- section: A seção ou item do memorando onde o problema foi encontrado
- issue_type: O tipo de problema (missing, ambiguity, contradiction, risk, legality)
- description: Descrição detalhada do problema
- suggestion: Sugestão concreta para resolver o problema

Preste especial atenção a:
- Clareza sobre a natureza não-vinculativa do documento
- Ambiguidades que possam criar expectativas legais não intencionais
- Proteção adequada de informações confidenciais
- Mecanismos claros de término do acordo
- Linguagem que possa inadvertidamente criar obrigações contratuais

Exemplo do formato esperado:
```json
[
  {{
    "section": "Item 3 - Confidencialidade",
    "issue_type": "ambiguity",
    "description": "A duração da obrigação de confidencialidade não está claramente definida",
    "suggestion": "Especificar o período exato durante o qual as informações devem permanecer confidenciais após o término do memorando"
  }},
  {{
    "section": "Item 5 - Objetivos",
    "issue_type": "risk",
    "description": "Os objetivos estão descritos de forma que parecem criar obrigações vinculantes",
    "suggestion": "Reformular usando termos como 'as partes pretendem' ou 'as partes consideram' em vez de 'as partes deverão'"
  }}
]
```
"""
    }
}

# Constantes para acessar os prompts (para retrocompatibilidade)
CONTEXT_ANALYSIS_PROMPT = CONTRACT_PROMPTS['opcao_compra_quotas']['context_analysis']
QUESTION_GENERATION_PROMPT = CONTRACT_PROMPTS['opcao_compra_quotas']['question_generation']
CONTRACT_GENERATION_PROMPT = CONTRACT_PROMPTS['opcao_compra_quotas']['contract_generation']
COMPLIANCE_ANALYSIS_PROMPT = CONTRACT_PROMPTS['opcao_compra_quotas']['compliance_analysis'] 