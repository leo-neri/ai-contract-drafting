from django import forms
from django.core.exceptions import ValidationError
from .models import Contract, ContractTemplate, ContractContext, Document, ContractParties


class ContractForm(forms.ModelForm):
    """Formulário para criar um novo contrato"""
    class Meta:
        model = Contract
        fields = ['title', 'template']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Título do contrato'}),
            'template': forms.Select(attrs={'class': 'form-select'}),
        }


class ContractContextForm(forms.ModelForm):
    """Formulário para adicionar contexto ao contrato"""
    party_a = forms.CharField(
        label='Parte A',
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome da Parte A (obrigatório)'})
    )
    
    party_b = forms.CharField(
        label='Parte B',
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome da Parte B (obrigatório)'})
    )
    
    intervenient_1 = forms.CharField(
        label='Interveniente 1',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome do Interveniente 1 (opcional)'})
    )
    
    class Meta:
        model = ContractContext
        fields = ['transcript', 'additional_info', 'party_a', 'party_b', 'intervenient_1']
        widgets = {
            'transcript': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 10,
                'placeholder': 'Cole aqui a transcrição da reunião com o cliente...'
            }),
            'additional_info': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 5,
                'placeholder': 'Adicione informações complementares que possam ser úteis...'
            }),
        }


class DocumentUploadForm(forms.ModelForm):
    """Formulário para upload de documentos"""
    class Meta:
        model = Document
        fields = ['name', 'file', 'content_type']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome do documento'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'content_type': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Verificar tipo de arquivo
            content_type = file.content_type
            self.cleaned_data['content_type'] = content_type
            
            # Verificar tamanho máximo (10MB)
            if file.size > 10 * 1024 * 1024:
                raise ValidationError('O arquivo não pode ser maior que 10MB.')
        return file


class QuestionnaireForm(forms.Form):
    """Formulário dinâmico para perguntas geradas pela IA"""
    def __init__(self, *args, questions=None, **kwargs):
        super().__init__(*args, **kwargs)
        
        if questions:
            for i, question in enumerate(questions):
                field_name = question.get('field', f'question_{i}')
                self.fields[field_name] = forms.CharField(
                    label=question.get('question', f'Pergunta {i+1}'),
                    required=False,
                    widget=forms.TextInput(attrs={'class': 'form-control'})
                )
                
                
class PartyInfoForm(forms.Form):
    """Formulário base para informações de uma parte ou interveniente"""
    name = forms.CharField(
        label='Nome Completo / Razão Social',
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    
    cnpj = forms.CharField(
        label='CNPJ',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control cnpj-mask', 'placeholder': '00.000.000/0001-00'})
    )
    
    cpf = forms.CharField(
        label='CPF (se pessoa física)',
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control cpf-mask', 'placeholder': '000.000.000-00'})
    )
    
    address = forms.CharField(
        label='Endereço Completo',
        required=True,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
    )
    
    city = forms.CharField(
        label='Cidade',
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    
    state = forms.CharField(
        label='Estado',
        max_length=2,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UF'})
    )
    
    zip_code = forms.CharField(
        label='CEP',
        max_length=10,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control cep-mask', 'placeholder': '00000-000'})
    )
    
    email = forms.EmailField(
        label='E-mail para contato',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    
    phone = forms.CharField(
        label='Telefone',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control phone-mask', 'placeholder': '(00) 00000-0000'})
    )
    
    
class RepresentativeForm(forms.Form):
    """Formulário para representante legal de uma parte"""
    rep_name = forms.CharField(
        label='Nome Completo',
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    
    rep_role = forms.CharField(
        label='Cargo / Função',
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Diretor, Sócio, Procurador'})
    )
    
    rep_cpf = forms.CharField(
        label='CPF',
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control cpf-mask', 'placeholder': '000.000.000-00'})
    )
    
    rep_email = forms.EmailField(
        label='E-mail',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    
    rep_nationality = forms.CharField(
        label='Nacionalidade',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    
    rep_marital_status = forms.CharField(
        label='Estado Civil',
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    
    rep_profession = forms.CharField(
        label='Profissão',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )


class ContractPartiesForm(forms.ModelForm):
    """Formulário principal para gerenciar partes e intervenientes"""
    class Meta:
        model = ContractParties
        fields = ['is_complete']  # Only managing the completion flag directly
        
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        self.contract = kwargs.pop('contract', None)
        self.party_type = kwargs.pop('party_type', None)
        
        super().__init__(*args, **kwargs)
        
    def process_party_data(self, party_type, form_data):
        """Processa os dados de um formulário de parte específica e os adiciona ao modelo"""
        if not self.instance.parties_data:
            self.instance.parties_data = {}
            
        # Extrair informações do representante
        representatives = []
        rep_keys = [k for k in form_data.keys() if k.startswith('rep_')]
        
        if rep_keys:
            rep_data = {}
            for key in rep_keys:
                clean_key = key.replace('rep_', '')
                rep_data[clean_key] = form_data[key]
                
            representatives.append(rep_data)
            
        # Extrair os dados principais da parte (excluindo os do representante)
        party_data = {
            k: v for k, v in form_data.items() if not k.startswith('rep_')
        }
        
        # Adicionar lista de representantes
        party_data['representatives'] = representatives
        
        # Atualizar o dicionário principal
        self.instance.parties_data[party_type] = party_data
        
        return self.instance.parties_data 