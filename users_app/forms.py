from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User

class UserRegisterForm(UserCreationForm):
    """Formulário para registro de usuário"""
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Seu email'})
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2', 'organization']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Seu nome de usuário'}),
            'organization': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Sua organização'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Adicionar classes CSS aos campos de password
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})


class UserUpdateForm(forms.ModelForm):
    """Formulário para atualização de perfil de usuário"""
    class Meta:
        model = User
        fields = ['username', 'email', 'organization']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'organization': forms.TextInput(attrs={'class': 'form-control'}),
        } 