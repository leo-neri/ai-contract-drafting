import PyPDF2
import os
import tempfile
import markdown
import logging
from typing import Dict, Any
from weasyprint import HTML, CSS
from .interfaces import PDFServiceInterface

logger = logging.getLogger(__name__)

class PDFService(PDFServiceInterface):
    def extract_text(self, pdf_file_path: str) -> str:
        """Extrai texto de um arquivo PDF"""
        text = ""
        with open(pdf_file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page_num in range(len(reader.pages)):
                text += reader.pages[page_num].extract_text()
        
        return text
    
    def analyze_structure(self, pdf_text: str) -> Dict[str, Any]:
        """Análise básica da estrutura do contrato em PDF"""
        import re
        
        # Identificar cabeçalho
        header_match = re.search(r'^(.*?)(?=CLÁUSULA|Cláusula|CLAUSULA|Clausula)', pdf_text, re.DOTALL)
        header = header_match.group(1).strip() if header_match else ""
        
        # Identificar cláusulas
        clauses = []
        clause_pattern = r'(CLÁUSULA|Cláusula|CLAUSULA|Clausula)\s+(\w+|[0-9]+)[\.:\s-]+([^\n]+)(?:\n|$)(.*?)(?=(CLÁUSULA|Cláusula|CLAUSULA|Clausula)|$)'
        for match in re.finditer(clause_pattern, pdf_text, re.DOTALL):
            clausula_type = match.group(1)
            clausula_num = match.group(2)
            clausula_title = match.group(3).strip()
            clausula_content = match.group(4).strip()
            
            clauses.append({
                'number': clausula_num,
                'title': clausula_title,
                'content': clausula_content
            })
        
        # Identificar assinaturas e partes finais
        signatures_match = re.search(r'(Assinaturas|ASSINATURAS|assinaturas|Assinatura|ASSINATURA)(.*?)$', pdf_text, re.DOTALL)
        signatures = signatures_match.group(2).strip() if signatures_match else ""
        
        return {
            'header': header,
            'clauses': clauses,
            'signatures': signatures
        }
        
    def markdown_to_pdf(self, markdown_content: str, output_path: str = None) -> str:
        """Converte conteúdo markdown para arquivo PDF
        
        Args:
            markdown_content: Conteúdo markdown
            output_path: Caminho onde o arquivo PDF será salvo. Se None, cria arquivo temporário.
            
        Returns:
            str: Caminho do arquivo PDF gerado
        """
        logger.info("Iniciando conversão de markdown para PDF")
        
        try:
            # Se output_path não for fornecido, criar um arquivo temporário
            if not output_path:
                temp_dir = tempfile.gettempdir()
                output_path = os.path.join(temp_dir, f"contract_{tempfile.mktemp(suffix='', prefix='', dir='')}.pdf")
            
            # Garantir que o diretório de saída existe
            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
            
            # Converter markdown para HTML
            html_content = markdown.markdown(
                markdown_content,
                extensions=['extra', 'smarty', 'tables']
            )
            
            # Adicionar estilos CSS para melhorar a aparência
            css_styles = """
            body {
                font-family: 'Arial', sans-serif;
                font-size: 12pt;
                line-height: 1.5;
                margin: 3cm;
            }
            h1, h2, h3, h4, h5, h6 {
                font-family: 'Arial', sans-serif;
                margin-top: 1.5em;
                margin-bottom: 0.5em;
                page-break-after: avoid;
            }
            h1 { font-size: 18pt; margin-top: 2em; }
            h2 { font-size: 16pt; }
            h3 { font-size: 14pt; }
            p { margin-bottom: 0.5em; }
            table {
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 1em;
            }
            th, td {
                border: 1px solid #ddd;
                padding: 8px;
                text-align: left;
            }
            th {
                background-color: #f2f2f2;
            }
            strong { font-weight: bold; }
            em { font-style: italic; }
            ul, ol { margin-left: 1em; }
            a { color: #0066cc; text-decoration: none; }
            @page {
                @bottom-center {
                    content: "Página " counter(page) " de " counter(pages);
                    font-size: 10pt;
                }
                margin: 2.5cm 2cm 2.5cm 2cm;
            }
            """
            
            # Envolver HTML em um documento completo
            full_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Contrato</title>
                <style>{css_styles}</style>
            </head>
            <body>
                {html_content}
            </body>
            </html>
            """
            
            # Gerar PDF a partir do HTML
            HTML(string=full_html).write_pdf(
                output_path, 
                stylesheets=[CSS(string=css_styles)]
            )
            
            logger.info(f"PDF gerado com sucesso: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Erro ao converter markdown para PDF: {str(e)}")
            return None 