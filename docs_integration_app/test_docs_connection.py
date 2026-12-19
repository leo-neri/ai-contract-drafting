#!/usr/bin/env python
"""
Script para testar a conexão com o Google Docs.
Versão adaptada para testes locais sem depender da API do Google.
Para usar, execute: python docs_integration_app/test_docs_connection.py
"""

import os
import sys
import logging
import traceback
from pathlib import Path
import argparse
import shutil
from datetime import datetime

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configurar o ambiente do Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'django_project.settings')

# Adicionar o diretório do projeto ao PATH
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

# Configurar o Django
import django
django.setup()

# Importações para o serviço local
from docs_integration_app.interfaces import GoogleDocsServiceInterface

# Tentar importar reportlab para geração de PDFs reais
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    REPORTLAB_AVAILABLE = True
    logger.info("Biblioteca reportlab encontrada. PDFs serão gerados com formatação completa.")
except ImportError:
    REPORTLAB_AVAILABLE = False
    logger.warning("Biblioteca reportlab não encontrada. Será usado um PDF simples.")

# Implementação de um serviço local para testes
class LocalTestingDocsService(GoogleDocsServiceInterface):
    """Serviço que simula a integração com Google Docs armazenando documentos localmente"""
    
    def __init__(self):
        # Criar diretório de saída se não existir
        self.output_dir = Path("tests_outputs")
        self.output_dir.mkdir(exist_ok=True)
        logger.info(f"Inicializando serviço local de documentos na pasta: {self.output_dir}")
    
    def create_document(self, title, content, user_email=None, public_access=False):
        """Cria um documento localmente"""
        try:
            # Gerar um ID único para o documento
            file_id = f"test_doc_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            file_path = self.output_dir / f"{file_id}.txt"
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"TÍTULO: {title}\n\n")
                f.write(content)
            
            logger.info(f"Documento criado com sucesso: {file_path}")
            
            # Se há email do usuário, criar arquivo de compartilhamento
            if user_email:
                self._create_share_file(file_id, user_email)
                
            return file_id
        except Exception as e:
            logger.error(f"Erro ao criar documento: {str(e)}")
            return None
    
    def update_document(self, doc_id, content):
        """Atualiza um documento existente"""
        try:
            file_path = self.output_dir / f"{doc_id}.txt"
            
            if not file_path.exists():
                logger.error(f"Documento não encontrado: {file_path}")
                return False
            
            with open(file_path, 'a', encoding='utf-8') as f:
                f.write("\n\n----- ATUALIZAÇÃO -----\n\n")
                f.write(content)
            
            logger.info(f"Documento atualizado com sucesso: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Erro ao atualizar documento: {str(e)}")
            return False
    
    def share_document(self, doc_id, user_email):
        """Simula o compartilhamento de um documento"""
        return self._create_share_file(doc_id, user_email)
    
    def _create_share_file(self, doc_id, user_email):
        """Cria um arquivo de compartilhamento"""
        try:
            share_path = self.output_dir / f"{doc_id}_shared.txt"
            
            with open(share_path, 'a', encoding='utf-8') as f:
                f.write(f"Documento {doc_id} compartilhado com {user_email} em {datetime.now()}\n")
            
            logger.info(f"Registro de compartilhamento criado: {share_path}")
            return True
        except Exception as e:
            logger.error(f"Erro ao criar registro de compartilhamento: {str(e)}")
            return False
    
    def get_document_content(self, doc_id):
        """Obtém o conteúdo de um documento"""
        try:
            file_path = self.output_dir / f"{doc_id}.txt"
            
            if not file_path.exists():
                logger.error(f"Documento não encontrado: {file_path}")
                return ""
            
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            logger.info(f"Conteúdo do documento obtido: {file_path}")
            return content
        except Exception as e:
            logger.error(f"Erro ao obter conteúdo do documento: {str(e)}")
            return ""
    
    def format_document(self, doc_id, formatting_instructions):
        """Simula a formatação de um documento"""
        try:
            file_path = self.output_dir / f"{doc_id}_formatting.txt"
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"Instruções de formatação para {doc_id}:\n")
                for key, value in formatting_instructions.items():
                    f.write(f"{key}: {value}\n")
            
            logger.info(f"Instruções de formatação registradas: {file_path}")
            return True
        except Exception as e:
            logger.error(f"Erro ao registrar instruções de formatação: {str(e)}")
            return False
    
    def upload_pdf(self, pdf_path, title, user_email=None, public_access=False):
        """Copia um arquivo PDF para a pasta de saída"""
        try:
            # Verificar se o arquivo existe
            if not os.path.exists(pdf_path):
                logger.error(f"Arquivo PDF não encontrado: {pdf_path}")
                return None
            
            # Gerar um ID único para o documento
            file_id = f"test_pdf_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            dest_path = self.output_dir / f"{file_id}.pdf"
            
            # Copiar o arquivo usando shutil.copy2 que preserva metadados
            shutil.copy2(pdf_path, dest_path)
            
            logger.info(f"PDF copiado com sucesso: {dest_path}")
            
            # Se há email do usuário, criar arquivo de compartilhamento
            if user_email:
                self._create_share_file(file_id, user_email)
                
            return file_id
        except Exception as e:
            logger.error(f"Erro ao copiar PDF: {str(e)}")
            return None
    
    def get_document_url(self, doc_id):
        """Retorna o caminho local do arquivo"""
        # Verificar se é um PDF ou um documento de texto
        pdf_path = self.output_dir / f"{doc_id}.pdf"
        txt_path = self.output_dir / f"{doc_id}.txt"
        
        if pdf_path.exists():
            return str(pdf_path)
        elif txt_path.exists():
            return str(txt_path)
        else:
            logger.error(f"Documento não encontrado: {doc_id}")
            return f"file://documento_nao_encontrado_{doc_id}"

