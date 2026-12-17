import os
import json
import anthropic
from dotenv import load_dotenv

# Carregar credenciais
load_dotenv(".env.local", override=True)

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Ferramenta para consultar incidentes
def get_incident(incident_id: str) -> dict:

    incidents = {
        "INC-001": {
            "packet_loss": "15%",
            "link_utilization": "98%",
            "latency": "180 ms",
            "status": "Degradado"
        }
    }

    return incidents.get(
        incident_id,
        {"error": "Incidente não encontrado"}
    )

# Definir as ferramentas disponíveis para Claude
tools = [
    {
        "name": "get_incident",
        "description": "Consulta os indicadores de um incidente de Telecom B2B.",
        "input_schema": {
            "type": "object",
            "properties": {
                "incident_id": {
                    "type": "string",
                    "description": "Identificador do incidente, como INC-001."
                }
            },
            "required": ["incident_id"]
        }
    }
]

# Solicitação inicial do usuário
messages = [
    {
        "role": "user",
        "content": "Consulte o incidente INC-001 e apresente um diagnóstico breve."
    }
]

# Limitar o ciclo a duas chamadas à API
for step in range(2):

    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1024,
        tools=tools,
        messages=messages
    )

    print(f"\nEtapa: {step + 1}")
    print("Stop Reason:", response.stop_reason)
    print("Input Tokens:", response.usage.input_tokens)
    print("Output Tokens:", response.usage.output_tokens)

    # Registrar a resposta do modelo
    messages.append({
        "role": "assistant",
        "content": response.content
    })

    # Verificar se Claude solicitou uma ferramenta
    if response.stop_reason == "tool_use":

        tool_results = []

        for block in response.content:

            if block.type == "tool_use":

                if block.name == "get_incident":
                    result = get_incident(
                        block.input["incident_id"]
                    )
                else:
                    result = {"error": "Ferramenta desconhecida"}

                print("Ferramenta:", block.name)
                print("Resultado:", result)

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result)
                })

        messages.append({
            "role": "user",
            "content": tool_results
        })

    else:

        for block in response.content:
            if block.type == "text":
                print(block.text)

        break

else:
    print("Limite de chamadas atingido.")