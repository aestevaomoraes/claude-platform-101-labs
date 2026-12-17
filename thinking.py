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

# Cenário operacional fictício
prompt = """
Analise o seguinte incidente de Telecom B2B:

- Clientes afetados: 35
- Perda de pacotes: 15%
- Utilização do link: 98%
- Latência: 180 ms
- Alarmes de transmissão: 12
- Alarmes de energia: 3
- Condições climáticas: tempestade

Identifique possíveis causas relacionadas.
Diferencie fatos de hipóteses.
Recomende três ações de diagnóstico.
Responda em até 100 palavras.
"""

# Aula 06 — Adaptive Thinking

# Iniciar a medição de latência
start = time.perf_counter()

# Enviar a requisição com Adaptive Thinking
response = client.messages.create(
    model="claude-opus-5",
    max_tokens=1024,

    thinking={
        "type": "adaptive",
        "display": "summarized"
    },

    output_config={
        "effort": "low"
    },

    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ]
)

# Calcular a latência
latency = time.perf_counter() - start

# Aula 06 — Adaptive Thinking

# Interpretar os blocos da resposta
for block in response.content:

    if block.type == "thinking":
        print("\n--- Resumo do raciocínio ---")
        print(block.thinking)

    elif block.type == "text":
        print("\n--- Resposta final ---")
        print(block.text)


# Monitorar desempenho e consumo
print("\n--- Métricas da execução ---")
print("Modelo:", response.model)
print(f"Latência: {latency:.2f} segundos")
print("Input Tokens:", response.usage.input_tokens)
print("Output Tokens:", response.usage.output_tokens)
print("Stop Reason:", response.stop_reason)