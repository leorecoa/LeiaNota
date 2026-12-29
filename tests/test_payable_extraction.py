from datetime import date
from decimal import Decimal

from app.services.payable_extraction import extract_payable_fields, parse_br_amount

NOTA_FICTICIA = """
Nota Fiscal Eletronica NF-e numero 000.123.456
Emitente: Papelaria Horizonte LTDA CNPJ 12.345.678/0001-90
Data de emissao: 02/01/2027
Valor total da nota: R$ 1.234,56
Vencimento: 15/01/2027
"""

BOLETO_FICTICIO = """
Beneficiario: Distribuidora Serra Azul ME
CNPJ: 98.765.432/0001-10
Nosso numero: 12345678901
Valor do documento R$ 2.500,00
Data de vencimento 20 de fevereiro de 2027
Linha digitavel: 34191.79001 01043.510047 91020.150008 1 91070026000
"""


def test_extracts_invoice_fields() -> None:
    result = extract_payable_fields(NOTA_FICTICIA)

    assert result.supplier_name == "Papelaria Horizonte LTDA"
    assert result.supplier_document == "12.345.678/0001-90"
    assert result.document_number == "000.123.456"
    assert result.amount == Decimal("1234.56")
    assert result.due_date == date(2027, 1, 15)
    assert result.issue_date == date(2027, 1, 2)
    assert result.missing_fields == ()
    assert result.confidence["amount"] == 0.95


def test_extracts_boleto_fields_with_worded_date() -> None:
    result = extract_payable_fields(BOLETO_FICTICIO)

    assert result.supplier_name == "Distribuidora Serra Azul ME"
    assert result.supplier_document == "98.765.432/0001-10"
    assert result.document_number == "12345678901"
    assert result.amount == Decimal("2500.00")
    assert result.due_date == date(2027, 2, 20)
    assert result.barcode is not None
    assert 44 <= len(result.barcode) <= 48


def test_missing_fields_are_reported_not_invented() -> None:
    result = extract_payable_fields("Documento sem campos financeiros.")

    assert result.supplier_name is None
    assert result.amount is None
    assert result.due_date is None
    assert result.document_number is None
    assert set(result.missing_fields) == {
        "supplier_name",
        "amount",
        "due_date",
        "document_number",
    }


def test_amount_prefers_labelled_total_over_other_values() -> None:
    text = "Desconto R$ 10,00\nValor total: R$ 90,00\nMulta R$ 5,00"

    assert extract_payable_fields(text).amount == Decimal("90.00")


def test_parse_br_amount_variants() -> None:
    assert parse_br_amount("1.234,56") == Decimal("1234.56")
    assert parse_br_amount("R$ 90,00") == Decimal("90.00")
    assert parse_br_amount("1234.56") == Decimal("1234.56")
    assert parse_br_amount("sem valor") is None


def test_accented_labels_are_recognised() -> None:
    text = (
        "Fornecedor: Açúcar União Comércio\n"
        "Vencimento: 10/03/2027\n"
        "Valor total: R$ 750,25\n"
        "Documento nº FAT-2027-009"
    )

    result = extract_payable_fields(text)

    assert result.supplier_name == "Açúcar União Comércio"
    assert result.due_date == date(2027, 3, 10)
    assert result.amount == Decimal("750.25")
    assert result.document_number == "FAT-2027-009"
