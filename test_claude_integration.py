#!/usr/bin/env python
import os
import sys
import json
import anthropic

def test_claude_integration():
    """
    Testa a integração com o Claude da Anthropic.
    Requer a variável de ambiente ANTHROPIC_API_KEY configurada.
    """
    # Verificar se a API key está configurada
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        print("Erro: ANTHROPIC_API_KEY não está configurada.")
        print("Configure com: export ANTHROPIC_API_KEY='sua-chave-api-aqui'")
        return False
    
    try:
        # Inicializar o cliente Claude
        client = anthropic.Anthropic(api_key=api_key)
        
        # Prompt de teste para análise de contrato
        prompt = """
        Analise o seguinte trecho de um Memorando de Entendimento e extraia as informações mais importantes:
        
        CONSIDERANDO QUE a PARTE 2 é empresa especializada na fabricação de Painéis Monolíticos e possui atuação exclusiva no Sul do país;
        
        CONSIDERANDO QUE a PARTE 3 é sócia de 50% do capital social da INTERVENIENTE 1, também especialista em fabricação de Painéis Monolíticos;
        
        CONSIDERANDO QUE a INTERVENIENTE 1 tem exclusividade de atuação no território do estado de São Paulo, conforme contratos firmados anteriormente entre as partes;
        
        Formate sua resposta como JSON com os seguintes campos:
        - partes: lista com as partes mencionadas e suas características
        - territorios: mapeamento de territórios exclusivos
        - relacoes: relações entre as partes
        """
        
        # Fazer a chamada para a API
        print("Enviando requisição para o Claude...")
        response = client.messages.create(
            model="claude-3-7-sonnet-20250219",
            max_tokens=1000,
            temperature=0.0,
            system="Você é um assistente jurídico especializado em análise de contratos.",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        # Exibir a resposta
        print("\n=== RESPOSTA DO CLAUDE ===\n")
        print(response.content[0].text)
        
        # Tentar extrair o JSON da resposta
        try:
            import re
            json_match = re.search(r'```json\n([\s\S]*?)\n```', response.content[0].text)
            if json_match:
                json_data = json.loads(json_match.group(1))
                print("\n=== JSON EXTRAÍDO ===\n")
                print(json.dumps(json_data, indent=2, ensure_ascii=False))
            else:
                print("\nNão foi possível extrair JSON da resposta.")
        except Exception as e:
            print(f"\nErro ao processar JSON: {e}")
        
        return True
    
    except Exception as e:
        print(f"Erro ao testar integração com Claude: {e}")
        return False

if __name__ == "__main__":
    print("===== Teste de Integração com Claude =====\n")
    success = test_claude_integration()
    if success:
        print("\n✅ Teste concluído com sucesso!")
    else:
        print("\n❌ Teste falhou.")
        sys.exit(1) 