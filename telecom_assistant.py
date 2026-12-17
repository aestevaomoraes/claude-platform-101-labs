"""Telecom Operations Assistant — Agent Loop automatizado com o Tool Runner.

Laboratório: substitui o loop manual de `agent.py` / `tools.py` pelo
`client.beta.messages.tool_runner`, que executa automaticamente o ciclo
request -> ferramenta -> tool_result -> nova request.

Todos os dados são FICTÍCIOS (incidentes Telecom B2B de exemplo).

Uso:
    .venv\\Scripts\\python.exe telecom_assistant.py
    .venv\\Scripts\\python.exe telecom_assistant.py "Analise o incidente INC-003"

Importar este módulo NÃO chama a API: o cliente só é criado em main().

Regras de negócio (todas calculadas em Python, de forma determinística)
-----------------------------------------------------------------------
R1. Disponibilidade por incidente: impacto isolado de UM incidente sobre o
    período contratual -> (período - downtime do incidente) / período.
    É informativa; não decide o SLA sozinha.
R2. Disponibilidade agregada por cliente: (período - soma dos downtimes de
    todos os incidentes do cliente) / período. É ela que decide a meta de
    disponibilidade do SLA, porque o contrato é medido por cliente e período.
R3. Premissas da agregação (ver AGGREGATION_ASSUMPTIONS):
    - todos os incidentes da base pertencem ao mesmo período contratual;
    - os incidentes não se sobrepõem no tempo (os downtimes são somados);
    - não há janelas de manutenção programada a descontar;
    - só são considerados os incidentes existentes na base fictícia.
    A base não registra data/hora dos incidentes, então essas premissas NÃO
    são verificadas: são declaradas no retorno das ferramentas.
R4. Critérios de comparação: perda, latência e jitter violam o SLA se o
    valor for MAIOR que o limite; disponibilidade viola se for MENOR que a
    meta. Valor igual ao limite é considerado conforme.
R5. Latência e jitter são "não aplicáveis" quando o circuito está totalmente
    indisponível (perda de pacotes = 100%): não há tráfego para medir, e os
    valores registrados não são uma medição válida.
"""

import os
import re
import sys
import json
from pathlib import Path

import anthropic
from anthropic import beta_tool
from anthropic.lib.tools import ToolError
from dotenv import load_dotenv


# ---------------------------------------------------------------------------
# 1. Configuração (custo e limites centralizados)
# ---------------------------------------------------------------------------
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 2048           # teto por resposta
MAX_ITERATIONS = 5          # teto de chamadas à API no Agent Loop
MAX_RETRIES = 0             # sem novas tentativas automáticas do SDK
EFFORT = "low"              # low | medium | high | xhigh | max (padrão do Haiku 5.5: medium)

# Credenciais carregadas da pasta deste arquivo, independente do diretório atual
ENV_PATH = Path(__file__).resolve().parent / ".env.local"

# Preço por 1M de tokens (USD) do MODEL acima, para prompts até 100K tokens.
# Usado apenas para estimativa local de custo.
PRICE_INPUT_PER_MTOK = 0.10
PRICE_OUTPUT_PER_MTOK = 0.50

DEFAULT_QUESTION = (
    "Analise o incidente INC-001 do cliente CLI-001 contra o SLA contratado. "
    "Indique quais métricas foram violadas e a disponibilidade no período."
)

TOTAL_OUTAGE_PACKET_LOSS = 100.0  # R5: perda total = circuito indisponível

AGGREGATION_ASSUMPTIONS = [
    "Todos os incidentes da base pertencem ao mesmo período contratual.",
    "Os incidentes não se sobrepõem no tempo; os downtimes são somados.",
    "Não há janelas de manutenção programada a descontar.",
    "Apenas incidentes registrados na base fictícia são considerados.",
    "A base não registra data/hora dos incidentes; as premissas não foram verificadas.",
]

COMPARISON_CRITERIA = {
    "packet_loss_percent": "violado se valor > limite",
    "latency_ms": "violado se valor > limite; não aplicável com perda de pacotes de 100%",
    "jitter_ms": "violado se valor > limite; não aplicável com perda de pacotes de 100%",
    "availability_percent": "violado se disponibilidade agregada do cliente < meta",
}


