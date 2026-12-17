import os
import time
import anthropic
from dotenv import load_dotenv

# Carregar credenciais
load_dotenv(".env.local", override=True)

# Inicializar o cliente
client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Solicitação de pesquisa
prompt = """
Pesquise informações públicas sobre eventos
climáticos que podem afetar redes de
telecomunicações em Campo Grande, MS.

Apresente:
- Evento climático.
- Possível impacto na infraestrutura.
- Fonte da informação.

Responda em até 100 palavras.
Não invente informações.
"""

# Aula 07 — Built-in Tools

# Configurar a ferramenta nativa Web Search
tools = [
    {
        "type": "web_search_20260209",
        "name": "web_search",
        "max_uses": 1,
        "allowed_callers": ["direct"]
    }
]

# Aula 07 — Built-in Tools

# Iniciar a medição de latência
start = time.perf_counter()

# Enviar a solicitação com Web Search
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    tools=tools,
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ]
)

# Calcular a latência
latency = time.perf_counter() - start

# Aula 07 — Built-in Tools

# Interpretar os blocos da resposta
for block in response.content:

    if block.type == "text":
        print("\n--- Resposta ---")
        print(block.text)

        # Exibir as fontes consultadas
        for citation in block.citations or []:
            print("\nFonte:", citation.title)
            print("URL:", citation.url)

    elif block.type == "server_tool_use":
        print("\nFerramenta:", block.name)

    elif block.type == "web_search_tool_result":
        print("Resultado da pesquisa recebido.")


# Monitorar desempenho e consumo
print("\n--- Métricas da execução ---")
print("Modelo:", response.model)
print(f"Latência: {latency:.2f} segundos")
print("Input Tokens:", response.usage.input_tokens)
print("Output Tokens:", response.usage.output_tokens)
print("Stop Reason:", response.stop_reason)