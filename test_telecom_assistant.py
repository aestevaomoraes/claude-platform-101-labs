"""Testes locais do Telecom Operations Assistant.

Nenhum teste chama a API, cria cliente real ou lê credenciais.

Execução:
    .venv\\Scripts\\python.exe -m unittest test_telecom_assistant -v
"""

import importlib
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

from anthropic.lib.tools import ToolError

import telecom_assistant as ta


def _compliance(incident_id: str) -> dict:
    return json.loads(ta.check_sla_compliance.call({"incident_id": incident_id}))


class TestImportSeguro(unittest.TestCase):
    def test_import_nao_cria_cliente_nem_carrega_credenciais(self):
        original = sys.modules.pop("telecom_assistant", None)
        try:
            with mock.patch("anthropic.Anthropic") as fake_client, \
                 mock.patch("dotenv.load_dotenv") as fake_dotenv:
                importlib.import_module("telecom_assistant")
            fake_client.assert_not_called()
            fake_dotenv.assert_not_called()
        finally:
            sys.modules["telecom_assistant"] = original


class TestConfiguracao(unittest.TestCase):
    def test_limites_mantidos(self):
        self.assertEqual(ta.MODEL, "claude-haiku-5-5")
        self.assertEqual(ta.MAX_ITERATIONS, 5)
        self.assertEqual(ta.MAX_TOKENS, 2048)
        self.assertEqual(ta.MAX_RETRIES, 0)

    def test_env_relativo_ao_arquivo(self):
        expected = Path(ta.__file__).resolve().parent / ".env.local"
        self.assertEqual(ta.ENV_PATH, expected)
        self.assertTrue(ta.ENV_PATH.is_absolute())

    def test_create_client_usa_caminho_e_sem_retries(self):
        with mock.patch.object(ta, "load_dotenv") as fake_dotenv, \
             mock.patch.object(ta.anthropic, "Anthropic") as fake_client:
            ta.create_client()
        fake_dotenv.assert_called_once_with(ta.ENV_PATH, override=True)
        self.assertEqual(fake_client.call_args.kwargs["max_retries"], 0)


class TestSchemas(unittest.TestCase):
    EXPECTED_REQUIRED = {
        "get_incident": ["incident_id"],
        "list_open_incidents": [],
        "get_sla": ["customer_id"],
        "calculate_availability": ["total_minutes", "downtime_minutes"],
        "get_customer_availability": ["customer_id"],
        "check_sla_compliance": ["incident_id"],
    }

    def test_ferramentas_registradas(self):
        names = [tool.to_dict()["name"] for tool in ta.TOOLS]
        self.assertEqual(sorted(names), sorted(self.EXPECTED_REQUIRED))

    def test_schema_de_cada_ferramenta(self):
        for tool in ta.TOOLS:
            schema = tool.to_dict()
            with self.subTest(tool=schema["name"]):
                self.assertTrue(schema.get("description"))
                input_schema = schema["input_schema"]
                self.assertEqual(input_schema["type"], "object")
                self.assertEqual(
                    sorted(input_schema.get("required", [])),
                    sorted(self.EXPECTED_REQUIRED[schema["name"]]),
                )


class TestFerramentas(unittest.TestCase):
    def test_get_incident(self):
        data = json.loads(ta.get_incident.call({"incident_id": "INC-001"}))
        self.assertEqual(data["customer_id"], "CLI-001")
        self.assertEqual(data["packet_loss_percent"], 15.0)

    def test_get_incident_normaliza_id(self):
        data = json.loads(ta.get_incident.call({"incident_id": " inc-002 "}))
        self.assertEqual(data["incident_id"], "INC-002")

    def test_get_sla(self):
        data = json.loads(ta.get_sla.call({"customer_id": "CLI-002"}))
        self.assertEqual(data["max_latency_ms"], 80)

    def test_list_open_incidents(self):
        todos = json.loads(ta.list_open_incidents.call({}))
        self.assertEqual({i["incident_id"] for i in todos}, {"INC-001", "INC-002"})
        cli1 = json.loads(ta.list_open_incidents.call({"customer_id": "CLI-001"}))
        self.assertEqual([i["incident_id"] for i in cli1], ["INC-001"])

    def test_calculate_availability(self):
        data = json.loads(ta.calculate_availability.call(
            {"total_minutes": 43200, "downtime_minutes": 60}
        ))
        self.assertEqual(data["availability_percent"], 99.8611)


