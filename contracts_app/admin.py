from django.contrib import admin
from .models import ContractTemplate, Contract, ContractContext, Document


@admin.register(ContractTemplate)
class ContractTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'active', 'created_at', 'updated_at')
    list_filter = ('active',)
    search_fields = ('name', 'description')
    date_hierarchy = 'created_at'


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'creator', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'creator__username', 'creator__email')
    date_hierarchy = 'created_at'
    raw_id_fields = ('creator', 'template')


@admin.register(ContractContext)
class ContractContextAdmin(admin.ModelAdmin):
    list_display = ('contract', 'company_name', 'company_cnpj', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('contract__title', 'company_name', 'company_cnpj')
    date_hierarchy = 'created_at'
    raw_id_fields = ('contract',)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('name', 'contract', 'content_type', 'created_at')
    list_filter = ('content_type', 'created_at')
    search_fields = ('name', 'contract__title')
    date_hierarchy = 'created_at'
    raw_id_fields = ('contract',)
