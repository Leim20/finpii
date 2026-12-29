"""Singapore. NRIC/FIN values are computed."""
import pytest

from finpii import scan
from finpii.sg import nric_checksum, uen_checksum


def found(text):
    return {(e.type, e.text): e.status.value for e in scan(text, country="sg").entities}


@pytest.mark.parametrize("text, expected", [
    ("NRIC: S1234567D", {("NRIC", "S1234567D"): "confirmed"}),
    ("FIN G1234567X", {("NRIC", "G1234567X"): "confirmed"}),
    ("M1234567K", {("NRIC", "M1234567K"): "confirmed"}),
    ("NRIC: S1234567A", {("NRIC", "S1234567A"): "confirmed"}),  # with a label, typos are found too
    ("Serial S1234567A", {("NRIC", "S1234567A"): "suspected"}),
    ("NRIC S****567D", {("NRIC", "S****567D"): "suspected"}),
    ("Call +65 9123 4567", {("PHONE", "+65 9123 4567"): "confirmed"}),
    ("Office +65 6123 4567", {("PHONE", "+65 6123 4567"): "suspected"}),
    ("Hotline 1800 123 4567", {}),
    ("DBS account 012-345678-9", {("ACCOUNT", "012-345678-9"): "confirmed"}),
    ("Passport No: K1234567E", {("PASSPORT", "K1234567E"): "confirmed"}),
    ("CPF account number SA123456D", {("CPF_NO", "SA123456D"): "confirmed"}),
    ("UEN 197401143C", {("BUSINESS_NO", "197401143C"): "confirmed"}),
    ("Vehicle number SGX1234A", {("VEHICLE", "SGX1234A"): "confirmed"}),
    ("DOB: 3 March 1985", {("BIRTH_DATE", "3 March 1985"): "confirmed"}),
    ("Date of birth 31/02/1985", {}),
    ("Account holder: TAN WEI MING", {("PERSON", "TAN WEI MING"): "confirmed"}),
    ("Mdm Siti binte Rahman called", {("PERSON", "Siti binte Rahman"): "confirmed"}),
    ("Company name: Merlion Trading Pte Ltd", {}),
    ("Dear Customer, your statement is ready", {}),
])
def test_identifiers(text, expected):
    assert found(text) == expected


@pytest.mark.parametrize("fact, key", [
    ("Credit score: 1920", ("CREDIT_SCORE", "1920")),
    ("Credit score 1,850.", ("CREDIT_SCORE", "1,850")),
    ("Outstanding balance of S$12,500.00", ("LOAN", "S$12,500.00")),
    ("Account is 60 days past due", ("DELINQUENCY", "60 days past due")),
    ("Monthly salary: SGD 6,200", ("INCOME", "SGD 6,200")),
    ("Net worth of S$1.2 million", ("ASSET", "S$1.2 million")),
    ("He is an undischarged bankrupt", ("DEBT_RELIEF", "undischarged bankrupt")),
    ("Sum assured: S$200,000", ("INSURANCE", "S$200,000")),
    ("Diagnosed with type 2 diabetes", ("HEALTH", "type 2 diabetes")),
])
def test_facts_need_a_person(fact, key):
    assert found(fact) == {key: "suspected"}
    assert found(f"Name: Tan Wei Ming\n{fact}")[key] == "confirmed"


@pytest.mark.parametrize("text", [
    "Customers with a credit score above 1,800",
    "Personal loan of up to S$50,000 for customers with income above S$30,000",
    "Minimum salary: S$3,000 or more required",
    "Terms and Conditions apply. Visit our branch at Raffles Place.",
])
def test_general_text_is_not_personal(text):
    assert found(text) == {}


@pytest.mark.parametrize("value", ["1,85", "1,8500", "1,850.50", "1,850,000"])
def test_credit_score_does_not_match_partial_numbers(value):
    assert found(f"Credit score: {value}") == {}


def test_checksums():
    assert all(map(nric_checksum, ["S1234567D", "T1234567J", "F1234567N", "G1234567X", "M1234567K"]))
    assert not nric_checksum("S1234567E")
    assert all(map(uen_checksum, ["00192200M", "197401143C", "T01FC6132D"]))