class TestDisponibilidade(unittest.TestCase):
    def test_agregada_cli001_soma_incidentes(self):
        data = json.loads(ta.get_customer_availability.call({"customer_id": "CLI-001"}))
        self.assertEqual(data["incidents_considered"], {"INC-001": 50, "INC-003": 240})
        self.assertEqual(data["total_downtime_minutes"], 290)
        self.assertEqual(data["period_minutes"], 43200)
        # (43200 - 290) / 43200 = 99,3287%
        self.assertEqual(data["availability_percent"], 99.3287)
        self.assertFalse(data["meta_atendida"])

    def test_agregada_cli002_atende_meta(self):
        data = json.loads(ta.get_customer_availability.call({"customer_id": "CLI-002"}))
        self.assertEqual(data["total_downtime_minutes"], 5)
        self.assertEqual(data["availability_percent"], 99.9884)
        self.assertTrue(data["meta_atendida"])

    def test_premissas_explicitas(self):
        data = json.loads(ta.get_customer_availability.call({"customer_id": "CLI-001"}))
        texto = " ".join(data["premissas"]).lower()
        self.assertIn("mesmo período", texto)
        self.assertIn("não se sobrepõem", texto)
        self.assertIn("não foram verificadas", texto)

    def test_incidente_isolado_diferente_da_agregada(self):
        disp = _compliance("INC-001")["disponibilidade"]
        self.assertEqual(disp["incidente_isolado_percent"], 99.8843)
        self.assertEqual(disp["cliente_agregada_percent"], 99.3287)
        self.assertEqual(disp["base_do_veredito"], "cliente_agregada")

    def test_downtime_somado_maior_que_periodo(self):
        com_excesso = {
            **ta.INCIDENTS,
            "INC-004": {**ta.INCIDENTS["INC-001"], "downtime_minutes": 43200},
        }
        with mock.patch.dict(ta.INCIDENTS, com_excesso):
            with self.assertRaises(ToolError):
                ta.aggregate_customer_availability("CLI-001")


class TestCompliance(unittest.TestCase):
    def test_retorno_tem_periodo_cliente_e_criterios(self):
        data = _compliance("INC-001")
        self.assertEqual(data["period_minutes"], 43200)
        self.assertEqual(data["customer_name"], "Empresa Fictícia Alfa Ltda.")
        self.assertEqual(set(data["criterios"]), set(data["checks"]))
        self.assertIn("> limite", data["criterios"]["latency_ms"])
        self.assertIn("< meta", data["criterios"]["availability_percent"])

    def test_inc001_violado(self):
        data = _compliance("INC-001")
        self.assertEqual(data["veredito"], "SLA violado")
        self.assertEqual(
            set(data["violations"]),
            {"packet_loss_percent", "latency_ms", "jitter_ms", "availability_percent"},
        )
        self.assertEqual(data["nao_aplicaveis"], [])

    def test_inc002_conforme(self):
        data = _compliance("INC-002")
        self.assertEqual(data["veredito"], "Dentro do SLA")
        self.assertEqual(data["violations"], [])

    def test_inc003_latencia_e_jitter_nao_aplicaveis(self):
        data = _compliance("INC-003")
        self.assertEqual(set(data["nao_aplicaveis"]), {"latency_ms", "jitter_ms"})
        for metric in ("latency_ms", "jitter_ms"):
            check = data["checks"][metric]
            self.assertFalse(check["aplicavel"])
            self.assertIsNone(check["valor"])
            self.assertIsNone(check["violado"])
            self.assertIn("motivo", check)
        self.assertEqual(
            set(data["violations"]), {"packet_loss_percent", "availability_percent"}
        )

    def test_valor_igual_ao_limite_e_conforme(self):
        no_limite = {**ta.INCIDENTS["INC-002"], "latency_ms": 80}
        with mock.patch.dict(ta.INCIDENTS, {"INC-002": no_limite}):
            data = _compliance("INC-002")
        self.assertFalse(data["checks"]["latency_ms"]["violado"])


