# Ferramenta 1 — Consultar incidentes
def get_incident(incident_id: str) -> dict:

    incidents = {
        "INC-001": {
            "packet_loss": 15,
            "link_utilization": 98,
            "latency_ms": 180,
            "status": "Degradado"
        }
    }

    return incidents.get(
        incident_id,
        {"error": "Incidente não encontrado"}
    )


# Ferramenta 2 — Consultar SLA - 	Requisitos contratuais
def get_sla(customer_id: str) -> dict:

    contracts = {
        "CLI-001": {
            "availability_target": 99.9,
            "max_latency_ms": 100,
            "max_packet_loss": 1.0
        }
    }

    return contracts.get(
        customer_id,
        {"error": "Contrato não encontrado"}
    )


# Ferramenta 3 — Calcular disponibilidade
def calculate_availability(
    total_minutes: float,
    downtime_minutes: float
) -> dict:

    if total_minutes <= 0:
        return {"error": "Período inválido"}

    if not 0 <= downtime_minutes <= total_minutes:
        return {"error": "Tempo de indisponibilidade inválido"}

    availability = (
        (total_minutes - downtime_minutes)
        / total_minutes
    ) * 100

    return {
        "availability_percent": round(availability, 4)
    }

# Definir ferramentas disponíveis para Claude
tools = [
    {
        "name": "get_incident",
        "description": "Consulta indicadores de um incidente de Telecom B2B.",
        "input_schema": {
            "type": "object",
            "properties": {
                "incident_id": {"type": "string"}
            },
            "required": ["incident_id"]
        }
    },
    {
        "name": "get_sla",
        "description": "Consulta os requisitos contratuais de SLA de um cliente.",
        "input_schema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string"}
            },
            "required": ["customer_id"]
        }
    },
    {
        "name": "calculate_availability",
        "description": "Calcula a disponibilidade percentual de um serviço.",
        "input_schema": {
            "type": "object",
            "properties": {
                "total_minutes": {"type": "number"},
                "downtime_minutes": {"type": "number"}
            },
            "required": [
                "total_minutes",
                "downtime_minutes"
            ]
        }
    }
]

# Registro das ferramentas disponíveis
tool_registry = {
    "get_incident": get_incident,
    "get_sla": get_sla,
    "calculate_availability": calculate_availability
}


# Direcionar a execução da ferramenta
def execute_tool(tool_name: str, arguments: dict) -> dict:

    if tool_name not in tool_registry:
        return {"error": "Ferramenta desconhecida"}

    try:
        return tool_registry[tool_name](**arguments)

    except (TypeError, ValueError) as error:
        return {"error": str(error)}


# Importar bibliotecas
import os
import json
import anthropic
from dotenv import load_dotenv

# Configurar autenticação
load_dotenv(".env.local", override=True)

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Solicitação do usuário
messages = [
    {
        "role": "user",
        "content": """
        Consulte o incidente INC-001 e o SLA
        do cliente CLI-001.

        Compare os indicadores com o SLA.
        Responda em até 80 palavras.
        """
    }
]

# Agent Loop
for step in range(3):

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

    messages.append({
        "role": "assistant",
        "content": response.content
    })

    if response.stop_reason == "tool_use":

        tool_results = []

        for block in response.content:

            if block.type == "tool_use":

                result = execute_tool(
                    block.name,
                    block.input
                )

                print("Ferramenta:", block.name)
                print("Resultado:", result)

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                    "is_error": "error" in result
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