# ---------------------------------------------------------------------------
# 2. Dados fictícios de Telecom B2B
# ---------------------------------------------------------------------------
INCIDENTS = {
    "INC-001": {
        "customer_id": "CLI-001",
        "circuit": "MPLS-SP-0001",
        "status": "Degradado",
        "open": True,
        "packet_loss_percent": 15.0,
        "latency_ms": 180,
        "jitter_ms": 35,
        "link_utilization_percent": 98,
        "downtime_minutes": 50,
    },
    "INC-002": {
        "customer_id": "CLI-002",
        "circuit": "SDWAN-RJ-0042",
        "status": "Monitorando",
        "open": True,
        "packet_loss_percent": 0.2,
        "latency_ms": 45,
        "jitter_ms": 5,
        "link_utilization_percent": 62,
        "downtime_minutes": 5,
    },
    "INC-003": {
        "customer_id": "CLI-001",
        "circuit": "IPDED-BH-0007",
        "status": "Indisponível",
        "open": False,
        "packet_loss_percent": 100.0,
        "latency_ms": 0,      # sem tráfego: não é medição válida (R5)
        "jitter_ms": 0,       # sem tráfego: não é medição válida (R5)
        "link_utilization_percent": 0,
        "downtime_minutes": 240,
    },
}

SLA_CONTRACTS = {
    "CLI-001": {
        "customer_name": "Empresa Fictícia Alfa Ltda.",
        "availability_target_percent": 99.9,
        "max_latency_ms": 100,
        "max_packet_loss_percent": 1.0,
        "max_jitter_ms": 20,
        "period_minutes": 43200,  # 30 dias
    },
    "CLI-002": {
        "customer_name": "Empresa Fictícia Beta S.A.",
        "availability_target_percent": 99.5,
        "max_latency_ms": 80,
        "max_packet_loss_percent": 0.5,
        "max_jitter_ms": 15,
        "period_minutes": 43200,
    },
}

INCIDENT_ID_PATTERN = re.compile(r"^INC-\d{3}$")
CUSTOMER_ID_PATTERN = re.compile(r"^CLI-\d{3}$")


# ---------------------------------------------------------------------------
# 3. Funções auxiliares puras (testáveis sem API)
# ---------------------------------------------------------------------------
def _to_json(data: dict | list) -> str:
    return json.dumps(data, ensure_ascii=False)


def _find_incident(incident_id: str) -> dict:
    incident_id = incident_id.strip().upper()
    if not INCIDENT_ID_PATTERN.match(incident_id):
        raise ToolError(f"ID de incidente inválido: '{incident_id}'. Formato esperado: INC-000.")
    if incident_id not in INCIDENTS:
        raise ToolError(f"Incidente {incident_id} não encontrado.")
    return {"incident_id": incident_id, **INCIDENTS[incident_id]}


def _find_sla(customer_id: str) -> dict:
    customer_id = customer_id.strip().upper()
    if not CUSTOMER_ID_PATTERN.match(customer_id):
        raise ToolError(f"ID de cliente inválido: '{customer_id}'. Formato esperado: CLI-000.")
    if customer_id not in SLA_CONTRACTS:
        raise ToolError(f"Contrato de SLA do cliente {customer_id} não encontrado.")
    return {"customer_id": customer_id, **SLA_CONTRACTS[customer_id]}


def compute_availability(total_minutes: float, downtime_minutes: float) -> float:
    """Mesmas regras de tools.py:calculate_availability."""
    if total_minutes <= 0:
        raise ToolError("Período inválido: total_minutes deve ser maior que zero.")
    if not 0 <= downtime_minutes <= total_minutes:
        raise ToolError("Tempo de indisponibilidade inválido: deve estar entre 0 e total_minutes.")
    return round((total_minutes - downtime_minutes) / total_minutes * 100, 4)


def is_total_outage(incident: dict) -> bool:
    """R5: perda total de pacotes indica circuito indisponível."""
    return incident["packet_loss_percent"] >= TOTAL_OUTAGE_PACKET_LOSS


def aggregate_customer_availability(customer_id: str) -> dict:
    """R2/R3: disponibilidade agregada do cliente no período contratual."""
    sla = _find_sla(customer_id)
    customer_incidents = {
        inc_id: inc for inc_id, inc in INCIDENTS.items()
        if inc["customer_id"] == sla["customer_id"]
    }
    total_downtime = sum(inc["downtime_minutes"] for inc in customer_incidents.values())

    if total_downtime > sla["period_minutes"]:
        raise ToolError(
            f"Downtime somado ({total_downtime} min) excede o período contratual "
            f"({sla['period_minutes']} min); a premissa de não sobreposição é inconsistente."
        )

    availability = compute_availability(sla["period_minutes"], total_downtime)
    return {
        "customer_id": sla["customer_id"],
        "customer_name": sla["customer_name"],
        "period_minutes": sla["period_minutes"],
        "incidents_considered": {
            inc_id: inc["downtime_minutes"] for inc_id, inc in customer_incidents.items()
        },
        "total_downtime_minutes": total_downtime,
        "availability_percent": availability,
        "availability_target_percent": sla["availability_target_percent"],
        "meta_atendida": availability >= sla["availability_target_percent"],
        "premissas": AGGREGATION_ASSUMPTIONS,
    }