def create_sample_pdf(output_path, title="Documento de Teste"):
    """Cria um PDF de exemplo com conteúdo visível"""
    try:
        if REPORTLAB_AVAILABLE:
            # Criar um PDF formatado utilizando reportlab
            doc = SimpleDocTemplate(output_path, pagesize=A4)
            story = []
            
            # Obter estilos
            styles = getSampleStyleSheet()
            title_style = styles['Title']
            heading_style = styles['Heading1']
            normal_style = styles['Normal']
            
            # Adicionar título
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 20))
            
            # Adicionar conteúdo
            story.append(Paragraph("Este é um documento de teste criado pelo serviço local.", normal_style))
            story.append(Paragraph("Se você está vendo este documento, o serviço está funcionando corretamente!", normal_style))
            story.append(Spacer(1, 12))
            
            # Adicionar data e hora
            story.append(Paragraph(f"Criado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", normal_style))
            story.append(Spacer(1, 30))
            
            # Adicionar uma tabela de exemplo
            story.append(Paragraph("Tabela de Exemplo", heading_style))
            story.append(Spacer(1, 10))
            
            data = [
                ['Item', 'Descrição', 'Valor'],
                ['1', 'Serviço de Desenvolvimento', 'R$ 50.000,00'],
                ['2', 'Manutenção Mensal', 'R$ 5.000,00'],
                ['3', 'Suporte Técnico', 'R$ 3.000,00']
            ]
            
            table = Table(data, colWidths=[50, 250, 100])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('ALIGN', (2, 1), (2, -1), 'RIGHT'),
            ]))
            
            story.append(table)
            story.append(Spacer(1, 30))
            
            # Adicionar rodapé
            story.append(Paragraph("Este documento é apenas para testes e não possui valor legal.", 
                        ParagraphStyle(name='Footer', parent=styles['Normal'], textColor=colors.gray, fontSize=8)))
            
            doc.build(story)
            
            logger.info(f"PDF complexo gerado com reportlab: {output_path}")
        else:
            # Criar um PDF simples com texto básico
            c = canvas.Canvas(output_path, pagesize=A4)
            width, height = A4
            
            # Título
            c.setFont("Helvetica-Bold", 24)
            c.drawString(72, height - 72, title)
            
            # Conteúdo
            c.setFont("Helvetica", 12)
            c.drawString(72, height - 120, "Este é um documento de teste criado pelo serviço local.")
            c.drawString(72, height - 140, "Se você está vendo este documento, o serviço está funcionando corretamente!")
            
            # Data e hora
            c.setFont("Helvetica-Italic", 10)
            c.drawString(72, height - 180, f"Criado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
            
            # Rodapé
            c.setFont("Helvetica", 8)
            c.drawString(72, 30, "Este documento é apenas para testes e não possui valor legal.")
            
            c.save()
            
            logger.info(f"PDF simples gerado: {output_path}")
        
        return output_path
    except Exception as e:
        logger.error(f"Erro ao criar PDF de exemplo: {str(e)}")
        logger.error(traceback.format_exc())
        
        # Tentar criar PDF mínimo como fallback
        try:
            # PDF mínimo válido com texto básico
            pdf_minimal = '%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj 3 0 obj<</Type/Page/MediaBox[0 0 595 842]/Parent 2 0 R/Resources<<>>>>endobj\nxref\n0 4\n0000000000 65535 f\n0000000010 00000 n\n0000000053 00000 n\n0000000102 00000 n\ntrailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF\n'
            
            with open(output_path, 'w') as f:
                f.write(pdf_minimal)
                
            logger.warning(f"PDF mínimo de fallback criado: {output_path}")
            return output_path
        except:
            logger.error("Falha ao criar PDF mínimo de fallback")
            return None

def test_docs_local_connection(user_email=None):
    """
    Testa o serviço local de documentos.
    
    Args:
        user_email (str, optional): Email do usuário para testar o compartilhamento do documento.
        
    Returns:
        bool: True se o teste for bem-sucedido, False caso contrário.
    """
    logger.info("Iniciando teste do serviço local de documentos")
    
    try:
        # Criar uma instância do serviço local
        docs_service = LocalTestingDocsService()
        logger.info("Serviço local de documentos criado com sucesso")
        
        # Criar um documento de teste
        title = 'Documento de Teste - Serviço Local'
        content = "Este é um documento de teste criado pelo serviço local.\n"
        content += "Se você está vendo este arquivo, o serviço local está funcionando corretamente!\n"
        content += f"\nCriado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
        
        doc_id = docs_service.create_document(title, content, user_email)
        
        if not doc_id:
            logger.error("Não foi possível criar o documento de teste")
            return False
            
        logger.info(f"Documento de teste criado com ID: {doc_id}")
        
        # Atualizar o documento
        update_content = "Esta é uma atualização de teste."
        if not docs_service.update_document(doc_id, update_content):
            logger.error("Não foi possível atualizar o documento")
            return False
            
        logger.info("Documento atualizado com sucesso")
        
        # Aplicar formatação ao documento
        formatting = {
            "fonte": "Arial",
            "tamanho": "12pt",
            "cores": "Título em azul, corpo em preto"
        }
        
        if not docs_service.format_document(doc_id, formatting):
            logger.error("Não foi possível aplicar formatação ao documento")
            return False
            
        logger.info("Formatação aplicada com sucesso")
        
        # Compartilhar o documento se o email foi fornecido
        if user_email and not docs_service.share_document(doc_id, user_email):
            logger.error(f"Não foi possível compartilhar o documento com {user_email}")
            # Continuar mesmo se o compartilhamento falhar
        
        # Obter o conteúdo do documento
        doc_content = docs_service.get_document_content(doc_id)
        if not doc_content:
            logger.error("Não foi possível obter o conteúdo do documento")
            return False
            
        logger.info(f"Conteúdo do documento obtido ({len(doc_content)} caracteres)")
        
        # Obter a URL (caminho) do documento
        doc_path = docs_service.get_document_url(doc_id)
        logger.info(f"Documento disponível em: {doc_path}")
        
        # Criar um arquivo PDF de teste
        pdf_path = docs_service.output_dir / "temp_test.pdf"
        create_sample_pdf(pdf_path, "PDF de Teste para Upload")
        
        if not pdf_path.exists() or os.path.getsize(pdf_path) == 0:
            logger.error("Erro ao criar PDF de teste")
            return False
        
        logger.info(f"Arquivo PDF de teste criado: {pdf_path} ({os.path.getsize(pdf_path)} bytes)")
        
        # Fazer upload do PDF
        pdf_id = docs_service.upload_pdf(pdf_path, "PDF de Teste", user_email)
        if not pdf_id:
            logger.error("Não foi possível fazer upload do PDF")
            return False
            
        logger.info(f"Upload de PDF concluído com ID: {pdf_id}")
        
        # Verificar o arquivo PDF gerado
        uploaded_pdf_path = docs_service.output_dir / f"{pdf_id}.pdf"
        if not uploaded_pdf_path.exists():
            logger.error(f"Arquivo PDF não encontrado após upload: {uploaded_pdf_path}")
            return False
            
        pdf_size = os.path.getsize(uploaded_pdf_path)
        logger.info(f"Arquivo PDF verificado: {uploaded_pdf_path} ({pdf_size} bytes)")
        
        if pdf_size < 100:
            logger.warning(f"O arquivo PDF é muito pequeno ({pdf_size} bytes), pode estar incompleto")
        
        # Limpar o arquivo temporário
        if pdf_path.exists():
            os.remove(pdf_path)
        
        logger.info("Teste do serviço local de documentos concluído com sucesso!")
        return True
        
    except Exception as e:
        logger.error(f"Erro durante o teste do serviço local: {str(e)}")
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    # Se executado como script, permite passar o email como argumento
    parser = argparse.ArgumentParser(description='Testa o serviço local de documentos.')
    parser.add_argument('--email', type=str, help='Email para testar compartilhamento')
    args = parser.parse_args()
    
    success = test_docs_local_connection(user_email=args.email if hasattr(args, 'email') else "user@example.com")
    print(f"\nResultado do teste: {'SUCESSO' if success else 'FALHA'}")
    sys.exit(0 if success else 1)
else:
    # Quando importado como módulo
    try:
        # Tentar conexão usando o serviço local
        success = test_docs_local_connection(user_email="user@example.com")
        if not success:
            logger.warning("O teste do serviço local de documentos falhou, mas isso não impede o funcionamento da aplicação para testes locais.")
    except Exception as e:
        logger.error(f"Erro ao tentar conexão usando o serviço local: {str(e)}")
        logger.error(traceback.format_exc()) 