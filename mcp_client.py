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

# ----- 

# Configuração do servidor MCP
MCP_SERVER_URL = "https://mcp.linear.app/mcp"
MCP_SERVER_NAME = "linear"

# Recuperar a credencial do servidor MCP
mcp_token = os.getenv("LINEAR_MCP_TOKEN")

# ------

# Solicitação de consulta
prompt = """
Liste os chamados disponíveis no ambiente
Telecom Operations Lab.

Apresente o identificador, título e status
de cada chamado encontrado.

Caso não existam chamados, informe isso.
Não crie ou altere registros.
"""

# Iniciar medição de latência
start = time.perf_counter()

# Conectar Claude ao servidor MCP
response = client.beta.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,

    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ],

    mcp_servers=[
        {
            "type": "url",
            "url": MCP_SERVER_URL,
            "name": MCP_SERVER_NAME,
            "authorization_token": mcp_token
        }
    ],

    tools=[
        {
            "type": "mcp_toolset",
            "mcp_server_name": MCP_SERVER_NAME,
            "default_config": {
                "enabled": False
            },
            "configs": {
                "list_issues": {"enabled": True},
                "get_issue": {"enabled": True}
            }
        }
    ],

    betas=["mcp-client-2025-11-20"]
)

# Calcular latência
latency = time.perf_counter() - start

# -----

# Interpretar os blocos da resposta
for block in response.content:

    if block.type == "text":
        print(block.text)

    elif block.type == "mcp_tool_use":
        print("\nFerramenta MCP:", block.name)

    elif block.type == "mcp_tool_result":
        print("Erro na ferramenta:", block.is_error)


# Monitorar desempenho e consumo
print("\n--- Métricas da execução ---")
print("Modelo:", response.model)
print(f"Latência: {latency:.2f} segundos")
print("Input Tokens:", response.usage.input_tokens)
print("Output Tokens:", response.usage.output_tokens)
print("Stop Reason:", response.stop_reason)