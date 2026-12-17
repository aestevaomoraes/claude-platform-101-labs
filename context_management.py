import os
import time
import anthropic
from dotenv import load_dotenv

# Carregar credenciais
load_dotenv(".env.local", override=True)

# Inicializar o cliente Anthropic
client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# ----------------

# Base fictícia de incidentes
incidents = {
    "INC-001": {
        "clientes_afetados": 35,
        "perda_pacotes": "15%",
        "latencia": "180 ms",
        "utilizacao_link": "98%"
    },
    "INC-002": {
        "clientes_afetados": 12,
        "perda_pacotes": "2%",
        "latencia": "110 ms",
        "utilizacao_link": "65%"
    }
}

# Recuperar contexto sob demanda
def get_incident_context(incident_id):
    return incidents.get(incident_id)

# Selecionar somente o incidente necessário
context = get_incident_context("INC-001")

# --------

# Instruções permanentes do agente
system_prompt = """
Você é um especialista em operações de Telecom B2B.

Suas responsabilidades:
- Analisar indicadores operacionais.
- Identificar possíveis causas de incidentes.
- Recomendar ações de diagnóstico.
- Diferenciar fatos de hipóteses.
- Não inventar informações.
"""

# Validar o contexto recuperado
if context is None:
    raise ValueError("Incidente não encontrado.")

# Construir o prompt com contexto relevante
prompt = f"""
Analise o incidente INC-001.

Dados operacionais:
{context}

Apresente:
1. Diagnóstico preliminar.
2. Possíveis causas.
3. Ações recomendadas.
"""

# ----------------

# Configurar as instruções para Prompt Caching
system_context = [
    {
        "type": "text",
        "text": system_prompt,
        "cache_control": {
            "type": "ephemeral"
        }
    }
]

# ----

# Iniciar medição de latência
start = time.perf_counter()

# Executar a análise com contexto gerenciado
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    system=system_context,
    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ]
)

# Calcular latência
latency = time.perf_counter() - start

# ------- 

# Interpretar a resposta
for block in response.content:
    if block.type == "text":
        print(block.text)

# Recuperar métricas de consumo
usage = response.usage

# Monitorar desempenho e consumo
print("\n--- Métricas da execução ---")
print("Modelo:", response.model)
print(f"Latência: {latency:.2f} segundos")
print("Input Tokens:", usage.input_tokens)
print("Output Tokens:", usage.output_tokens)

# Monitorar Prompt Caching
print("\n--- Métricas de cache ---")
print("Cache Creation Tokens:", usage.cache_creation_input_tokens)
print("Cache Read Tokens:", usage.cache_read_input_tokens)

print("Stop Reason:", response.stop_reason)