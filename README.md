# Claude Platform 101 — Claude Academy

Hands-on labs exploring the Claude API with the official Anthropic Python SDK, applied to a
**fictitious Telecom B2B operations** scenario. The labs build from a single API call up to an
agent that uses the SDK's **Tool Runner** to check incidents against SLA contracts with
deterministic Python calculations.

> **All operational data in this repository is fictitious.** Incident IDs, customers, circuits,
> metrics and SLA contracts are invented for learning purposes.

> **Educational labs, not production software.** The labs are deliberately linear scripts meant
> to show one concept at a time. The featured project, the Telecom Operations Assistant, has
> configuration, error handling and automated tests, but it still runs on in-memory sample data
> and has not been hardened for production use.

Code comments, prompts and model outputs are in Brazilian Portuguese; this README is in English.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Business Context — Telecom B2B Operations](#2-business-context--telecom-b2b-operations)
3. [Technical Skills Demonstrated](#3-technical-skills-demonstrated)
4. [Technology Stack](#4-technology-stack)
5. [Repository Structure](#5-repository-structure)
6. [Learning Journey — Claude Platform 101 Labs](#6-learning-journey--claude-platform-101-labs)
7. [Featured Project — Telecom Operations Assistant](#7-featured-project--telecom-operations-assistant)
8. [Architecture Diagram](#8-architecture-diagram)
9. [Agent Workflow and Tool Runner](#9-agent-workflow-and-tool-runner)
10. [Business Rules and SLA Calculations](#10-business-rules-and-sla-calculations)
11. [Example Operational Analysis](#11-example-operational-analysis)
12. [Automated Testing — 32 Passing Tests](#12-automated-testing--32-passing-tests)
13. [Installation and Configuration](#13-installation-and-configuration)
14. [Security and Credential Management](#14-security-and-credential-management)
15. [Token Usage and Cost Management](#15-token-usage-and-cost-management)
16. [Known Limitations](#16-known-limitations)
17. [Future Improvements](#17-future-improvements)
18. [Acknowledgments](#18-acknowledgments)
19. [License](#19-license)

---

## 1. Project Overview

The repository has two parts:

| Part | What it is | Files |
|---|---|---|
| **Learning labs** | Ten short scripts. Each one shows a single Claude Platform feature: Messages API, model comparison, tool use, adaptive thinking, web search, Agent Skills, MCP connector, prompt caching and Managed Agents. | `main.py` … `managed_agent.py` |
| **Featured project** | The Telecom Operations Assistant, a small agent that analyzes network incidents against SLA contracts. It uses the SDK Tool Runner, six typed tools, deterministic business rules and a unit test suite that runs without API calls. | `telecom_assistant.py`, `test_telecom_assistant.py` |

## 2. Business Context — Telecom B2B Operations

B2B telecom providers sell connectivity (MPLS, SD-WAN, dedicated IP) under contracts with
**Service Level Agreements**. A NOC (Network Operations Center) analyst who handles an incident
usually has to answer three questions:

1. What do the network indicators show (packet loss, latency, jitter, link utilization, downtime)?
2. Which contractual limits were breached for this customer?
3. What is the customer's availability over the contractual period, compared with the target?

The featured project automates the lookup and comparison steps. The model chooses which tools to
call and writes the final analysis. All arithmetic and every compliance verdict are computed in
Python, so the numbers do not depend on the model.

## 3. Technical Skills Demonstrated

| Area | Evidence in the code |
|---|---|
| LLM API integration | Messages API calls, system prompts, token usage reporting (`main.py`, `compare.py`) |
| Tool use / function calling | Manual agent loop with `tool_use` / `tool_result` handling (`agent.py`, `tools.py`) |
| Agent orchestration | SDK Tool Runner with an iteration cap (`telecom_assistant.py`) |
| Reasoning controls | Adaptive thinking with summarized display and the `effort` parameter (`thinking.py`) |
| Server-side tools | Web search with a usage cap (`builtin_tools.py`), code execution with a custom Agent Skill (`skills.py`) |
| External integrations | MCP connector with an allow-list of read-only tools (`mcp_client.py`) |
| Context and cost optimization | On-demand context selection and prompt caching metrics (`context_management.py`) |
| Hosted agents | Managed Agents: agent, environment, session and event stream (`managed_agent.py`) |
| Operations analytics | Per-incident vs. per-customer availability, SLA threshold checks, not-applicable metrics (`telecom_assistant.py`) |
| Software quality | Input validation, typed tool schemas, layered exception handling, 32 offline unit tests |
| Security hygiene | Credentials only from environment variables, `.env.example`, a `.gitignore` covering secrets |

## 4. Technology Stack

| Component | Version / detail |
|---|---|
| Language | Python 3.10+ (developed and tested on Python 3.13) |
| Claude SDK | `anthropic==2.21.0` |
| Configuration | `python-dotenv==1.2.4` |
| Testing | `unittest` and `unittest.mock` (standard library) |
| Models used | `claude-haiku-5-5` (featured project), `claude-sonnet-5-5`, `claude-opus-5`, `claude-haiku-4-5` (labs) |
| Optional integration | Linear MCP server (`mcp_client.py` only) |

## 5. Repository Structure

```text
claude-platform-101-labs/
├── main.py                       # Lab: first Messages API call
├── compare.py                    # Lab: same prompt on two models
├── agent.py                      # Lab: manual agent loop, one tool
├── tools.py                      # Lab: manual agent loop, tool registry
├── thinking.py                   # Lab: adaptive thinking
├── builtin_tools.py              # Lab: server-side web search
├── skills.py                     # Lab: custom Agent Skill + code execution
├── telecom-incident-reviewer/
│   └── SKILL.md                  # Skill instructions used by skills.py
├── mcp_client.py                 # Lab: MCP connector (Linear)
├── context_management.py         # Lab: context selection + prompt caching
├── managed_agent.py              # Lab: Managed Agents session
├── telecom_assistant.py          # Featured project: Tool Runner agent
├── test_telecom_assistant.py     # 32 offline unit tests
├── requirements.txt
├── .env.example                  # Variable names only, no values
├── .gitignore
├── LICENSE                       # MIT
└── README.md
```

## 6. Learning Journey — Claude Platform 101 Labs

The labs are listed in the order they were built. Each one adds a single concept to the previous ones.

| # | File | Concept | Model | Side effects when run |
|---|---|---|---|---|
| 1 | `main.py` | Messages API basics, system prompt, token usage | `claude-haiku-4-5` | 1 API call |
| 2 | `compare.py` | Same prompt on two models, latency comparison | `claude-haiku-5-5`, `claude-sonnet-5-5` | 2 API calls |
| 3 | `agent.py` | Manual agent loop, one tool, loop cap of 2 | `claude-haiku-5-5` | Up to 2 API calls |
| 4 | `tools.py` | Three tools, tool registry, `is_error` results, loop cap of 3 | `claude-haiku-5-5` | Up to 3 API calls |
| 5 | `thinking.py` | Adaptive thinking, summarized reasoning, `effort="low"` | `claude-opus-5` | 1 API call |
| 6 | `builtin_tools.py` | Server-side web search with `max_uses=1`, citations | `claude-sonnet-5-5` | 1 API call + web search |
| 7 | `skills.py` | Uploads a custom Agent Skill and runs it with code execution | `claude-sonnet-5-5` | **Creates a Skill in your account on every run** |
| 8 | `mcp_client.py` | MCP connector with only `list_issues` / `get_issue` enabled | `claude-sonnet-5-5` | Needs a Linear MCP token; reads from your Linear workspace |
| 9 | `context_management.py` | On-demand context selection, prompt caching metrics | `claude-sonnet-5-5` | 1 API call |
| 10 | `managed_agent.py` | Managed Agents: agent, cloud environment with limited networking, session, event stream | `claude-sonnet-5-5` | **Creates an agent, an environment and a session on every run** |
| 11 | `telecom_assistant.py` | SDK Tool Runner, deterministic SLA rules, tests | `claude-haiku-5-5` | Up to 5 API calls (only when run directly) |

> **Import side effects.** Labs 1–10 run at module level: **running or importing any of them calls
> the API right away** and incurs costs. Only `telecom_assistant.py` is safe to import; its
> client is created inside `main()`.

> **Remote resources.** `skills.py` and `managed_agent.py` create new resources on each run and do
> not reuse or delete them. Archive unused resources in the Claude Console. Do not publish their
> console output, because it contains account resource IDs.

## 7. Featured Project — Telecom Operations Assistant

`telecom_assistant.py` answers questions such as *"Analyze incident INC-001 for customer CLI-001
against the contracted SLA"*. It replaces the hand-written loop of labs 3–4 with
`client.beta.messages.tool_runner`, which sends requests, runs the requested tools and returns
their results until the model finishes or the iteration cap is reached.

**Tools exposed to the model** (defined with `@beta_tool`, so schemas are generated from the type
hints and docstrings):

| Tool | Input | Returns |
|---|---|---|
| `get_incident` | `incident_id` (`INC-000`) | Network indicators, status, customer, circuit |
| `list_open_incidents` | optional `customer_id` | Open incidents, optionally filtered by customer |
| `get_sla` | `customer_id` (`CLI-000`) | Contract limits and the contractual period |
| `calculate_availability` | `total_minutes`, `downtime_minutes` | Availability percentage |
| `get_customer_availability` | `customer_id` | Aggregated availability for the period, incidents considered, assumptions |
| `check_sla_compliance` | `incident_id` | Per-metric checks, violations, not-applicable metrics, criteria, both availability views, verdict |

**Sample data:** three incidents and two customers, all fictitious.

| Incident | Customer | Status | Packet loss | Latency | Jitter | Downtime |
|---|---|---|---|---|---|---|
| INC-001 | CLI-001 | Degraded, open | 15.0% | 180 ms | 35 ms | 50 min |
| INC-002 | CLI-002 | Monitoring, open | 0.2% | 45 ms | 5 ms | 5 min |
| INC-003 | CLI-001 | Unavailable, closed | 100.0% | 0 ms\* | 0 ms\* | 240 min |

\* Recorded as 0 because there was no traffic during the outage. Rule R5 treats these readings as
not applicable instead of compliant.

| Customer | Availability target | Max latency | Max packet loss | Max jitter | Period |
|---|---|---|---|---|---|
| CLI-001 | 99.9% | 100 ms | 1.0% | 20 ms | 43,200 min (30 days) |
| CLI-002 | 99.5% | 80 ms | 0.5% | 15 ms | 43,200 min (30 days) |

## 8. Architecture Diagram

```mermaid
flowchart LR
    U[User question<br/>CLI argument or default] --> M[main]
    M --> C[create_client<br/>loads .env.local next to the script<br/>max_retries = 0]
    C --> R[build_runner<br/>Tool Runner<br/>max_iterations = 5<br/>max_tokens = 2048]
    R <-->|Messages API| API[(Claude API<br/>claude-haiku-5-5)]
    R -->|executes tool calls| T[Six @beta_tool functions]
    T --> BR[Business rules<br/>R1–R5 in Python]
    BR --> D[(In-memory fictitious data<br/>INCIDENTS, SLA_CONTRACTS)]
    R --> O[Console output<br/>steps, tokens, final analysis,<br/>estimated cost]
```

## 9. Agent Workflow and Tool Runner

```mermaid
sequenceDiagram
    participant User
    participant App as telecom_assistant.py
    participant Runner as Tool Runner (SDK)
    participant Claude as Claude API
    participant Tools as Local tools

    User->>App: question
    App->>Runner: tool_runner(model, tools, max_iterations=5)
    loop until end_turn or 5 iterations
        Runner->>Claude: messages + tool schemas
        Claude-->>Runner: tool_use blocks (or final text)
        Runner->>Tools: run requested tools
        Tools-->>Runner: JSON result, or is_error on ToolError
    end
    Runner-->>App: final message
    App->>App: runner.close() in finally
    App-->>User: analysis, tokens, estimated cost
```

Key implementation choices:

- **Iteration cap.** `max_iterations=5` limits the number of API calls. If the cap is reached while
  the model still wants tools, the program says so instead of printing a partial answer.
- **Tool errors reach the model.** Invalid or unknown IDs raise `ToolError`; the Tool Runner
  returns them to the model as `is_error` results, and the system prompt tells the model not to
  guess missing data.
- **Stop reasons handled:** `end_turn` (print the answer), `refusal` (print the category),
  `tool_use` at the cap (warn), anything else (report it).
- **API errors** are caught from most to least specific: authentication, rate limit, other HTTP
  status errors, connection errors.
- **Cleanup.** `runner.close()` runs in a `finally` block, so a pending tool call is never executed
  after the loop exits.
- **Tool choice** stays `auto`; the system prompt steers the model towards `check_sla_compliance`.

## 10. Business Rules and SLA Calculations

All rules are implemented and documented at the top of `telecom_assistant.py` and are covered by tests.

| Rule | Definition |
|---|---|
| **R1. Per-incident availability** | `(period − incident downtime) / period × 100`. Shows the isolated impact of one incident. It is informational and does not decide the SLA on its own. |
| **R2. Aggregated customer availability** | `(period − sum of the customer's incident downtimes) / period × 100`. **This value decides the availability target**, because the contract is measured per customer per period. |
| **R3. Aggregation assumptions** | Listed below and returned by the tools with every result. |
| **R4. Comparison criteria** | Packet loss, latency and jitter are violated when the value is **greater than** the limit. Availability is violated when it is **lower than** the target. A value equal to the limit is compliant. |
| **R5. Not-applicable metrics** | With 100% packet loss the circuit is down and carries no traffic, so latency and jitter are reported as **not applicable** (`valor` and `violado` are `null`) instead of passing as zero. |

**Aggregation assumptions (R3).** The sample data has no incident timestamps, so these
assumptions are **declared, not verified**:

1. All incidents in the dataset belong to the same contractual period.
2. Incidents do not overlap in time, so their downtimes are summed.
3. There are no planned maintenance windows to exclude.
4. Only incidents recorded in the fictitious dataset are counted, including closed ones.

If the summed downtime ever exceeds the contractual period, the tool raises an error, because the
no-overlap assumption would then be inconsistent.

**Resulting values** (computed by the code and asserted in the tests):

| Incident | Per-incident availability | Customer aggregated availability | Violations | Not applicable | Verdict |
|---|---|---|---|---|---|
| INC-001 | 99.8843% | **99.3287%** (CLI-001: 50 + 240 = 290 min) | packet loss, latency, jitter, availability | — | SLA violated |
| INC-002 | 99.9884% | 99.9884% (CLI-002: 5 min) | — | — | Within SLA |
| INC-003 | 99.4444% | **99.3287%** (CLI-001: 290 min) | packet loss, availability | latency, jitter | SLA violated |

INC-001 on its own (99.8843%) is already below CLI-001's 99.9% target. Once INC-003 is added, the
aggregated value is 99.3287%, which better represents the customer's month.

## 11. Example Operational Analysis

### Deterministic tool output (current code, no API call)

Excerpt from `check_sla_compliance("INC-001")`. The field names are in Portuguese, as in the code:

```json
{
  "incident_id": "INC-001",
  "customer_id": "CLI-001",
  "customer_name": "Empresa Fictícia Alfa Ltda.",
  "period_minutes": 43200,
  "violations": ["packet_loss_percent", "latency_ms", "jitter_ms", "availability_percent"],
  "nao_aplicaveis": [],
  "disponibilidade": {
    "incidente_isolado_percent": 99.8843,
    "cliente_agregada_percent": 99.3287,
    "base_do_veredito": "cliente_agregada",
    "incidentes_considerados": { "INC-001": 50, "INC-003": 240 }
  },
  "veredito": "SLA violado"
}
```

For INC-003, latency is reported as not applicable:

```json
{ "valor": null, "limite": 100, "aplicavel": false, "violado": null,
  "motivo": "Circuito totalmente indisponível (perda de 100%): sem medição válida." }
```

### Recorded run against the API (before the latest refactoring)

> **Important:** the only real API run so far happened **before** the latest refactoring. At that
> time the assistant had five tools, no aggregated availability, no not-applicable rule and a
> 120-word answer limit. The figures below describe that earlier version, not the current one,
> which has not yet been run against the API.

| Item | Recorded value |
|---|---|
| Question | Default question (INC-001 / CLI-001 against the SLA) |
| Tools called | `check_sla_compliance`, `get_incident` (in parallel, first step) |
| Iterations | 2 of 5 |
| Tokens | 3,271 input / 809 output |
| Estimated cost | US$ 0.000732 |
| Final stop reason | `end_turn` |
| Outcome | Reported the four violations of that version with values matching the data, linked 98% link utilization to likely congestion, and recommended investigating capacity and notifying the customer. It also stated that the contractual period was not in the tool output, rather than assuming it. That gap led to adding `period_minutes` to the compliance result. |

## 12. Automated Testing — 32 Passing Tests

```bash
python -m unittest test_telecom_assistant -v
```

The tests make **no API calls**, create no real client and read no credentials. The SDK client,
the dotenv loader and the Tool Runner are replaced with `unittest.mock` where needed.

| Test class | Tests | What it covers |
|---|---|---|
| `TestImportSeguro` | 1 | Importing the module creates no client and loads no credentials |
| `TestConfiguracao` | 3 | Model, iteration, token and retry settings; `.env.local` path relative to the script; client created with `max_retries=0` |
| `TestSchemas` | 2 | All six tools registered; generated schemas have descriptions and correct required fields |
| `TestFerramentas` | 5 | Incident and SLA lookups, ID normalization, open-incident filter, availability formula |
| `TestDisponibilidade` | 5 | Aggregation for CLI-001 (290 min → 99.3287%) and CLI-002; assumptions present; per-incident vs. aggregated values; summed downtime above the period raises an error |
| `TestCompliance` | 5 | Period, customer and criteria in the output; INC-001 / INC-002 / INC-003 verdicts; latency and jitter not applicable on total outage; value equal to the limit is compliant |
| `TestErros` | 5 | Unknown or malformed IDs, invalid downtime and invalid period raise `ToolError` |
| `TestRunnerSemRede` | 6 | Runner parameters; final answer, iteration cap, refusal and empty-run paths; `close()` always called; cost estimate |

Last local result: `Ran 32 tests ... OK`.

## 13. Installation and Configuration

### Prerequisites

- Python 3.10 or newer
- An Anthropic API key from the [Claude Console](https://platform.claude.com/)
- Optional, for `mcp_client.py` only: a Linear MCP token

### Windows (PowerShell)

```powershell
git clone https://github.com/aestevaomoraes/claude-platform-101-labs.git
cd claude-platform-101-labs
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env.local
notepad .env.local   # fill in ANTHROPIC_API_KEY
```

### Linux and macOS

```bash
git clone https://github.com/aestevaomoraes/claude-platform-101-labs.git
cd claude-platform-101-labs
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env.local
nano .env.local      # fill in ANTHROPIC_API_KEY
```

### Run

```bash
# Offline tests (no API calls, no cost)
python -m unittest test_telecom_assistant -v

# Featured project with the default question (calls the API)
python telecom_assistant.py

# Featured project with a custom question (calls the API)
python telecom_assistant.py "Analise o incidente INC-003 do cliente CLI-001"
```

`telecom_assistant.py` loads `.env.local` from its own folder, so it can be run from any working
directory. The other labs load `.env.local` from the **current working directory** and must be run
from the repository root.

## 14. Security and Credential Management

- **No credentials in the source code.** Every lab reads `ANTHROPIC_API_KEY` (and `mcp_client.py`
  reads `LINEAR_MCP_TOKEN`) from the environment through `python-dotenv`. The key is never printed.
- **`.env.example`** lists the variable names with empty values. Copy it to `.env.local` and keep
  that file local.
- **`.gitignore`** excludes `.env`, `.env.*` (except `.env.example`), the virtual environment,
  bytecode, caches, logs, generated files (`incidents.csv`), IDE and OS files, and local Claude Code
  settings.
- **Least privilege in the labs:** web search capped at one use; the MCP toolset has every tool
  disabled except two read-only ones; the Managed Agents environment uses limited networking with no
  allowed hosts, no package managers, and web search and fetch disabled.
- **Tool input validation:** incident and customer IDs are checked with strict patterns before any
  lookup. The tools never touch the network, the file system or a shell.
- **Before publishing a fork:** run `git check-ignore -v .env.local` to confirm the file is ignored,
  and never commit console output from `skills.py` or `managed_agent.py` (it contains account
  resource IDs). If a key is ever exposed, revoke it in the Claude Console.

## 15. Token Usage and Cost Management

Every API call costs money. Labs 1–10 call the API as soon as they run.

Controls in the featured project:

| Control | Value | Purpose |
|---|---|---|
| `MODEL` | `claude-haiku-5-5` | Lowest-cost current model tier |
| `MAX_ITERATIONS` | 5 | Hard cap on API calls per run |
| `MAX_TOKENS` | 2048 | Cap on each response |
| `EFFORT` | `low` | Less thinking and fewer tokens |
| `MAX_RETRIES` | 0 | No automatic SDK retries, so a failure never repeats a paid call |
| Answer length | ≤ 150 words (system prompt) | Shorter final output |
| Cost report | Printed at the end | Sums input and output tokens across iterations |

The cost estimate uses the constants `PRICE_INPUT_PER_MTOK = 0.10` and `PRICE_OUTPUT_PER_MTOK =
0.50` (USD per million tokens, Claude Haiku 5.5 pricing for prompts up to 100K tokens). It does not
include prompt caching discounts or other pricing tiers. Check the official pricing page before
relying on it.

Lab-specific notes: `compare.py` uses `max_tokens=300`, which may truncate answers from models that
think by default. In `context_management.py` the cached system prompt is shorter than the minimum
cacheable size, so its cache metrics may show zero.

## 16. Known Limitations

- **Fictitious, static data.** Incidents and contracts are in-memory dictionaries; there is no
  database, monitoring feed or history across runs.
- **Aggregation assumptions are not verified.** Without timestamps, the shared period and the
  absence of overlap are only declared. Overlapping incidents would make availability look worse
  than it really is.
- **Closed incidents count toward the SLA.** INC-003 is closed but affected the period, so it is
  included. This is a modeling choice.
- **Not-applicable rule covers total outage only.** It applies at 100% packet loss; partial outages
  with unreliable readings are still evaluated normally.
- **Current version not yet validated against the API.** The refactored assistant passes all
  offline tests, but the model's behavior with the new tool and prompt has not been checked in a
  real run.
- **Single-run evidence.** The only recorded run is a single sample, so it does not show how
  consistently the model chooses tools.
- **No retries.** With `MAX_RETRIES = 0`, a transient network or API error ends the run.
- **Labs are not modular.** Labs 1–10 have no `main()` guard and no tests, by design, to stay
  readable as tutorials.
- **Resource reuse.** `skills.py` and `managed_agent.py` create new remote resources on every run.
- **Beta features.** The Tool Runner, MCP connector and Managed Agents are beta SDK features;
  their interfaces may change in future SDK versions. This code was verified against
  `anthropic==2.21.0` only.

## 17. Future Improvements

- Add incident timestamps to verify the aggregation assumptions and merge overlapping downtime.
- Load incidents from a CSV file and add operations KPIs such as MTTR, incidents by status and
  availability per customer.
- Reuse agents, environments and Skills through optional environment variables instead of creating
  them on every run.
- Add `if __name__ == "__main__":` guards to the labs and fix the `compare.py` and
  `context_management.py` notes above.
- Add a GitHub Actions workflow that runs the offline test suite on every push.
- Update server tool versions (`code_execution_20260521`, `web_search_20260318`).

## 18. Acknowledgments

These labs were built while studying the **Anthropic Claude Academy** material on the Claude
Platform. Thanks to Anthropic for the course content, the documentation and the Python SDK.

This is an independent learning project. It is not affiliated with or endorsed by Anthropic.
"Claude" and "Anthropic" are trademarks of Anthropic, PBC.

## 19. License

This project is licensed under the [MIT License](LICENSE).

The license covers the code and documentation in this repository. It does not grant any rights to
Anthropic's trademarks, services or SDK, which have their own terms. Using the Claude API requires
your own Anthropic account and is subject to Anthropic's terms and pricing.
