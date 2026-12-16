"""ARA 734 — Testes de Carga: simulador local determinístico.

Quantos usuários seu sistema aguenta de verdade — sem disparar um único
pacote: um modelo de fila por eventos discretos roda na sua máquina.
Usuários virtuais entram em ramp-up, pensam (think time), disparam
requisições para um pool de trabalhadores com fila limitada e timeout;
o relatório traz latências p50/p95/p99, throughput, erros e o ponto de
saturação (varredura de cenários crescentes). Mesma seed, mesmo resultado.
"""
from __future__ import annotations

import heapq
import math
import random

CONFIG_DEMO = {
    "usuarios": 120,
    "ramp_seg": 20,
    "duracao_seg": 60,
    "think_ms": 800,
    "servico_ms": 45,
    "trabalhadores": 8,
    "fila_max": 200,
    "timeout_ms": 2000,
    "seed": 734,
}

LIMITES = {
    "usuarios": (1, 5000), "ramp_seg": (0, 600), "duracao_seg": (1, 600),
    "think_ms": (0, 60000), "servico_ms": (1, 10000),
    "trabalhadores": (1, 512), "fila_max": (0, 100000),
    "timeout_ms": (10, 120000), "seed": (0, 2**31 - 1),
}


def normalizar_config(bruta: dict | None) -> dict:
    cfg = dict(CONFIG_DEMO)
    if bruta:
        for chave in cfg:
            if chave in bruta and bruta[chave] is not None:
                cfg[chave] = bruta[chave]
    for chave, (lo, hi) in LIMITES.items():
        cfg[chave] = max(lo, min(hi, int(cfg[chave])))
    return cfg


def percentil(valores: list[float], p: float) -> float:
    """Percentil por posto mais próximo (nearest-rank), determinístico."""
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    posto = max(1, math.ceil(p / 100.0 * len(ordenados)))
    return ordenados[posto - 1]


