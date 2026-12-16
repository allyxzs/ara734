import json
import sys

from .core import grafico_svg, relatorio_demo, resumo_texto, simular, varredura_saturacao
from .server import PORTA, servir

VERSAO = "1.0.0"
USO = f"""ARA 734 — Testes de Carga (ponte suspensa)
Quantos usuários seu sistema aguenta de verdade, simulado localmente.
Nenhum pacote sai da máquina.

Uso:
  ara734 demo                    cenário determinístico + varredura de saturação
  ara734 simular [cenario.json]  simula o cenário (sem arquivo: demo)
  ara734 simular --json arq      relatório em JSON
  ara734 grafico [arquivo]       gera o SVG da curva p95 (ou stdout)
  ara734 serve                   interface web em http://127.0.0.1:{PORTA}
  ara734 --version | --help
"""


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    if comando in ("--version", "-v"):
        print("ara734", VERSAO)
    elif comando == "demo":
        print(resumo_texto(relatorio_demo()), end="")
    elif comando == "grafico":
        if resto:
            with open(resto[0], "w", encoding="utf-8") as f:
                f.write(grafico_svg())
        else:
            print(grafico_svg(), end="")
    elif comando == "serve":
        servir()
    elif comando == "simular":
        json_out = "--json" in resto
        resto = [a for a in resto if a != "--json"]
        config = None
        if resto:
            with open(resto[0], encoding="utf-8") as f:
                config = json.load(f)
        rel = simular(config)
        rel["saturacao"] = varredura_saturacao(config)
        if json_out:
            print(json.dumps(rel, ensure_ascii=False, indent=2))
        else:
            print(resumo_texto(rel), end="")
    else:
        print("comando desconhecido:", comando, file=sys.stderr)
        print(USO)
        return 1
    return 0
