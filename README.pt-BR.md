# Advogado AI - Sistema de Geração de Contratos com IA

Um sistema inteligente para auxiliar advogados na criação, análise e gestão de contratos, usando modelos de linguagem avançados como Claude e GPT.

## ✨ Funcionalidades

- **Geração de Contratos**: Crie contratos personalizados a partir de templates e questionários inteligentes
- **Processamento de Contexto**: Extração automática de informações relevantes de textos e documentos
- **Análise de Conformidade**: Verificação automática de problemas, inconsistências e riscos em contratos
- **Integração com Google Docs**: Geração e compartilhamento de documentos diretamente no Google Docs
- **Templates Pré-definidos**: Templates prontos para MOUs e outros tipos de documentos jurídicos

## 🚀 Começando

### Pré-requisitos

- Python 3.8 ou superior
- Ambiente virtual Python
- Acesso às APIs:
  - OpenAI ou Anthropic (Claude)
  - Google Docs API

### Instalação

1. Clone o repositório:
   ```bash
   git clone https://github.com/seu-usuario/advogado_ai.git
   cd advogado_ai
   ```

2. Crie e ative um ambiente virtual:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # No Windows: .venv\Scripts\activate
   ```

3. Execute o script de configuração do ambiente:
   ```bash
   python setup_environment.py
   ```

4. Configure as variáveis de ambiente:
   ```bash
   export OPENAI_API_KEY='sua-chave-api-aqui'
   export ANTHROPIC_API_KEY='sua-chave-api-aqui'  # Se estiver usando Claude
   export OPENAI_MODEL='claude-3-7-sonnet-20250219'  # Para usar o Claude
   ```

5. Configure as credenciais do Google:
   - Substitua o arquivo `google_credentials.json` por suas credenciais reais

6. Execute o servidor de desenvolvimento:
   ```bash
   python manage.py runserver
   ```

7. Acesse a aplicação em: http://127.0.0.1:8000/

## 📋 Uso do Template de MOU

O sistema inclui um template pré-configurado para Memorando de Entendimento (MOU) para pré-constituição de sociedade. Para utilizá-lo:

1. Execute o script de configuração do template MOU (incluído no setup_environment.py):
   ```bash
   python setup_mou_template.py
   ```

2. Na aplicação web, crie um novo contrato e selecione o template "Memorando de Entendimento (MOU)"

3. Complete o questionário com as informações das partes envolvidas, prazos e demais detalhes

4. O sistema processará automaticamente as informações e gerará o documento final no Google Docs

## 🧩 Estrutura do Projeto

```
advogado_ai/
├── contracts_app/           # Aplicação principal de contratos
├── ai_integration_app/      # Integração com APIs de IA (OpenAI/Claude)
├── docs_integration_app/    # Integração com Google Docs
├── users_app/               # Gerenciamento de usuários
├── templates/               # Templates HTML
├── static/                  # Arquivos estáticos (CSS, JS)
├── django_project/          # Configuração do projeto Django
├── create_mou_template.py   # Script para criação do template de MOU
├── create_mou_questions.py  # Script para definição das perguntas do MOU
├── setup_mou_template.py    # Script para configuração completa do MOU
└── setup_environment.py     # Script de configuração do ambiente
```

## 🔧 Configuração Avançada

### Modelos de IA

O sistema suporta dois modelos principais de IA:

1. **OpenAI GPT-4**:
   ```python
   export OPENAI_API_KEY='sua-chave-api-aqui'
   export OPENAI_MODEL='gpt-4'
   ```

2. **Anthropic Claude 3.7 Sonnet**:
   ```python
   export ANTHROPIC_API_KEY='sua-chave-api-aqui'
   export OPENAI_MODEL='claude-3-7-sonnet-20250219'
   ```

### Personalizando Templates

Para adicionar novos templates:
1. Crie um script similar ao `create_mou_template.py`
2. Defina o conteúdo do template e as perguntas necessárias
3. Adicione ao banco de dados usando a classe `ContractTemplate`

## 📄 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo LICENSE para detalhes.

## 🙏 Agradecimentos

- Equipe de desenvolvimento
- Claude e GPT pela assistência na codificação
- Especialistas jurídicos pela validação do conteúdo 