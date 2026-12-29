"""Precision regression cases measured in the Frente 3 benchmark.

Fictitious documents only. The benchmark (28 documents, 127 labelled
fields) went from 115/127 to 127/127 after these fixes; the cases below
pin each failure class so it cannot regress silently.
"""

from datetime import date
from decimal import Decimal

from app.services.payable_extraction import extract_payable_fields


def test_supplier_document_is_not_the_buyers() -> None:
    text = (
        "Destinatario: Loja Compradora SA CNPJ 11.111.111/0001-11\n"
        "Emitente: Fabrica Boa Praca LTDA CNPJ 22.222.222/0001-22\n"
        "Nota fiscal numero 555\nValor total: R$ 300,00\nVencimento: 01/02/2027"
    )
    assert extract_payable_fields(text).supplier_document == "22.222.222/0001-22"


def test_supplier_document_is_not_the_payers() -> None:
    text = (
        "Pagador: Mercado Central LTDA CNPJ 44.444.444/0001-44\n"
        "Beneficiario: Atacado Norte Sul SA CNPJ 55.555.555/0001-55\n"
        "Nosso numero 987654321\nValor cobrado: R$ 1.099,90\nVencimento: 12/02/2027"
    )
    assert extract_payable_fields(text).supplier_document == "55.555.555/0001-55"


def test_unpunctuated_cnpj_when_labelled() -> None:
    text = "Emitente: Oficina do Bairro ME\nCNPJ: 12345678000195\nNota fiscal 1122"
    assert extract_payable_fields(text).supplier_document == "12345678000195"


def test_dates_in_column_layout_and_other_formats() -> None:
    columns = "Emitente\nComercial Vale Verde EIRELI\nVencimento\n25/01/2027"
    assert extract_payable_fields(columns).due_date == date(2027, 1, 25)
    assert extract_payable_fields("Vencimento: 05.03.2027").due_date == date(2027, 3, 5)
    assert extract_payable_fields("Venc.: 05/03/27").due_date == date(2027, 3, 5)
    assert extract_payable_fields("Vencimento: 15 de jan de 2027").due_date == date(
        2027, 1, 15
    )


def test_integer_and_one_decimal_amounts() -> None:
    assert extract_payable_fields("Valor total: R$ 850").amount == Decimal("850")
    assert extract_payable_fields("Montante: R$ 1.234,5").amount == Decimal("1234.5")


def test_continuous_barcode_after_a_date() -> None:
    text = "Pagar ate 18/02/2027\n23793381286000782713695000006330575860000064000"
    result = extract_payable_fields(text)
    assert result.barcode == "23793381286000782713695000006330575860000064000"


def test_receipt_supplier_and_number() -> None:
    text = (
        "Recibo numero REC-2027-031\n"
        "Emitido por: Studio Luz Fotografia ME CNPJ 66.666.666/0001-66\n"
        "Valor: R$ 900,00\nVencimento: 22/02/2027"
    )
    result = extract_payable_fields(text)
    assert result.supplier_name == "Studio Luz Fotografia ME"
    assert result.document_number == "REC-2027-031"


def test_alternate_labels() -> None:
    text = (
        "Favorecido: Papelaria Horizonte LTDA\nDocumento 101\n"
        "Valor a pagar: R$ 500,00\nPrazo de pagamento: 20/01/2027"
    )
    result = extract_payable_fields(text)
    assert result.supplier_name == "Papelaria Horizonte LTDA"
    assert result.amount == Decimal("500.00")
    assert result.due_date == date(2027, 1, 20)
    assert result.missing_fields == ()
