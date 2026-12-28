# 🔎 FaturaChecker — Caçador de Cobranças Duplicadas

CLI em Python que audita planilhas de faturas e vouchers em CSV e aponta, em segundos, o que uma conferência manual levaria horas para achar: **cobranças duplicadas, divergências de valor e lançamentos inválidos** — com o valor total em risco calculado.

> Projeto pessoal de estudo, inspirado em rotinas reais de controle financeiro e conferência de faturas. Não é um sistema de empresa.

## ✨ Funcionalidades

- 📥 Lê CSV com colunas `data, fornecedor, documento, valor, categoria`
- 💱 Entende valores em `1234.56`, `1.234,56` e `R$ 1.234,56` (usa `Decimal`, sem erro de ponto flutuante)
- 🔁 Detecta duplicidade por fornecedor + documento + valor
- ⚠️ Detecta divergência: mesmo documento lançado com valores diferentes
- ❌ Lista lançamentos inválidos (campo vazio, valor zero/negativo) sem interromper a análise
- 💸 Calcula o **valor em risco** (soma dos excedentes duplicados)
- 📄 Relatório no terminal e exportação opcional em JSON
- 🚦 Código de saída `1` quando há problemas — pronto para usar em scripts/CI

## 🛠️ Tecnologias

Python 3.10+ (somente biblioteca padrão: `csv`, `decimal`, `argparse`, `dataclasses`) · testes com `unittest`

## ▶️ Como rodar

```bash
python3 fatura_checker.py exemplos/faturas.csv
python3 fatura_checker.py exemplos/faturas.csv --json relatorio.json
```

## 🧪 Testes

```bash
python3 -m unittest discover -s tests -v
```

## 📁 Estrutura

```
fatura-checker/
├── fatura_checker.py        # CLI + regras de auditoria
├── exemplos/faturas.csv     # massa de exemplo com duplicidades plantadas
└── tests/test_fatura_checker.py
```

## 🗺️ Ideias futuras

- Comparar faturas contra uma base de contratos/valores esperados
- Exportar relatório em Excel com destaques por linha
- Tolerância configurável para divergências pequenas de centavos
