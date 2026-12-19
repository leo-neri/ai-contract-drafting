#!/usr/bin/env python
import os
import sys
import subprocess
import json

print("===== Configurando Ambiente para Advogado AI =====")

# Verificar ambiente virtual
try:
    if 'VIRTUAL_ENV' not in os.environ:
        print("Ambiente virtual não ativado. Por favor, ative o ambiente virtual antes de executar este script.")
        print("Exemplo: source ../.venv/bin/activate")
        sys.exit(1)
except Exception as e:
    print(f"Erro ao verificar ambiente virtual: {e}")
    sys.exit(1)

# Verificar dependências
required_packages = ['django', 'djangorestframework', 'openai', 'anthropic', 'google-auth', 'google-api-python-client']
missing_packages = []

print("\n>> Verificando dependências...")
try:
    import pkg_resources
    installed_packages = {pkg.key for pkg in pkg_resources.working_set}
    missing_packages = [pkg for pkg in required_packages if pkg.lower() not in installed_packages]
except Exception as e:
    print(f"Erro ao verificar pacotes instalados: {e}")
    sys.exit(1)

# Instalar pacotes faltantes
if missing_packages:
    print(f"Instalando pacotes faltantes: {', '.join(missing_packages)}")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install'] + missing_packages, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Erro ao instalar pacotes: {e}")
        sys.exit(1)
else:
    print("Todas as dependências estão instaladas.")

# Verificar/criar configurações
settings_file = os.path.join(os.path.dirname(__file__), 'django_project', 'settings.py')
print("\n>> Verificando configurações em settings.py...")

settings_added = False
with open(settings_file, 'r') as f:
    settings_content = f.read()

# Verificar configurações para API keys
if "OPENAI_API_KEY" not in settings_content:
    print("Adicionando configuração para OPENAI_API_KEY")
    with open(settings_file, 'a') as f:
        f.write("\n# API Keys para serviços externos\n")
        f.write("OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', 'sua-chave-api-aqui')\n")
        f.write("ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', 'sua-chave-api-aqui')\n")
        f.write("OPENAI_MODEL = os.environ.get('OPENAI_MODEL', 'claude-3-7-sonnet-20250219')\n")
    settings_added = True

# Configuração para Google Docs
if "GOOGLE_CREDENTIALS_PATH" not in settings_content:
    print("Adicionando configuração para Google Docs")
    google_creds_path = os.path.join(os.path.dirname(__file__), 'google_credentials.json')
    with open(settings_file, 'a') as f:
        f.write("\n# Configuração para Google Docs\n")
        f.write(f"GOOGLE_CREDENTIALS_PATH = os.environ.get('GOOGLE_CREDENTIALS_PATH', '{google_creds_path}')\n")
    settings_added = True

if settings_added:
    print("Configurações adicionadas a settings.py")
else:
    print("As configurações necessárias já existem em settings.py")

# Criar um exemplo de credenciais do Google (apenas para desenvolvimento)
if not os.path.exists(google_creds_path):
    print("\n>> Criando arquivo de exemplo para credenciais do Google...")
    example_creds = {
        "type": "service_account",
        "project_id": "seu-projeto-id",
        "private_key_id": "chave-privada-id",
        "private_key": "-----BEGIN PRIVATE KEY-----\nsua-chave-privada-aqui\n-----END PRIVATE KEY-----\n",
        "client_email": "seu-servico@seu-projeto.iam.gserviceaccount.com",
        "client_id": "seu-client-id",
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/seu-servico%40seu-projeto.iam.gserviceaccount.com"
    }
    
    with open(google_creds_path, 'w') as f:
        json.dump(example_creds, f, indent=2)
    
    print(f"Arquivo de exemplo criado em {google_creds_path}")
    print("ATENÇÃO: Substitua este arquivo com suas credenciais reais do Google antes de usar.")
else:
    print(f"Arquivo de credenciais do Google já existe em {google_creds_path}")

# Executar migrações
print("\n>> Executando migrações do banco de dados...")
try:
    subprocess.run([sys.executable, 'manage.py', 'makemigrations'], check=True)
    subprocess.run([sys.executable, 'manage.py', 'migrate'], check=True)
except subprocess.CalledProcessError as e:
    print(f"Erro ao executar migrações: {e}")
    sys.exit(1)

# Configurar o template de MOU
print("\n>> Configurando template de MOU...")
try:
    setup_mou_script = os.path.join(os.path.dirname(__file__), 'setup_mou_template.py')
    subprocess.run([sys.executable, setup_mou_script], check=True)
except subprocess.CalledProcessError as e:
    print(f"Erro ao configurar template de MOU: {e}")

print("\n===== Configuração de ambiente concluída! =====")
print("""
Para executar o servidor de desenvolvimento:
1. Certifique-se de que as chaves de API estão configuradas:
   - Para OpenAI: export OPENAI_API_KEY='sua-chave-api-aqui'
   - Para Anthropic: export ANTHROPIC_API_KEY='sua-chave-api-aqui'
   - Para selecionar o modelo: export OPENAI_MODEL='claude-3-7-sonnet-20250219'
   
2. Inicie o servidor com: python manage.py runserver

3. Acesse a aplicação em: http://127.0.0.1:8000/
""") 