def simular(bruta: dict | None = None) -> dict:
    """Simulação por eventos discretos de um cenário de carga."""
    cfg = normalizar_config(bruta)
    rng = random.Random(cfg["seed"])
    duracao_ms = cfg["duracao_seg"] * 1000.0
    ramp_ms = cfg["ramp_seg"] * 1000.0
    think = float(cfg["think_ms"])
    servico_base = float(cfg["servico_ms"])
    timeout = float(cfg["timeout_ms"])

    # Eventos: (tempo_ms, seq, tipo, usuario, dados)
    eventos: list[tuple] = []
    seq = 0

    def agendar(tempo, tipo, usuario, dados=None):
        nonlocal seq
        seq += 1
        heapq.heappush(eventos, (tempo, seq, tipo, usuario, dados))

    for u in range(cfg["usuarios"]):
        inicio = (ramp_ms * u / cfg["usuarios"]) if cfg["usuarios"] else 0.0
        agendar(inicio, "chegada", u)

    livres = cfg["trabalhadores"]
    fila: list[tuple[float, int]] = []  # (chegada_ms, usuario) FIFO
    latencias: list[float] = []
    por_segundo: dict[int, int] = {}
    concluidas = erros_timeout = erros_fila = 0
    espera_total = 0.0
    fila_maxima = 0
    ocupacao_ms = 0.0  # soma do tempo de serviço executado

    def iniciar_servico(agora, usuario, chegada):
        nonlocal livres, ocupacao_ms, espera_total
        livres -= 1
        # Serviço com cauda: lognormal leve em torno da base (determinístico).
        servico = servico_base * math.exp(rng.gauss(0.0, 0.35) - 0.06125)
        ocupacao_ms += servico
        espera_total += agora - chegada
        agendar(agora + servico, "fim", usuario, chegada)

    while eventos:
        agora, _, tipo, usuario, dados = heapq.heappop(eventos)
        if agora > duracao_ms and tipo == "chegada":
            continue
        if tipo == "chegada":
            if livres > 0 and not fila:
                iniciar_servico(agora, usuario, agora)
            elif len(fila) < cfg["fila_max"]:
                fila.append((agora, usuario))
                fila_maxima = max(fila_maxima, len(fila))
                agendar(agora + timeout, "timeout", usuario, agora)
            else:
                erros_fila += 1
                agendar(agora + think * rng.uniform(0.5, 1.5), "chegada", usuario)
        elif tipo == "timeout":
            # Só conta se a requisição ainda estiver esperando na fila.
            for i, (chegada, u) in enumerate(fila):
                if u == usuario and chegada == dados:
                    del fila[i]
                    erros_timeout += 1
                    agendar(agora + think * rng.uniform(0.5, 1.5), "chegada", usuario)
                    break
        elif tipo == "fim":
            chegada = dados
            latencias.append(agora - chegada)
            concluidas += 1
            seg = int(agora // 1000)
            por_segundo[seg] = por_segundo.get(seg, 0) + 1
            livres += 1
            while livres > 0 and fila:
                chegada_fila, u_fila = fila.pop(0)
                iniciar_servico(agora, u_fila, chegada_fila)
            if agora < duracao_ms:
                agendar(agora + think * rng.uniform(0.5, 1.5), "chegada", usuario)

    total = concluidas + erros_timeout + erros_fila
    serie = [por_segundo.get(s, 0) for s in range(cfg["duracao_seg"])]
    # Throughput no regime (segunda metade, depois do ramp-up).
    regime = serie[len(serie) // 2:] or serie
    rel = {
        "config": cfg,
        "requisicoes": total,
        "concluidas": concluidas,
        "erros_timeout": erros_timeout,
        "erros_fila_cheia": erros_fila,
        "erro_pct": round(100.0 * (erros_timeout + erros_fila) / total, 2) if total else 0.0,
        "latencia_ms": {
            "media": round(sum(latencias) / len(latencias), 1) if latencias else 0.0,
            "p50": round(percentil(latencias, 50), 1),
            "p95": round(percentil(latencias, 95), 1),
            "p99": round(percentil(latencias, 99), 1),
            "max": round(max(latencias), 1) if latencias else 0.0,
        },
        "espera_media_ms": round(espera_total / concluidas, 1) if concluidas else 0.0,
        "throughput_rps": round(sum(regime) / len(regime), 1) if regime else 0.0,
        "throughput_pico_rps": max(serie) if serie else 0,
        "fila_maxima": fila_maxima,
        "utilizacao_pct": round(
            100.0 * ocupacao_ms / (cfg["trabalhadores"] * duracao_ms), 1) if duracao_ms else 0.0,
        "serie_rps": serie,
    }
    rel["veredito"] = _veredito(rel)
    return rel


def _veredito(rel: dict) -> str:
    if rel["erro_pct"] >= 5 or rel["latencia_ms"]["p95"] >= rel["config"]["timeout_ms"]:
        return "ponte no limite: fila e timeout dominam"
    if rel["utilizacao_pct"] >= 85 or rel["latencia_ms"]["p95"] >= 4 * rel["config"]["servico_ms"]:
        return "tabuleiro cedendo: perto da saturação"
    return "ponte firme: sobra capacidade"


def varredura_saturacao(bruta: dict | None = None) -> dict:
    """Cenários com usuários crescentes até o p95 explodir ou erro passar de 1%."""
    base = normalizar_config(bruta)
    cenarios = []
    usuarios = max(10, base["usuarios"] // 4)
    saturacao = None
    for _ in range(10):
        cfg = dict(base, usuarios=usuarios)
        rel = simular(cfg)
        cenarios.append({
            "usuarios": usuarios,
            "throughput_rps": rel["throughput_rps"],
            "p50": rel["latencia_ms"]["p50"],
            "p95": rel["latencia_ms"]["p95"],
            "p99": rel["latencia_ms"]["p99"],
            "erro_pct": rel["erro_pct"],
            "utilizacao_pct": rel["utilizacao_pct"],
        })
        if saturacao is None and (rel["erro_pct"] > 1.0
                                  or rel["latencia_ms"]["p95"] > 10 * base["servico_ms"]):
            saturacao = usuarios
            break
        usuarios = int(usuarios * 1.6) + 1
        if usuarios > LIMITES["usuarios"][1]:
            break
    return {"cenarios": cenarios, "ponto_saturacao_usuarios": saturacao}


def relatorio_demo() -> dict:
    rel = simular(CONFIG_DEMO)
    rel["saturacao"] = varredura_saturacao(CONFIG_DEMO)
    return rel


def resumo_texto(rel: dict) -> str:
    c = rel["config"]
    lat = rel["latencia_ms"]
    linhas = [
        f"Cenário: {c['usuarios']} usuários virtuais · ramp-up {c['ramp_seg']}s · "
        f"{c['duracao_seg']}s · think {c['think_ms']}ms · serviço ~{c['servico_ms']}ms · "
        f"{c['trabalhadores']} trabalhadores · fila {c['fila_max']} · timeout {c['timeout_ms']}ms · seed {c['seed']}",
        f"Requisições: {rel['requisicoes']} (concluídas {rel['concluidas']}, "
        f"timeout {rel['erros_timeout']}, fila cheia {rel['erros_fila_cheia']}, erro {rel['erro_pct']}%)",
        f"Latência ms: média {lat['media']} · p50 {lat['p50']} · p95 {lat['p95']} · "
        f"p99 {lat['p99']} · máx {lat['max']} (espera média na fila {rel['espera_media_ms']}ms)",
        f"Throughput: {rel['throughput_rps']} req/s no regime (pico {rel['throughput_pico_rps']} req/s) · "
        f"utilização {rel['utilizacao_pct']}% · fila máxima {rel['fila_maxima']}",
        f"Veredito: {rel['veredito']}",
    ]
    sat = rel.get("saturacao")
    if sat:
        linhas.append("Varredura de saturação (usuários → req/s · p95 · erro):")
        for cen in sat["cenarios"]:
            marca = "  ← satura aqui" if cen["usuarios"] == sat["ponto_saturacao_usuarios"] else ""
            linhas.append(
                f"  {cen['usuarios']} usuários → {cen['throughput_rps']} req/s · "
                f"p95 {cen['p95']}ms · erro {cen['erro_pct']}% · utilização {cen['utilizacao_pct']}%{marca}")
        if sat["ponto_saturacao_usuarios"] is None:
            linhas.append("  sem saturação na faixa varrida")
    return "\n".join(linhas) + "\n"


def grafico_svg() -> str:
    """Curva determinística: p95 e throughput conforme os usuários sobem;
    o tabuleiro da ponte cede mais a cada cenário."""
    sat = varredura_saturacao(CONFIG_DEMO)
    cenarios = sat["cenarios"]
    largura, altura = 760, 380
    max_p95 = max((c["p95"] for c in cenarios), default=1) or 1
    max_rps = max((c["throughput_rps"] for c in cenarios), default=1) or 1
    n = max(len(cenarios) - 1, 1)

    def ponto(i, valor, maximo):
        return 70 + round(i * 620 / n), 300 - round(valor / maximo * 210)

    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
        f'viewBox="0 0 {largura} {altura}">',
        f'<rect width="{largura}" height="{altura}" fill="#0e2233"/>',
        '<text x="24" y="36" font-family="Verdana,sans-serif" font-size="19" fill="#eaf4fb">'
        'ARA 734 — a ponte cede: p95 × usuários (demo)</text>',
        '<text x="24" y="60" font-family="Verdana,sans-serif" font-size="13" fill="#9db9cc">'
        f'saturação em {sat["ponto_saturacao_usuarios"]} usuários · '
        'vermelho = latência p95 · verde = throughput</text>',
        '<line x1="70" y1="300" x2="700" y2="300" stroke="#9db9cc" stroke-width="2"/>',
    ]
    for chave, maximo, cor in (("p95", max_p95, "#e63946"), ("throughput_rps", max_rps, "#2a9d8f")):
        pontos = " ".join(f"{x},{y}" for x, y in
                          (ponto(i, c[chave], maximo) for i, c in enumerate(cenarios)))
        partes.append(f'<polyline points="{pontos}" fill="none" stroke="{cor}" stroke-width="3"/>')
        for i, c in enumerate(cenarios):
            x, y = ponto(i, c[chave], maximo)
            partes.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{cor}"/>')
    for i, c in enumerate(cenarios):
        x, _ = ponto(i, 0, 1)
        partes.append(f'<text x="{x}" y="324" text-anchor="middle" font-family="monospace" '
                      f'font-size="12" fill="#eaf4fb">{c["usuarios"]}</text>')
        partes.append(f'<text x="{x}" y="344" text-anchor="middle" font-family="monospace" '
                      f'font-size="11" fill="#9db9cc">p95 {c["p95"]}</text>')
    partes.append('<text x="385" y="368" text-anchor="middle" font-family="Verdana,sans-serif" '
                  'font-size="12" fill="#9db9cc">usuários virtuais</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
