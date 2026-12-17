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

# ------ 

# Criar o agente gerenciado
agent = client.beta.agents.create(
    name="Telecom Managed Agent",
    model="claude-sonnet-5-5",

    system="""
    Você é um agente especializado em operações
    de Telecom B2B.

    Suas responsabilidades:
    - Processar arquivos de incidentes.
    - Analisar registros operacionais.
    - Consolidar indicadores.
    - Apresentar resultados objetivos.
    - Não inventar informações.
    - Trabalhar somente com dados fictícios.
    """,

    tools=[
        {
            "type": "agent_toolset_20260401",
            "configs": [
                {
                    "name": "web_search",
                    "enabled": False
                },
                {
                    "name": "web_fetch",
                    "enabled": False
                }
            ]
        }
    ]
)

print("Agent criado:", agent.id)

# ------------------

# Criar o ambiente de execução gerenciado
environment = client.beta.environments.create(
    name="Telecom Operations Environment",

    config={
        "type": "cloud",

        "networking": {
            "type": "limited",
            "allowed_hosts": [],
            "allow_package_managers": False
        }
    }
)

print("Environment criado:", environment.id)

# ---------------

# Criar a sessão de trabalho
session = client.beta.sessions.create(
    agent=agent.id,
    environment_id=environment.id,
    title="Telecom Incident Analysis"
)

print("Session criada:", session.id)

# -----

# Definir a tarefa do agente
task = """
Crie um arquivo chamado incidents.csv contendo
os seguintes dados fictícios:

incident_id,clientes_afetados,status
INC-001,35,Critico
INC-002,12,Degradado
INC-003,8,Normal

Utilize Python para processar o arquivo e calcular:

1. Total de incidentes.
2. Total de clientes afetados.
3. Quantidade de incidentes críticos.
4. Quantidade de incidentes por status.

Verifique os resultados e apresente um resumo
operacional de até 100 palavras.

Não utilize serviços externos.
"""

# ------

# Iniciar medição do tempo de execução
start = time.perf_counter()

# Abrir o fluxo de eventos da sessão
with client.beta.sessions.events.stream(session.id) as stream:

    # Enviar a tarefa ao agente
    client.beta.sessions.events.send(
        session.id,
        events=[
            {
                "type": "user.message",
                "content": [
                    {
                        "type": "text",
                        "text": task
                    }
                ]
            }
        ]
    )

    print("\nTarefa enviada ao agente.")

        # Processar os eventos da sessão
    for event in stream:

        if event.type == "agent.message":
            for block in event.content:
                if block.type == "text":
                    print(block.text, end="")

        elif event.type == "agent.tool_use":
            print(f"\nFerramenta: {event.name}")

        elif event.type == "session.status_idle":
            print("\nSessão ociosa.")
            print("Stop Reason:", event.stop_reason.type)
            break

        elif event.type == "session.status_terminated":
            print("\nSessão encerrada.")
            break

# ------

# Calcular o tempo de execução
elapsed_time = time.perf_counter() - start

# Apresentar métricas da execução
print("\n--- Métricas da execução ---")
print("Modelo:", "claude-sonnet-5-5")
print("Agent ID:", agent.id)
print("Environment ID:", environment.id)
print("Session ID:", session.id)
print(f"Tempo decorrido: {elapsed_time:.2f} segundos")

