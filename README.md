# ARA 734 — Testes de Carga

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="logo ARA 734">

**Quantos usuários seu sistema aguenta de verdade — simulado localmente, sem disparar um único pacote.**

O ARA 734 é um simulador de carga determinístico (Python, só biblioteca padrão): um modelo de fila por **eventos discretos** coloca **usuários virtuais** entrando em **ramp-up**, pensando entre requisições (*think time*) e disputando um **pool de trabalhadores** com **fila limitada** e **timeout**. O relatório traz latências **p50/p95/p99**, **throughput**, erros de timeout e de fila cheia, **utilização** — e uma **varredura de saturação** que sobe os usuários até o p95 explodir ou o erro passar de 1%, mostrando onde o throughput achata e a latência dispara. Mesma seed, mesmo resultado: dá para comparar cenários (“e se dobrar os trabalhadores?”) sem ruído.

![print da ponte suspensa](assets/print.png)

## Exemplo real (demo)

`./bin/ara734 demo` simula `exemplo/cenario.json` (120 usuários, 8 trabalhadores, serviço ~45ms):

```text
Cenário: 120 usuários virtuais · ramp-up 20s · 60s · think 800ms · serviço ~45ms · 8 trabalhadores · fila 200 · timeout 2000ms · seed 734
Requisições: 7105 (concluídas 7105, timeout 0, fila cheia 0, erro 0.0%)
Latência ms: média 49.5 · p50 46.6 · p95 83.3 · p99 106.0 · máx 209.0 (espera média na fila 4.2ms)
Throughput: 139.5 req/s no regime (pico 152 req/s) · utilização 67.0% · fila máxima 13
Veredito: ponte firme: sobra capacidade
Varredura de saturação (usuários → req/s · p95 · erro):
  30 usuários → 35.6 req/s · p95 72.8ms · erro 0.0% · utilização 16.9%
  49 usuários → 58.4 req/s · p95 75.5ms · erro 0.0% · utilização 27.8%
  79 usuários → 93.7 req/s · p95 76.5ms · erro 0.0% · utilização 44.5%
  127 usuários → 147.4 req/s · p95 90.7ms · erro 0.0% · utilização 70.4%
  204 usuários → 177.8 req/s · p95 416.8ms · erro 0.0% · utilização 89.1%
  327 usuários → 178.5 req/s · p95 1107.3ms · erro 0.0% · utilização 94.7%  ← satura aqui
```

A assinatura clássica da saturação está ali: de 204 para 327 usuários o throughput quase não sai do lugar (177.8 → 178.5 req/s), mas o p95 quase triplica. A ponte aguenta ~200 usuários com folga; depois disso, cada caminhão a mais só faz o tabuleiro ceder.

![gráfico p95 × usuários](assets/grafico.svg)

## Como rodar (CLI)

Requer Python 3.10+ (zero dependências).

```bash
./bin/ara734 demo                          # cenário determinístico + varredura
./bin/ara734 simular exemplo/cenario.json  # seu cenário (usuarios, trabalhadores, serviço…)
./bin/ara734 simular --json cenario.json   # relatório em JSON
./bin/ara734 grafico assets/grafico.svg    # gráfico determinístico
./bin/ara734 serve                         # interface web local
./bin/ara734 --version
```

O cenário JSON aceita `usuarios`, `ramp_seg`, `duracao_seg`, `think_ms`, `servico_ms`, `trabalhadores`, `fila_max`, `timeout_ms` e `seed` (todos com limites de segurança).

## Interface web

`./bin/ara734 serve` abre a **ponte suspensa** em <http://127.0.0.1:7340>: torres, cabos e um tabuleiro que **cede conforme a utilização**, com caminhões representando os usuários virtuais, placar de throughput/p95/erros/ponto de saturação e a tabela da varredura. Ajuste usuários, trabalhadores, serviço e think time e simule a travessia na hora.

API JSON (só localhost):

- `GET /api/health` → `{"ok":true,"agente":"ara734","versao":"1.0.0","porta":7340}`
- `GET /api/demo` → relatório da demo com a varredura de saturação
- `POST /api/simular` com `{"usuarios":300,"trabalhadores":16,"servico_ms":45}` → relatório do cenário

## Testes

```bash
make test    # unittest (simulador, saturação, percentis, servidor)
make check   # testes + gráfico byte a byte + demo
```

## Privacidade

Tudo roda localmente: é uma **simulação**, não um gerador de tráfego — nenhuma requisição de carga é disparada, sem rede externa, sem CDN e sem telemetria. O servidor escuta só em `127.0.0.1:7340`.

## Licença

MIT © 2026 allyxzs. Família ARA 7xx — Engenharia & Qualidade.
