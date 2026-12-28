#!/usr/bin/env python3
"""FaturaChecker: auditoria de faturas/vouchers em CSV.

Detecta cobranças duplicadas, divergências de valor para o mesmo
documento e lançamentos inválidos, gerando um relatório legível.
Projeto pessoal de estudo, inspirado em rotinas de controle financeiro.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

CAMPOS_OBRIGATORIOS = ("data", "fornecedor", "documento", "valor")


@dataclass
class Lancamento:
    linha: int
    data: str
    fornecedor: str
    documento: str
    valor: Decimal
    categoria: str = ""


@dataclass
class Relatorio:
    total_lancamentos: int = 0
    valor_total: Decimal = Decimal("0")
    duplicadas: list[dict] = field(default_factory=list)
    divergencias: list[dict] = field(default_factory=list)
    invalidos: list[dict] = field(default_factory=list)

    @property
    def valor_em_risco(self) -> Decimal:
        """Soma dos valores duplicados (excedentes além da 1ª ocorrência)."""
        total = Decimal("0")
        for grupo in self.duplicadas:
            total += Decimal(grupo["valor"]) * (len(grupo["linhas"]) - 1)
        return total

    def para_dict(self) -> dict:
        return {
            "total_lancamentos": self.total_lancamentos,
            "valor_total": str(self.valor_total),
            "valor_em_risco": str(self.valor_em_risco),
            "duplicadas": self.duplicadas,
            "divergencias": self.divergencias,
            "invalidos": self.invalidos,
        }


def _parse_valor(texto: str) -> Decimal:
    """Aceita '1234.56', '1.234,56' e 'R$ 1.234,56'."""
    limpo = texto.strip().replace("R$", "").strip()
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        return Decimal(limpo)
    except InvalidOperation:
        raise ValueError(f"valor inválido: {texto!r}") from None


def ler_csv(caminho: str | Path) -> tuple[list[Lancamento], list[dict]]:
    lancamentos: list[Lancamento] = []
    invalidos: list[dict] = []
    with open(caminho, newline="", encoding="utf-8-sig") as arquivo:
        leitor = csv.DictReader(arquivo)
        if leitor.fieldnames is None:
            raise ValueError("CSV vazio ou sem cabeçalho.")
        faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in leitor.fieldnames]
        if faltando:
            raise ValueError(f"Colunas obrigatórias ausentes: {', '.join(faltando)}")
        for numero, linha in enumerate(leitor, start=2):
            try:
                fornecedor = (linha.get("fornecedor") or "").strip()
                documento = (linha.get("documento") or "").strip()
                data = (linha.get("data") or "").strip()
                if not fornecedor or not documento or not data:
                    raise ValueError("campo obrigatório vazio")
                valor = _parse_valor(linha.get("valor") or "")
                if valor <= 0:
                    raise ValueError("valor deve ser positivo")
            except (ValueError, InvalidOperation) as erro:
                invalidos.append({"linha": numero, "motivo": str(erro), "dados": dict(linha)})
                continue
            lancamentos.append(
                Lancamento(
                    linha=numero,
                    data=data,
                    fornecedor=fornecedor,
                    documento=documento,
                    valor=valor,
                    categoria=(linha.get("categoria") or "").strip(),
                )
            )
    return lancamentos, invalidos


def analisar(lancamentos: list[Lancamento], invalidos: list[dict] | None = None) -> Relatorio:
    relatorio = Relatorio(
        total_lancamentos=len(lancamentos),
        valor_total=sum((l.valor for l in lancamentos), Decimal("0")),
        invalidos=invalidos or [],
    )

    # Duplicada: mesmo fornecedor + documento + valor.
    por_chave: dict[tuple, list[Lancamento]] = defaultdict(list)
    for lanc in lancamentos:
        por_chave[(lanc.fornecedor.lower(), lanc.documento.lower(), lanc.valor)].append(lanc)
    for (fornecedor, documento, valor), grupo in sorted(por_chave.items()):
        if len(grupo) > 1:
            relatorio.duplicadas.append(
                {
                    "fornecedor": grupo[0].fornecedor,
                    "documento": grupo[0].documento,
                    "valor": str(valor),
                    "linhas": [l.linha for l in grupo],
                    "datas": [l.data for l in grupo],
                }
            )

    # Divergência: mesmo fornecedor + documento, valores diferentes.
    por_documento: dict[tuple, list[Lancamento]] = defaultdict(list)
    for lanc in lancamentos:
        por_documento[(lanc.fornecedor.lower(), lanc.documento.lower())].append(lanc)
    for grupo in por_documento.values():
        valores = sorted({l.valor for l in grupo})
        if len(valores) > 1:
            relatorio.divergencias.append(
                {
                    "fornecedor": grupo[0].fornecedor,
                    "documento": grupo[0].documento,
                    "valores": [str(v) for v in valores],
                    "linhas": [l.linha for l in grupo],
                }
            )
    return relatorio


def formatar_relatorio(relatorio: Relatorio) -> str:
    linhas = [
        "=" * 56,
        "FATURA CHECKER — RELATÓRIO DE AUDITORIA",
        "=" * 56,
        f"Lançamentos válidos : {relatorio.total_lancamentos}",
        f"Valor total         : R$ {relatorio.valor_total:,.2f}",
        f"Valor em risco      : R$ {relatorio.valor_em_risco:,.2f} (duplicidades)",
        "",
        f"🔁 Cobranças duplicadas: {len(relatorio.duplicadas)}",
    ]
    for d in relatorio.duplicadas:
        linhas.append(
            f"   - {d['fornecedor']} | doc {d['documento']} | R$ {d['valor']} "
            f"| linhas {d['linhas']} | datas {d['datas']}"
        )
    linhas.append(f"\n⚠️  Divergências de valor: {len(relatorio.divergencias)}")
    for d in relatorio.divergencias:
        linhas.append(
            f"   - {d['fornecedor']} | doc {d['documento']} | valores {d['valores']} "
            f"| linhas {d['linhas']}"
        )
    linhas.append(f"\n❌ Lançamentos inválidos: {len(relatorio.invalidos)}")
    for i in relatorio.invalidos:
        linhas.append(f"   - linha {i['linha']}: {i['motivo']}")
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audita faturas/vouchers em CSV.")
    parser.add_argument("csv", help="caminho do arquivo CSV de faturas")
    parser.add_argument("--json", metavar="SAIDA", help="também grava o relatório em JSON")
    args = parser.parse_args(argv)
    try:
        lancamentos, invalidos = ler_csv(args.csv)
    except (OSError, ValueError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 2
    relatorio = analisar(lancamentos, invalidos)
    print(formatar_relatorio(relatorio))
    if args.json:
        Path(args.json).write_text(
            json.dumps(relatorio.para_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"\nRelatório JSON gravado em {args.json}")
    return 1 if (relatorio.duplicadas or relatorio.divergencias) else 0


if __name__ == "__main__":
    raise SystemExit(main())
