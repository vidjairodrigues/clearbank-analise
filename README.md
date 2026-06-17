# ClearBank — Análise Financeira com Python

Projeto final do módulo de Python aplicado à análise de dados.
Você atua como analista júnior em uma fintech (ClearBank) que recebe
mensalmente um CSV com o histórico de transações dos clientes. O CSV chega
com problemas — campos vazios, valores inválidos, datas mal formatadas — e
seu trabalho é entregar um pipeline que **lê, valida, agrega, sinaliza
suspeitos e gera um relatório final**.

## Conteúdo do repositório

```
clearbank-analise/
├── desafio-final.ipynb   # notebook principal (com saídas salvas)
├── transacoes.csv        # base de entrada (gerada para testes)
├── analise_pandas.py     # opcional RO1 — versão alternativa com pandas
├── grafico.png           # opcional RO2 — gráfico de saldo mensal
├── relatorio.json        # gerado ao executar o notebook
└── README.md
```

## O que o notebook faz

1. **Leitura** do CSV com `csv.DictReader` (módulo nativo, sem pandas).
2. **Validação** linha a linha — descarta silenciosamente linhas com `id`
   vazio/não numérico, `cliente_id` vazio, `data` fora do formato
   `AAAA-MM-DD`, `tipo` diferente de `credito`/`debito` ou `valor` não
   numérico/menor ou igual a zero.
3. **Datas** convertidas com `datetime.strptime` e agrupadas por mês
   (`%Y-%m`).
4. **Métricas mensais**: quantidade, total de crédito, total de débito,
   saldo, média e transação de maior/menor valor.
5. **Transações suspeitas**: qualquer transação com valor acima de
   `LIMITE_SUSPEITO = R$ 10.000,00`.
6. **Relatório formatado** impresso no terminal com separadores `=====` e
   valores em padrão brasileiro (`R$ 1.234,56`).
7. **Exportação** para `relatorio.json` (com acentos preservados).

## Como executar

### Google Colab
1. Faça upload do `desafio-final.ipynb` e do `transacoes.csv` para a mesma
   sessão.
2. `Runtime → Run all`. Pandas e matplotlib já vêm instalados.

### Jupyter local
```bash
pip install pandas matplotlib
jupyter notebook desafio-final.ipynb
```
Em seguida, `Cell → Run All`.

> Compatível com Python 3.10 ou superior.

## Saídas geradas

- **No terminal:** período analisado, totais de linhas (lidas, válidas,
  inválidas), métricas mês a mês e lista de transações suspeitas.
- **`relatorio.json`** com a mesma estrutura do relatório, persistida em
  disco.
- **`grafico.png`** (opcional RO2) — gráfico de barras do saldo mensal.

## Requisitos opcionais

- **RO1 — pandas (`analise_pandas.py`):** reimplementa leitura e
  agrupamento com `pd.read_csv` + `groupby` e compara os totais mês a mês
  com a versão nativa. A comparação é executada dentro do notebook
  (`subprocess` chamando o script).
- **RO2 — matplotlib (`grafico.png`):** gráfico de barras do saldo mensal
  (verde = positivo, vermelho = negativo) com título, eixos e legenda.

## Sobre os dados de teste

O `transacoes.csv` foi gerado com:

- **120 registros válidos** distribuídos em 12 meses
  (10 por mês, de junho/2025 a maio/2026);
- **4 transações suspeitas** acima de R$ 10.000,00;
- **9 linhas inválidas** propositais (id vazio, id não numérico,
  cliente vazio, data fora do formato, mês inexistente, tipo inválido,
  valor zero, valor negativo, valor não numérico) para exercitar a
  validação.