class TestErros(unittest.TestCase):
    def test_incidente_inexistente(self):
        with self.assertRaises(ToolError):
            ta.get_incident.call({"incident_id": "INC-999"})

    def test_incidente_mal_formatado(self):
        with self.assertRaises(ToolError):
            ta.get_incident.call({"incident_id": "abc; rm -rf"})

    def test_cliente_inexistente(self):
        with self.assertRaises(ToolError):
            ta.get_sla.call({"customer_id": "CLI-999"})
        with self.assertRaises(ToolError):
            ta.get_customer_availability.call({"customer_id": "CLI-999"})

    def test_downtime_maior_que_total(self):
        with self.assertRaises(ToolError):
            ta.calculate_availability.call({"total_minutes": 100, "downtime_minutes": 200})

    def test_periodo_invalido(self):
        with self.assertRaises(ToolError):
            ta.compute_availability(0, 0)


def _fake_message(stop_reason: str, content=None, stop_details=None):
    message = mock.MagicMock(stop_reason=stop_reason, content=content or [], stop_details=stop_details)
    message.usage.input_tokens = 100
    message.usage.output_tokens = 20
    return message


def _run_with(messages) -> tuple[mock.MagicMock, str]:
    fake_runner = mock.MagicMock()
    fake_runner.__iter__.return_value = iter(messages)
    fake_client = mock.MagicMock()
    fake_client.beta.messages.tool_runner.return_value = fake_runner
    with mock.patch("builtins.print") as fake_print:
        ta.run(fake_client, "Pergunta de teste")
    printed = " ".join(str(c.args[0]) for c in fake_print.call_args_list if c.args)
    return fake_runner, printed


class TestRunnerSemRede(unittest.TestCase):
    def test_build_runner_parametros(self):
        fake_client = mock.MagicMock()
        ta.build_runner(fake_client, "Pergunta de teste")

        kwargs = fake_client.beta.messages.tool_runner.call_args.kwargs
        self.assertEqual(kwargs["model"], "claude-haiku-5-5")
        self.assertEqual(kwargs["max_iterations"], 5)
        self.assertEqual(kwargs["max_tokens"], 2048)
        self.assertEqual(kwargs["output_config"], {"effort": ta.EFFORT})
        self.assertIs(kwargs["tools"], ta.TOOLS)
        self.assertEqual(kwargs["messages"][0]["content"], "Pergunta de teste")
        self.assertNotIn("fallbacks", kwargs)
        self.assertNotIn("tool_choice", kwargs)

    def test_run_fecha_runner_e_mostra_resposta(self):
        text_block = mock.MagicMock(type="text", text="Diagnóstico fictício.")
        runner, printed = _run_with([_fake_message("end_turn", [text_block])])
        runner.close.assert_called_once()
        self.assertIn("Diagnóstico fictício.", printed)

    def test_run_limite_de_iteracoes(self):
        runner, printed = _run_with([_fake_message("tool_use")])
        runner.close.assert_called_once()
        self.assertIn("Limite de 5 iterações", printed)

    def test_run_recusa(self):
        details = mock.MagicMock(category="cyber")
        _, printed = _run_with([_fake_message("refusal", stop_details=details)])
        self.assertIn("recusada", printed)
        self.assertIn("cyber", printed)

    def test_run_sem_resposta(self):
        _, printed = _run_with([])
        self.assertIn("Nenhuma resposta recebida.", printed)

    def test_estimativa_de_custo(self):
        # 1M entrada + 1M saída no Haiku 5.5 = 0,10 + 0,50
        self.assertAlmostEqual(ta.estimate_cost(1_000_000, 1_000_000), 0.60)


if __name__ == "__main__":
    unittest.main()
