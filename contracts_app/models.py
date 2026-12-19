from django.db import models

from users_app.models import User


class ContractTemplate(models.Model):
    """Template base para contratos de Opção de Compra de Quotas"""
    name = models.CharField('Nome', max_length=255)
    description = models.TextField('Descrição')
    content = models.TextField('Conteúdo')
    active = models.BooleanField('Ativo', default=True)
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)
    
    # Prompts específicos para este tipo de contrato
    context_analysis_prompt = models.TextField('Prompt para Análise de Contexto', 
        blank=True, 
        help_text='Prompt usado para analisar o contexto e extrair informações relevantes')
    
    question_generation_prompt = models.TextField('Prompt para Geração de Perguntas', 
        blank=True, 
        help_text='Prompt usado para gerar perguntas adicionais sobre as informações faltantes')
    
    contract_generation_prompt = models.TextField('Prompt para Geração de Contrato', 
        blank=True, 
        help_text='Prompt usado para gerar o contrato com base no template e dados coletados')
    
    compliance_analysis_prompt = models.TextField('Prompt para Análise de Conformidade', 
        blank=True, 
        help_text='Prompt usado para analisar o contrato gerado quanto à conformidade e possíveis problemas')
    
    class Meta:
        db_table = 'contract_templates'
        verbose_name = 'Template de Contrato'
        verbose_name_plural = 'Templates de Contrato'
        
    def __str__(self):
        return self.name

class Contract(models.Model):
    """Model principal para contratos"""
    STATUS_CHOICES = [
        ('draft', 'Rascunho'),
        ('processing', 'Em Processamento'),
        ('reviewing', 'Em Revisão'),
        ('analyzing', 'Em Análise'),
        ('completed', 'Concluído'),
    ]
    
    # Informações básicas
    title = models.CharField('Título', max_length=255)
    template = models.ForeignKey(ContractTemplate, on_delete=models.PROTECT, verbose_name='Template')
    creator = models.ForeignKey(User, on_delete=models.PROTECT, related_name='created_contracts', verbose_name='Criador')
    status = models.CharField('Status', max_length=20, choices=STATUS_CHOICES, default='draft')
    google_doc_id = models.CharField('ID do Google Doc', max_length=255, blank=True, null=True)
    
    # Metadados
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)
    
    # Dados específicos para o template (formato JSON)
    template_data = models.JSONField('Dados do Template', default=dict)
    
    class Meta:
        db_table = 'contracts'
        verbose_name = 'Contrato'
        verbose_name_plural = 'Contratos'
        ordering = ['-created_at']
        
    def __str__(self):
        return self.title

class ContractContext(models.Model):
    """Armazena o contexto da negociação e informações adicionais"""
    contract = models.OneToOneField(Contract, on_delete=models.CASCADE, related_name='context', verbose_name='Contrato')
    transcript = models.TextField('Transcrição', blank=True)
    additional_info = models.TextField('Informações Adicionais', blank=True)
    
    # Rótulos iniciais das partes para identificação
    parties_labels = models.JSONField('Rótulos das Partes', default=dict, help_text='Armazena os rótulos iniciais das partes e intervenientes')
    
    # Informações coletadas no formulário
    company_name = models.CharField('Nome da Empresa', max_length=255, blank=True)
    company_address = models.TextField('Endereço da Empresa', blank=True)
    company_cnpj = models.CharField('CNPJ', max_length=20, blank=True)
    representatives = models.JSONField('Representantes', default=list)
    
    # Dados específicos para Opção de Compra de Quotas
    quote_value = models.DecimalField('Valor da Quota', max_digits=15, decimal_places=2, null=True, blank=True)
    total_quotes = models.IntegerField('Total de Quotas', null=True, blank=True)
    option_period = models.IntegerField('Período da Opção (meses)', null=True, blank=True)
    
    # Outras informações
    extracted_data = models.JSONField('Dados Extraídos', default=dict)
    
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)
    
    class Meta:
        db_table = 'contract_contexts'
        verbose_name = 'Contexto do Contrato'
        verbose_name_plural = 'Contextos dos Contratos'
        
    def __str__(self):
        return f'Contexto - {self.contract.title}'

class Document(models.Model):
    """Documentos associados ao contrato (uploads, PDFs, etc.)"""
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name='documents', verbose_name='Contrato')
    
    name = models.CharField('Nome', max_length=255)
    file = models.FileField('Arquivo', upload_to='documents/')
    content_type = models.CharField('Tipo de Conteúdo', max_length=100)  # MIME type
    
    # Para PDFs analisados
    extracted_text = models.TextField('Texto Extraído', blank=True)
    
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    
    class Meta:
        db_table = 'documents'
        verbose_name = 'Documento'
        verbose_name_plural = 'Documentos'
        ordering = ['-created_at']
        
    def __str__(self):
        return self.name

class ContractParties(models.Model):
    """Armazena informações detalhadas sobre as partes e intervenientes do contrato"""
    PARTY_TYPES = [
        ('part1', 'Parte 1'),
        ('part2', 'Parte 2'),
        ('interveniente1', 'Interveniente 1'),
        ('interveniente2', 'Interveniente 2'),
        ('interveniente3', 'Interveniente 3'),
    ]
    
    contract = models.OneToOneField(Contract, on_delete=models.CASCADE, related_name='parties', verbose_name='Contrato')
    
    # Dados coletados JSON estruturado por tipo de parte
    # Exemplo:
    # {
    #   "part1": {
    #       "name": "Empresa XYZ",
    #       "cnpj": "00.000.000/0001-00",
    #       "address": "Rua A, 123",
    #       "representatives": [
    #           {
    #               "name": "João Silva",
    #               "role": "Diretor",
    #               "cpf": "000.000.000-00",
    #               "email": "joao@xyz.com"
    #           }
    #       ]
    #   },
    #   "part2": {...},
    #   "interveniente1": {...}
    # }
    parties_data = models.JSONField('Dados das Partes', default=dict)
    
    # Metadados
    created_at = models.DateTimeField('Criado em', auto_now_add=True)
    updated_at = models.DateTimeField('Atualizado em', auto_now=True)
    
    # Flag para indicar se a coleta está completa
    is_complete = models.BooleanField('Coleta Completa', default=False)
    
    class Meta:
        db_table = 'contract_parties'
        verbose_name = 'Partes do Contrato'
        verbose_name_plural = 'Partes dos Contratos'
        
    def __str__(self):
        return f'Partes - {self.contract.title}'
    
    def get_party_data(self, party_type):
        """Obtém dados de uma parte específica"""
        if not self.parties_data:
            return {}
        return self.parties_data.get(party_type, {})
