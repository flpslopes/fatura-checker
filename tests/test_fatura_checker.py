import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fatura_checker import _parse_valor, analisar, ler_csv, main  # noqa: E402

CSV = """data,fornecedor,documento,valor,categoria
2026-12-01,Hotel Mar Azul,HOSP-1,850.00,hospedagem
2026-12-03,Hotel Mar Azul,HOSP-1,850.00,hospedagem
2026-12-05,Transporte Vale,TR-9,320.50,transporte
2026-12-06,Transporte Vale,TR-9,302.50,transporte
2026-12-07,Quebrado,NF-1,,servicos
"""


class TestFaturaChecker(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
        tmp.write(CSV)
        tmp.close()
        self.caminho = tmp.name
        self.lancamentos, self.invalidos = ler_csv(self.caminho)
        self.relatorio = analisar(self.lancamentos, self.invalidos)

    def test_parse_valor_formatos(self):
        self.assertEqual(_parse_valor("1.240,90"), Decimal("1240.90"))
        self.assertEqual(_parse_valor("R$ 850,00"), Decimal("850.00"))
        self.assertEqual(_parse_valor("320.50"), Decimal("320.50"))

    def test_detecta_duplicada(self):
        self.assertEqual(len(self.relatorio.duplicadas), 1)
        self.assertEqual(self.relatorio.duplicadas[0]["documento"], "HOSP-1")
        self.assertEqual(self.relatorio.valor_em_risco, Decimal("850.00"))

    def test_detecta_divergencia(self):
        self.assertEqual(len(self.relatorio.divergencias), 1)
        self.assertEqual(self.relatorio.divergencias[0]["valores"], ["302.50", "320.50"])

    def test_invalido_registrado(self):
        self.assertEqual(len(self.relatorio.invalidos), 1)
        self.assertEqual(self.relatorio.total_lancamentos, 4)

    def test_cli_retorna_1_quando_ha_problemas(self):
        self.assertEqual(main([self.caminho]), 1)


if __name__ == "__main__":
    unittest.main()
