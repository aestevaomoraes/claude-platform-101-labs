import os
import anthropic
from dotenv import load_dotenv

# Carregar as variáveis de ambiente
load_dotenv(".env.local", override=True)

# Inicializar o cliente da Anthropic
client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Enviar uma requisição à Messages API
response = client.messages.create(
    model="claude-haiku-4-5",
    max_tokens=600,
    system="Você é um analista de Telecom B2B.",
    messages=[
        {
            "role": "user",
            "content": "Analise um incidente com 15% de perda de pacotes."
        }
    ]
)

# Exibir os blocos de texto da resposta
for block in response.content:
    if block.type == "text":
        print(block.text)

# Exibir o consumo de tokens
print("\nTokens de entrada:", response.usage.input_tokens)
print("Tokens de saída:", response.usage.output_tokens)