def _check(value: float, limit: float, violated: bool) -> dict:
    return {"valor": value, "limite": limit, "aplicavel": True, "violado": violated}


def _not_applicable(limit: float, reason: str) -> dict:
    return {"valor": None, "limite": limit, "aplicavel": False, "violado": None, "motivo": reason}


def evaluate_compliance(incident_id: str) -> dict:
    """Compara, de forma determinística, as métricas do incidente com o SLA."""
    incident = _find_incident(incident_id)
    sla = _find_sla(incident["customer_id"])
    aggregated = aggregate_customer_availability(incident["customer_id"])
    incident_availability = compute_availability(sla["period_minutes"], incident["downtime_minutes"])

    outage = is_total_outage(incident)
    outage_reason = "Circuito totalmente indisponível (perda de 100%): sem medição válida."

    checks = {
        "packet_loss_percent": _check(
            incident["packet_loss_percent"],
            sla["max_packet_loss_percent"],
            incident["packet_loss_percent"] > sla["max_packet_loss_percent"],
        ),
        "latency_ms": (
            _not_applicable(sla["max_latency_ms"], outage_reason) if outage else _check(
                incident["latency_ms"],
                sla["max_latency_ms"],
                incident["latency_ms"] > sla["max_latency_ms"],
            )
        ),
        "jitter_ms": (
            _not_applicable(sla["max_jitter_ms"], outage_reason) if outage else _check(
                incident["jitter_ms"],
                sla["max_jitter_ms"],
                incident["jitter_ms"] > sla["max_jitter_ms"],
            )
        ),
        "availability_percent": _check(
            aggregated["availability_percent"],
            sla["availability_target_percent"],
            not aggregated["meta_atendida"],
        ),
    }
    violations = [name for name, c in checks.items() if c["aplicavel"] and c["violado"]]
    not_applicable = [name for name, c in checks.items() if not c["aplicavel"]]

    return {
        "incident_id": incident["incident_id"],
        "customer_id": incident["customer_id"],
        "customer_name": sla["customer_name"],
        "period_minutes": sla["period_minutes"],
        "checks": checks,
        "violations": violations,
        "nao_aplicaveis": not_applicable,
        "criterios": COMPARISON_CRITERIA,
        "disponibilidade": {
            "incidente_isolado_percent": incident_availability,
            "cliente_agregada_percent": aggregated["availability_percent"],
            "base_do_veredito": "cliente_agregada",
            "incidentes_considerados": aggregated["incidents_considered"],
            "premissas": AGGREGATION_ASSUMPTIONS,
        },
        "veredito": "SLA violado" if violations else "Dentro do SLA",
    }


# ---------------------------------------------------------------------------
# 4. Ferramentas expostas ao Claude (@beta_tool gera o schema da assinatura)
# ---------------------------------------------------------------------------
@beta_tool
def get_incident(incident_id: str) -> str:
    """Consulta os indicadores de rede de um incidente de Telecom B2B.

    Args:
        incident_id: Identificador do incidente no formato INC-000, por exemplo INC-001.
    """
    return _to_json(_find_incident(incident_id))


@beta_tool
def list_open_incidents(customer_id: str = "") -> str:
    """Lista os incidentes abertos, opcionalmente filtrados por cliente.

    Args:
        customer_id: Identificador do cliente no formato CLI-000. Vazio lista todos.
    """
    customer_id = customer_id.strip().upper()
    if customer_id and not CUSTOMER_ID_PATTERN.match(customer_id):
        raise ToolError(f"ID de cliente inválido: '{customer_id}'. Formato esperado: CLI-000.")

    result = [
        {"incident_id": inc_id, "customer_id": inc["customer_id"], "status": inc["status"]}
        for inc_id, inc in INCIDENTS.items()
        if inc["open"] and (not customer_id or inc["customer_id"] == customer_id)
    ]
    return _to_json(result)


@beta_tool
def get_sla(customer_id: str) -> str:
    """Consulta os requisitos contratuais de SLA de um cliente B2B.

    Args:
        customer_id: Identificador do cliente no formato CLI-000, por exemplo CLI-001.
    """
    return _to_json(_find_sla(customer_id))


@beta_tool
def calculate_availability(total_minutes: float, downtime_minutes: float) -> str:
    """Calcula a disponibilidade percentual de um serviço no período.

    Args:
        total_minutes: Duração total do período em minutos (ex.: 43200 para 30 dias).
        downtime_minutes: Minutos de indisponibilidade no período.
    """
    return _to_json({"availability_percent": compute_availability(total_minutes, downtime_minutes)})


@beta_tool
def get_customer_availability(customer_id: str) -> str:
    """Calcula a disponibilidade agregada de um cliente no período contratual.

    Soma o downtime de todos os incidentes do cliente e informa as premissas
    usadas (mesmo período, sem sobreposição, sem manutenção programada).

    Args:
        customer_id: Identificador do cliente no formato CLI-000, por exemplo CLI-001.
    """
    return _to_json(aggregate_customer_availability(customer_id))


