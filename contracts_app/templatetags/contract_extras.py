from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Retorna um item de um dicionário pelo nome da chave"""
    if not dictionary:
        return ''
    return dictionary.get(key, '')
    
@register.filter
def to_dict(tuple_list):
    """Converte uma lista de tuplas em um dicionário"""
    if not tuple_list:
        return {}
    return {key: value for key, value in tuple_list} 