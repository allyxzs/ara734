import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from testes_carga.core import (CONFIG_DEMO, grafico_svg, normalizar_config,
                               percentil, relatorio_demo, simular,
                               varredura_saturacao)
from testes_carga.server import criar_servidor

RAIZ = os.path.join(os.path.dirname(__file__), "..")


class TestSimulador(unittest.TestCase):
    def test_demo_exata_e_deterministica(self):
        rel = relatorio_demo()
        self.assertEqual(rel["requisicoes"], 7105)
        self.assertEqual(rel["erro_pct"], 0.0)
        self.assertEqual(rel["latencia_ms"]["p95"], 83.3)
        self.assertEqual(rel["throughput_rps"], 139.5)
        self.assertEqual(rel["utilizacao_pct"], 67.0)
        self.assertEqual(simular(CONFIG_DEMO)["latencia_ms"], rel["latencia_ms"])

    def test_saturacao_da_demo(self):
        sat = relatorio_demo()["saturacao"]
        self.assertEqual(sat["ponto_saturacao_usuarios"], 327)
        usuarios = [c["usuarios"] for c in sat["cenarios"]]
        self.assertEqual(usuarios, [30, 49, 79, 127, 204, 327])
        # throughput achata enquanto o p95 explode: assinatura da saturação
        self.assertLess(sat["cenarios"][-1]["throughput_rps"]
                        - sat["cenarios"][-2]["throughput_rps"], 5)
        self.assertGreater(sat["cenarios"][-1]["p95"], 10 * sat["cenarios"][0]["p95"])

    def test_percentil_nearest_rank(self):
        self.assertEqual(percentil([], 95), 0.0)
        self.assertEqual(percentil([10, 20, 30, 40], 50), 20)
        self.assertEqual(percentil(list(range(1, 101)), 99), 99)
        self.assertEqual(percentil([5], 50), 5)

    def test_sobrecarga_gera_timeout_e_fila(self):
        rel = simular({"usuarios": 2000, "trabalhadores": 2, "servico_ms": 100,
                       "think_ms": 100, "fila_max": 10, "timeout_ms": 300,
                       "duracao_seg": 20, "ramp_seg": 2})
        self.assertGreater(rel["erros_fila_cheia"], 0)
        self.assertGreater(rel["erro_pct"], 50)
        self.assertIn("limite", rel["veredito"])

    def test_mais_trabalhadores_menos_latencia(self):
        base = {"usuarios": 300, "servico_ms": 50, "think_ms": 500,
                "duracao_seg": 30, "ramp_seg": 5}
        poucos = simular(dict(base, trabalhadores=4))
        muitos = simular(dict(base, trabalhadores=32))
        self.assertLess(muitos["latencia_ms"]["p95"], poucos["latencia_ms"]["p95"])
        self.assertLess(muitos["utilizacao_pct"], poucos["utilizacao_pct"])

    def test_config_limitada_e_exemplo_igual_demo(self):
        cfg = normalizar_config({"usuarios": 999999, "trabalhadores": 0})
        self.assertEqual(cfg["usuarios"], 5000)
        self.assertEqual(cfg["trabalhadores"], 1)
        with open(os.path.join(RAIZ, "exemplo", "cenario.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), CONFIG_DEMO)

    def test_grafico_deterministico_e_asset(self):
        self.assertEqual(grafico_svg(), grafico_svg())
        with open(os.path.join(RAIZ, "assets", "grafico.svg"), encoding="utf-8") as f:
            self.assertEqual(f.read(), grafico_svg())


class TestServidor(unittest.TestCase):
    def test_health_demo_simular(self):
        srv = criar_servidor(0)
        porta = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as r:
                health = json.load(r)
            self.assertEqual((health["agente"], health["porta"]), ("ara734", 7340))
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/demo") as r:
                demo = json.load(r)
            self.assertEqual(demo["saturacao"]["ponto_saturacao_usuarios"], 327)
            req = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/simular",
                data=json.dumps({"usuarios": 10, "duracao_seg": 10}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req) as r:
                rel = json.load(r)
            self.assertEqual(rel["config"]["usuarios"], 10)
            self.assertGreater(rel["concluidas"], 0)
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as r:
                pagina = r.read().decode()
            self.assertIn("Testes de Carga", pagina)
            self.assertIn("tabuleiro", pagina)
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()
