import os
import time
import anthropic
from dotenv import load_dotenv

# Carregar credenciais
load_dotenv(".env.local", override=True)

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Modelos para comparação
models = [
    "claude-haiku-5-5",
    "claude-sonnet-5-5"
]

# Mesma solicitação para todos os modelos
prompt = """
Um cliente de Telecom B2B relata 15% de perda
de pacotes.

Apresente três possíveis causas e três ações
de diagnóstico, em até 100 palavras.
Não invente dados.
"""

# Comparar os modelos
for model in models:

    start = time.perf_counter()

    response = client.messages.create(
        model=model,
        max_tokens=300,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    latency = time.perf_counter() - start

    print(f"\nModelo: {model}")
    print(f"Latência: {latency:.2f} segundos")

    for block in response.content:
        if block.type == "text":
            print(block.text)

    print("Input Tokens:", response.usage.input_tokens)
    print("Output Tokens:", response.usage.output_tokens)
    print("Stop Reason:", response.stop_reason)
    print("-" * 50)