import os
import time
import anthropic

from pathlib import Path
from dotenv import load_dotenv

# Carregar credenciais
load_dotenv(".env.local", override=True)

# Inicializar o cliente
client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Localizar o arquivo da Skill
skill_path = (
    Path(__file__).resolve().parent
    / "telecom-incident-reviewer"
    / "SKILL.md"
)

# Validar a existência do arquivo
if not skill_path.is_file():
    raise FileNotFoundError("SKILL.md não encontrado.")

print("Skill localizada:", skill_path.name)



# Importar o recurso de upload de Skills
from anthropic.lib import files_from_dir

# Cadastrar a Skill na Claude Platform
skill = client.skills.create(
    display_name="Telecom Incident Reviewer",
    files=files_from_dir(str(skill_path.parent))
)

# Recuperar o identificador da Skill
skill_id = skill.id

print("Skill cadastrada com sucesso!")
print("Skill ID:", skill_id)

# ------

# Dados fictícios do incidente
prompt = """
Utilize a Skill telecom-incident-reviewer
para analisar o seguinte incidente:

- Incidente: INC-001
- Clientes afetados: 35
- Perda de pacotes: 15%
- Utilização do link: 98%
- Latência: 180 ms
- SLA de latência: 100 ms
- SLA de perda de pacotes: 1%
"""

# Iniciar medição de latência
start = time.perf_counter()

# Executar a solicitação utilizando a Skill
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=2048,

    container={
        "skills": [
            {
                "type": "custom",
                "skill_id": skill_id,
                "version": "latest"
            }
        ]
    },

    tools=[
        {
            "type": "code_execution_20250825",
            "name": "code_execution"
        }
    ],

    messages=[
        {
            "role": "user",
            "content": prompt
        }
    ]
)

# Calcular latência
latency = time.perf_counter() - start

# --------

# Interpretar os blocos da resposta
for block in response.content:

    if block.type == "text":
        print(block.text)

    elif block.type == "server_tool_use":
        print("\nFerramenta:", block.name)


# Monitorar desempenho e consumo
print("\n--- Métricas da execução ---")
print("Modelo:", response.model)
print(f"Latência: {latency:.2f} segundos")
print("Input Tokens:", response.usage.input_tokens)
print("Output Tokens:", response.usage.output_tokens)
print("Stop Reason:", response.stop_reason)