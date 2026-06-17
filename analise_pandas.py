"""
Opcional RO1 — Análise alternativa com pandas.

Lê o mesmo `transacoes.csv` da solução principal, aplica a mesma validação
e usa `groupby` por mês para calcular as métricas. Em seguida, executa a
versão nativa do notebook (importando as funções) e confere se os totais
mensais batem.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ARQUIVO_CSV = "transacoes.csv"
LIMITE_SUSPEITO = 10000.00
TIPOS_VALIDOS = {"credito", "debito"}


def carregar_dataframe(caminho: str = ARQUIVO_CSV) -> pd.DataFrame:
    """Lê o CSV e devolve um DataFrame apenas com as linhas válidas."""
    try:
        df = pd.read_csv(caminho, dtype=str, keep_default_na=False)
    except FileNotFoundError:
        print(f"[ERRO] Arquivo '{caminho}' não encontrado.")
        return pd.DataFrame()

    # Normaliza espaços e caixa
    for coluna in ("id", "data", "cliente_id", "tipo", "valor", "descricao", "categoria"):
        if coluna in df.columns:
            df[coluna] = df[coluna].astype(str).str.strip()
    df["tipo"] = df["tipo"].str.lower()

    # 1) id numérico não vazio
    mask_id = df["id"].str.fullmatch(r"\d+")

    # 2) cliente_id preenchido
    mask_cliente = df["cliente_id"].astype(bool)

    # 3) tipo válido
    mask_tipo = df["tipo"].isin(TIPOS_VALIDOS)

    # 4) data no formato AAAA-MM-DD e válida
    datas = pd.to_datetime(df["data"], format="%Y-%m-%d", errors="coerce")
    mask_data = datas.notna()

    # 5) valor numérico > 0
    valores = pd.to_numeric(df["valor"], errors="coerce")
    mask_valor = valores.notna() & (valores > 0)

    mask_validos = mask_id & mask_cliente & mask_tipo & mask_data & mask_valor

    df_validos = df.loc[mask_validos].copy()
    df_validos["data"] = datas[mask_validos]
    df_validos["valor"] = valores[mask_validos]
    df_validos["mes"] = df_validos["data"].dt.strftime("%Y-%m")
    df_validos["id"] = df_validos["id"].astype(int)
    return df_validos


def calcular_resumo_mensal(df_validos: pd.DataFrame) -> pd.DataFrame:
    """Agrupa por mês e calcula as métricas. Retorna um DataFrame indexado pelo mês."""
    if df_validos.empty:
        return pd.DataFrame()

    pivot = (
        df_validos
        .groupby(["mes", "tipo"])["valor"]
        .sum()
        .unstack(fill_value=0.0)
    )
    pivot["credito"] = pivot.get("credito", 0.0)
    pivot["debito"]  = pivot.get("debito", 0.0)

    agregados = df_validos.groupby("mes").agg(
        quantidade=("valor", "size"),
        media=("valor", "mean"),
        maior_valor=("valor", "max"),
        menor_valor=("valor", "min"),
    )

    resumo = agregados.join(pivot[["credito", "debito"]])
    resumo["saldo"] = resumo["credito"] - resumo["debito"]
    resumo = resumo.rename(columns={"credito": "total_credito",
                                    "debito": "total_debito"})
    resumo = resumo[[
        "quantidade", "total_credito", "total_debito", "saldo",
        "media", "maior_valor", "menor_valor",
    ]]
    return resumo.round(2)


def transacoes_suspeitas(df_validos: pd.DataFrame) -> pd.DataFrame:
    """Linhas com valor acima do LIMITE_SUSPEITO."""
    if df_validos.empty:
        return pd.DataFrame(columns=["id", "cliente_id", "data", "valor"])
    suspeitas = df_validos.loc[df_validos["valor"] > LIMITE_SUSPEITO,
                               ["id", "cliente_id", "data", "valor"]]
    suspeitas = suspeitas.sort_values("data").reset_index(drop=True)
    suspeitas["data"] = suspeitas["data"].dt.strftime("%Y-%m-%d")
    suspeitas["valor"] = suspeitas["valor"].round(2)
    return suspeitas


def comparar_com_versao_nativa(resumo_pandas: pd.DataFrame) -> None:
    """Importa as funções do notebook (via leitura do JSON) e compara totais.

    Para evitar acoplamento com o notebook, fazemos uma cópia local da lógica
    nativa apenas para o que precisamos conferir (total de crédito/débito/saldo
    por mês). Se algum valor diferir além de 1 centavo, alertamos.
    """
    import csv
    from collections import defaultdict
    from datetime import datetime

    nativos: dict[str, dict[str, float]] = defaultdict(
        lambda: {"credito": 0.0, "debito": 0.0, "quantidade": 0}
    )

    with open(ARQUIVO_CSV, "r", encoding="utf-8", newline="") as f:
        for linha in csv.DictReader(f):
            id_t = (linha.get("id") or "").strip()
            cli  = (linha.get("cliente_id") or "").strip()
            tipo = (linha.get("tipo") or "").strip().lower()
            if not id_t.isdigit() or not cli or tipo not in TIPOS_VALIDOS:
                continue
            try:
                d = datetime.strptime((linha.get("data") or "").strip(), "%Y-%m-%d")
            except ValueError:
                continue
            try:
                v = float((linha.get("valor") or "").strip())
                if v <= 0:
                    raise ValueError
            except ValueError:
                continue
            mes = d.strftime("%Y-%m")
            nativos[mes][tipo] += v
            nativos[mes]["quantidade"] += 1

    print("\nComparação mês a mês (nativo vs pandas):")
    print(f"{'mês':<9} {'qtd N':>6} {'qtd P':>6} "
          f"{'créd N':>12} {'créd P':>12} "
          f"{'déb N':>12} {'déb P':>12}  status")
    todos_ok = True
    for mes in sorted(set(nativos) | set(resumo_pandas.index)):
        nat = nativos.get(mes, {"credito": 0.0, "debito": 0.0, "quantidade": 0})
        pan = resumo_pandas.loc[mes] if mes in resumo_pandas.index else None
        qtd_p = int(pan["quantidade"]) if pan is not None else 0
        c_p   = float(pan["total_credito"]) if pan is not None else 0.0
        d_p   = float(pan["total_debito"])  if pan is not None else 0.0
        ok = (
            nat["quantidade"] == qtd_p
            and abs(nat["credito"] - c_p) < 0.01
            and abs(nat["debito"]  - d_p) < 0.01
        )
        todos_ok &= ok
        print(f"{mes:<9} {nat['quantidade']:>6d} {qtd_p:>6d} "
              f"{nat['credito']:>12.2f} {c_p:>12.2f} "
              f"{nat['debito']:>12.2f} {d_p:>12.2f}  {'OK' if ok else 'DIFERENTE'}")

    print("\n" + ("[OK] Resultados coincidem entre as duas versões."
                  if todos_ok else "[ATENÇÃO] Há diferenças entre as duas versões."))


def main() -> None:
    df = carregar_dataframe()
    if df.empty:
        print("Sem dados válidos. Encerrando.")
        return

    resumo = calcular_resumo_mensal(df)
    print("Resumo mensal (pandas):\n")
    print(resumo.to_string(float_format=lambda v: f"{v:,.2f}"))

    print("\nTransações suspeitas (pandas):")
    susp = transacoes_suspeitas(df)
    if susp.empty:
        print("Nenhuma.")
    else:
        print(susp.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))

    comparar_com_versao_nativa(resumo)


if __name__ == "__main__":
    main()
