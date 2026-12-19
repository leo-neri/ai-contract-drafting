from rest_framework import serializers
from .models import ContractTemplate, Contract, ContractContext, Document
from users_app.models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'organization']

class ContractTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractTemplate
        fields = ['id', 'name', 'description', 'content', 'active', 'created_at', 'updated_at']

class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ['id', 'name', 'file', 'content_type', 'extracted_text', 'created_at']

class ContractContextSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractContext
        fields = [
            'id', 'transcript', 'additional_info', 'company_name', 'company_address',
            'company_cnpj', 'representatives', 'quote_value', 'total_quotes',
            'option_period', 'extracted_data', 'created_at', 'updated_at'
        ]

class ContractSerializer(serializers.ModelSerializer):
    creator = UserSerializer(read_only=True)
    template = ContractTemplateSerializer(read_only=True)
    template_id = serializers.PrimaryKeyRelatedField(
        queryset=ContractTemplate.objects.all(),
        source='template',
        write_only=True
    )
    context = ContractContextSerializer(read_only=True)
    documents = DocumentSerializer(many=True, read_only=True)

    class Meta:
        model = Contract
        fields = [
            'id', 'title', 'template', 'template_id', 'creator', 'status',
            'google_doc_id', 'template_data', 'context', 'documents',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['creator', 'google_doc_id', 'created_at', 'updated_at']

    def create(self, validated_data):
        validated_data['creator'] = self.context['request'].user
        return super().create(validated_data) 