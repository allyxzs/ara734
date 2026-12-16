"""Ponte suspensa sob carga: torres, cabos e um tabuleiro que cede
conforme a utilização — caminhões são os usuários virtuais."""
import html

from .core import relatorio_demo


def _ponte_svg(utilizacao: float, usuarios: int) -> str:
    # Flecha do tabuleiro: 0% = reto, 100% = cede 46px no meio.
    flecha = round(min(utilizacao, 110) / 100 * 46)
    cor = "#e63946" if utilizacao >= 90 else "#f4a261" if utilizacao >= 75 else "#2a9d8f"
    caminhoes = []
    n = max(1, min(9, round(usuarios / 40)))
    for i in range(n):
        x = 90 + i * (700 // max(n, 1))
        # y acompanha a curva quadrática do tabuleiro (aproximação)
        t = (x - 40) / 800
        y = 250 + round(4 * flecha * t * (1 - t)) - 26
        caminhoes.append(
            f'<g transform="translate({x},{y})">'
            f'<rect x="0" y="-18" width="44" height="18" rx="3" fill="{cor}"/>'
            f'<rect x="44" y="-12" width="16" height="12" rx="3" fill="#eaf4fb"/>'
            f'<circle cx="12" cy="3" r="6" fill="#12212e" stroke="#eaf4fb" stroke-width="2"/>'
            f'<circle cx="48" cy="3" r="6" fill="#12212e" stroke="#eaf4fb" stroke-width="2"/></g>')
    cabos = "".join(
        f'<line x1="{tx}" y1="70" x2="{x}" y2="{250 + round(4 * flecha * ((x - 40) / 800) * (1 - (x - 40) / 800))}" '
        f'stroke="#9db9cc" stroke-width="1.5"/>'
        for tx in (180, 700) for x in range(60, 841, 65))
    return f"""<svg id="ponte" viewBox="0 0 880 330" role="img" aria-label="ponte suspensa sob carga">
<rect width="880" height="330" fill="#0e2233"/>
<rect y="292" width="880" height="38" fill="#123a52"/>
<path d="M0 300 Q 110 292 220 300 T 440 300 T 660 300 T 880 300" fill="none" stroke="#2a9d8f" stroke-width="2"/>
<rect x="168" y="60" width="24" height="200" fill="#9db9cc"/>
<rect x="688" y="60" width="24" height="200" fill="#9db9cc"/>
<path d="M40 120 Q 440 {120 + flecha * 2} 840 120" fill="none" stroke="#eaf4fb" stroke-width="3"/>
{cabos}
<path id="tabuleiro" d="M40 250 Q 440 {250 + flecha * 2} 840 250" fill="none" stroke="{cor}" stroke-width="10" stroke-linecap="round"/>
{''.join(caminhoes)}
<text x="440" y="34" text-anchor="middle" font-family="Verdana,sans-serif" font-size="17" fill="#eaf4fb">
utilização {utilizacao}% · flecha do tabuleiro {flecha}px</text></svg>"""


def pagina_html() -> str:
    rel = relatorio_demo()
    c = rel["config"]
    lat = rel["latencia_ms"]
    sat = rel["saturacao"]
    linhas_sat = "".join(
        f"<tr{' class=satura' if cen['usuarios'] == sat['ponto_saturacao_usuarios'] else ''}>"
        f"<td>{cen['usuarios']}</td><td>{cen['throughput_rps']}</td><td>{cen['p50']}</td>"
        f"<td>{cen['p95']}</td><td>{cen['p99']}</td><td>{cen['erro_pct']}%</td>"
        f"<td>{cen['utilizacao_pct']}%</td></tr>"
        for cen in sat["cenarios"])
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 734 — Testes de Carga</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#0a1a28;color:#eaf4fb;font-family:Verdana,Geneva,sans-serif}}
.vao{{max-width:1020px;margin:0 auto;padding:26px 16px 44px}}
h1{{margin:0;font-size:33px}}.sub{{color:#9db9cc}}
.placar{{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}}
.placar div{{background:#0e2233;border:1px solid #1f425f;border-radius:10px;padding:10px 18px}}
.placar b{{display:block;font-size:24px;color:#f4a261}}
.painel{{background:#0e2233;border:1px solid #1f425f;border-radius:12px;padding:18px 22px;margin:18px 0}}
svg{{width:100%;height:auto;border-radius:12px}}
table{{border-collapse:collapse;width:100%;font-family:monospace}}
th,td{{padding:7px 10px;text-align:right;border-bottom:1px solid #1f425f}}
th{{color:#9db9cc}}tr.satura td{{color:#ff8fa3;font-weight:bold}}
label{{display:inline-block;margin:0 18px 10px 0}}input{{background:#081320;color:#eaf4fb;
border:1px solid #1f425f;border-radius:8px;padding:8px;width:96px;font-family:monospace}}
button{{background:#e63946;color:#fff;border:0;border-bottom:4px solid #8f1d2c;padding:11px 24px;
font-size:15px;font-weight:bold;border-radius:8px;cursor:pointer}}
pre{{background:#081320;padding:14px;border-radius:8px;overflow-x:auto;white-space:pre-wrap}}
footer{{text-align:center;color:#9db9cc;font-size:13px}}
</style></head><body><div class="vao">
<h1>ARA 734 · Testes de Carga</h1>
<p class="sub">Quantos usuários seu sistema aguenta de verdade — simulado localmente, sem disparar um pacote.
Os caminhões são os usuários; o tabuleiro cede conforme a utilização.</p>
<div class="placar">
<div><b id="p-rps">{rel['throughput_rps']} req/s</b>throughput no regime</div>
<div><b id="p-p95">{lat['p95']} ms</b>latência p95 (p50 {lat['p50']} · p99 {lat['p99']})</div>
<div><b id="p-erro">{rel['erro_pct']}%</b>erros (timeout {rel['erros_timeout']} · fila {rel['erros_fila_cheia']})</div>
<div><b id="p-sat">{sat['ponto_saturacao_usuarios']} usuários</b>ponto de saturação da varredura</div>
</div>
<div id="ponte-wrap">{_ponte_svg(rel['utilizacao_pct'], c['usuarios'])}</div>
<section class="painel"><h2>Varredura de saturação da demo</h2>
<table><tr><th>usuários</th><th>req/s</th><th>p50 ms</th><th>p95 ms</th><th>p99 ms</th><th>erro</th><th>utilização</th></tr>
{linhas_sat}</table>
<p class="sub">Veredito do cenário base ({c['usuarios']} usuários): <b>{html.escape(rel['veredito'])}</b></p></section>
<section class="painel"><h2>Colocar mais caminhões na ponte</h2>
<p><label>Usuários <input id="usuarios" type="number" value="{c['usuarios']}"></label>
<label>Trabalhadores <input id="trabalhadores" type="number" value="{c['trabalhadores']}"></label>
<label>Serviço ms <input id="servico" type="number" value="{c['servico_ms']}"></label>
<label>Think ms <input id="think" type="number" value="{c['think_ms']}"></label>
<button id="btn">Simular travessia</button></p>
<pre id="saida">A simulação é determinística (seed {c['seed']}): mesmo cenário, mesmo resultado.</pre></section>
<footer>ARA 734 · porta 7340 · só 127.0.0.1, nenhum pacote sai da máquina</footer></div>
<script>
document.getElementById('btn').onclick=async()=>{{
 const corpo={{usuarios:Number(document.getElementById('usuarios').value),
  trabalhadores:Number(document.getElementById('trabalhadores').value),
  servico_ms:Number(document.getElementById('servico').value),
  think_ms:Number(document.getElementById('think').value)}};
 const r=await fetch('/api/simular',{{method:'POST',headers:{{'Content-Type':'application/json'}},
  body:JSON.stringify(corpo)}});
 const d=await r.json();const l=d.latencia_ms;
 document.getElementById('p-rps').textContent=d.throughput_rps+' req/s';
 document.getElementById('p-p95').textContent=l.p95+' ms';
 document.getElementById('p-erro').textContent=d.erro_pct+'%';
 const flecha=Math.round(Math.min(d.utilizacao_pct,110)/100*46);
 const cor=d.utilizacao_pct>=90?'#e63946':d.utilizacao_pct>=75?'#f4a261':'#2a9d8f';
 const tab=document.getElementById('tabuleiro');
 tab.setAttribute('d','M40 250 Q 440 '+(250+flecha*2)+' 840 250');
 tab.setAttribute('stroke',cor);
 document.getElementById('saida').textContent=
  d.requisicoes+' requisições · concluídas '+d.concluidas+' · timeout '+d.erros_timeout+
  ' · fila cheia '+d.erros_fila_cheia+'\\nlatência média '+l.media+'ms · p50 '+l.p50+
  ' · p95 '+l.p95+' · p99 '+l.p99+' · máx '+l.max+'\\nthroughput '+d.throughput_rps+
  ' req/s (pico '+d.throughput_pico_rps+') · utilização '+d.utilizacao_pct+
  '% · fila máxima '+d.fila_maxima+'\\n'+d.veredito;
}};
</script></body></html>"""