@beta_tool
def check_sla_compliance(incident_id: str) -> str:
    """Compara as métricas de um incidente com o SLA do cliente e indica cada violação.

    Use esta ferramenta para conclusões sobre conformidade; ela faz os cálculos
    de forma determinística e retorna período, cliente, critérios, métricas não
    aplicáveis e as disponibilidades por incidente e agregada por cliente.

    Args:
        incident_id: Identificador do incidente no formato INC-000, por exemplo INC-001.
    """
    return _to_json(evaluate_compliance(incident_id))


TOOLS = [
    get_incident,
    list_open_incidents,
    get_sla,
    calculate_availability,
    get_customer_availability,
    check_sla_compliance,
]

SYSTEM_PROMPT = (
    "Você é um analista de NOC de uma operadora de Telecom B2B. "
    "Use exclusivamente os dados retornados pelas ferramentas; se uma ferramenta "
    "retornar erro ou um dado não existir, diga isso em vez de supor valores. "
    "Para conclusões sobre SLA, use check_sla_compliance. "
    "Diferencie a disponibilidade do incidente isolado da disponibilidade agregada "
    "do cliente, cite as premissas da agregação e as métricas não aplicáveis. "
    "Responda em português do Brasil, em até 150 palavras, com: diagnóstico, "
    "métricas violadas e próxima ação recomendada."
)


# ---------------------------------------------------------------------------
# 5. Tool Runner
# ---------------------------------------------------------------------------
def build_runner(client: anthropic.Anthropic, question: str):
    """Cria o Tool Runner, que automatiza o Agent Loop."""
    return client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        tools=TOOLS,
        messages=[{"role": "user", "content": question}],
        max_iterations=MAX_ITERATIONS,
        output_config={"effort": EFFORT},
    )


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    return (
        input_tokens * PRICE_INPUT_PER_MTOK + output_tokens * PRICE_OUTPUT_PER_MTOK
    ) / 1_000_000


def run(client: anthropic.Anthropic, question: str) -> None:
    runner = build_runner(client, question)
    total_input = total_output = 0
    last_message = None

    try:
        # Cada iteração = 1 chamada à API; o runner executa as ferramentas
        # pedidas e envia os tool_result automaticamente.
        for step, message in enumerate(runner, start=1):
            last_message = message
            total_input += message.usage.input_tokens
            total_output += message.usage.output_tokens

            print(f"\nEtapa: {step}")
            print("Stop Reason:", message.stop_reason)
            print("Input Tokens:", message.usage.input_tokens)
            print("Output Tokens:", message.usage.output_tokens)

            for block in message.content:
                if block.type == "tool_use":
                    print(f"Ferramenta solicitada: {block.name} {json.dumps(block.input, ensure_ascii=False)}")
    finally:
        runner.close()  # evita que uma chamada de ferramenta pendente seja executada

    print("\n" + "=" * 60)
    if last_message is None:
        print("Nenhuma resposta recebida.")
    elif last_message.stop_reason == "end_turn":
        for block in last_message.content:
            if block.type == "text":
                print(block.text)
    elif last_message.stop_reason == "refusal":
        details = last_message.stop_details
        category = details.category if details else None
        print(f"Solicitação recusada pelo modelo (categoria: {category}).")
    elif last_message.stop_reason == "tool_use":
        print(f"Limite de {MAX_ITERATIONS} iterações atingido antes da resposta final.")
    else:
        print(f"Execução encerrada com stop_reason={last_message.stop_reason}.")

    print("=" * 60)
    print(f"Tokens totais: entrada={total_input} saída={total_output}")
    print(f"Custo estimado: US$ {estimate_cost(total_input, total_output):.6f}")


def create_client() -> anthropic.Anthropic:
    """Carrega as credenciais da pasta deste arquivo; a chave nunca é impressa."""
    load_dotenv(ENV_PATH, override=True)
    return anthropic.Anthropic(
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        max_retries=MAX_RETRIES,
    )


def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or DEFAULT_QUESTION
    client = create_client()

    print("Pergunta:", question)
    try:
        run(client, question)
    except anthropic.AuthenticationError:
        print("Falha de autenticação: verifique a credencial configurada.")
    except anthropic.RateLimitError:
        print("Limite de requisições atingido. Nenhuma nova tentativa foi feita.")
    except anthropic.APIStatusError as error:
        print(f"Erro da API ({error.status_code}): {error.message}")
    except anthropic.APIConnectionError:
        print("Erro de conexão com a API. Nenhuma nova tentativa foi feita.")


if __name__ == "__main__":
    main()
