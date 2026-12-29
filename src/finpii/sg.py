"""Rules for Singapore."""
from __future__ import annotations

import re

from .common import NUM_L, NUM_R, SEP, always, digits
from .english import english_rules, labelled
from .rules import Context, Rule


def nric_checksum(s: str) -> bool:
    """NRIC/FIN check letter. A widely known method, not an official document; M follows public implementations."""
    s = s.upper()
    r = ({"S": 0, "T": 4, "F": 0, "G": 4, "M": 3}[s[0]] + sum(int(c) * w for c, w in zip(s[1:8], (2, 7, 6, 5, 4, 3, 2)))) % 11
    table = "JZIHGFEDCBA" if s[0] in "ST" else "XWUTRQPNJLK" if s[0] == "M" else "XWUTRQPNMLK"
    return s[8] == table[r]


def uen_checksum(s: str) -> bool:
    """Check letter of a business number (UEN), as published in python-stdnum."""
    if len(s) == 9:
        return s[8] == "XMKECAWLJDB"[sum(int(c) * w for c, w in zip(s, (10, 4, 9, 3, 8, 2, 7, 1))) % 11]
    if s[0].isdigit():
        return s[9] == "ZKCMDNERGWH"[sum(int(c) * w for c, w in zip(s, (10, 8, 6, 4, 9, 7, 5, 3, 1))) % 11]
    a = "ABCDEFGHJKLMNPQRSTUVWX0123456789"
    if any(c not in a for c in s):
        return False
    return s[9] == a[(sum(a.index(c) * w for c, w in zip(s, (4, 3, 5, 3, 10, 2, 2, 5, 7))) - 5) % 11]


_nric_label = labelled(r"NRIC|\bFIN\b|identity card|\bIC\b")
_uen_label = labelled(r"\bUEN\b|registration n|company|business", 25)
_phone_label = labelled(r"tel|phone|mobile|contact|call|whatsapp|\bHP\b|paynow", 20)
_bank_label = labelled(r"\b(?:DBS|POSB|OCBC|UOB|HSBC|Citibank|Maybank|CIMB|Standard Chartered|Trust Bank|GXS|MariBank)\b|account|a/c|acct|bank|giro|\bFAST\b", 35)


def _nric(m: re.Match, c: Context):
    if nric_checksum(m.group()):
        return True, "NRIC/FIN format and check letter match"
    if _nric_label(c):
        return True, "labelled as NRIC/FIN (check letter does not match)"
    return False, "looks like an NRIC/FIN but the check letter does not match"


def _uen(m: re.Match, c: Context):
    ok = uen_checksum(m.group())
    if _uen_label(c):
        return True, "labelled as a UEN"
    return (True, "UEN format and check letter match") if ok else None


def _phone(m: re.Match, c: Context):
    d = digits(m.group())[-8:]
    if d.startswith("99") and not m.group().startswith("+"):
        return None
    if d[0] in "89" and (m.group()[0] == "+" or _phone_label(c) or len(m.group()) > 8):
        return True, "Singapore mobile number format"
    if d[0] in "36" and (m.group()[0] == "+" or _phone_label(c)):
        return False, "Singapore landline, may belong to a business"
    return (False, "eight digits like a mobile number") if d[0] in "89" else None


def _account(m: re.Match, c: Context):
    if not 7 <= len(digits(m.group())) <= 19:
        return None
    return (True, "labelled as a bank account number") if _bank_label(c) else None


_UNIT = r"#\s?B?\d{1,3}\s?-\s?\d{1,5}[A-Z]?"

RULES: tuple[Rule, ...] = (
    *english_rules(r"S\$|SGD|\$", r"SGD|Singapore dollars", credit_score=r"\d{3,4}|\d,\d{3}"),
    Rule("NRIC", re.compile(r"(?<![A-Za-z\d])[STFGM]\d{7}[A-Z](?![A-Za-z\d])"), _nric, 100),
    Rule("NRIC", re.compile(r"(?<![A-Za-z\d])[STFGMX*x][*xX]{4}\d{3}[A-Z](?![A-Za-z\d])"),
         lambda m, c: (False, "partly masked NRIC/FIN"), 99),
    Rule("CPF_NO", re.compile(r"CPF\s?(?:account)?\s?(?:number|no\.?)?\s?(?:is)?\s?[:=]?\s?(?P<v>[ST][ABCDF]\d{6}[A-Z])(?![A-Za-z\d])", re.I), always("labelled as a CPF account number"), 98),
    Rule("PASSPORT", re.compile(r"passport[\s_]?(?:number|no\.?)?" + SEP + r"(?P<v>[A-Z]{0,2}\d{6,9}[A-Z]?)(?![A-Za-z\d])", re.I), always("labelled as a passport number"), 98),
    Rule("BUSINESS_NO", re.compile(r"(?<![A-Za-z\d])(?:\d{8}[A-Z]|(?:19|20)\d{7}[A-Z]|[ST]\d{2}[A-Z]{2}\d{4}[A-Z])(?![A-Za-z\d])"), _uen, 88),
    Rule("PHONE", re.compile(rf"{NUM_L}(?:\+65[ -]?)?[3689]\d{{3}}[ -]?\d{{4}}{NUM_R}|\+65[ -]?[3689]\d{{3}}[ -]?\d{{4}}{NUM_R}"), _phone, 80),
    Rule("ACCOUNT", re.compile(rf"{NUM_L}(?:\d{{3,4}}-\d{{1,6}}-\d{{1,6}}(?:-\d{{1,3}})?|\d{{9,16}}){NUM_R}"), _account, 82),
    Rule("ADDRESS", re.compile(
        rf"(?<![A-Za-z\d])(?:(?:Blk|Block)\s)?\d{{1,4}}[A-Z]?\s(?:[A-Z][A-Za-z'.]{{0,20}},?\s|\d{{1,3}},?\s){{1,6}}(?:{_UNIT},?\s{{0,2}})?(?:[A-Z][A-Za-z'.]{{0,20}},?\s){{0,4}}(?:Singapore\s|S\s?)\(?\d{{6}}\)?(?!\d)"),
         always("street address with a postal code"), 60),
    Rule("ADDRESS", re.compile(rf"(?<![A-Za-z\d])(?:(?:Blk|Block)\s\d{{1,4}}[A-Z]?|\d{{1,4}}[A-Z]?)\s(?:[A-Z][A-Za-z'.]{{0,20}},?\s|\d{{1,3}},?\s){{1,6}}{_UNIT}"),
         always("address with a unit number"), 59),
    Rule("ADDRESS", re.compile(r"(?<![A-Za-z])(?:Singapore\s|S)\(?\d{6}\)?(?!\d)"), lambda m, c: (False, "postal code only"), 30),
    Rule("ADDRESS", re.compile(r"(?<![A-Za-z])Singapore(?:[ ,]{1,2}(?:[A-Z@][\w'()@-]{0,20}|\d{1,3})){0,9}[ ,]{1,2}(?P<v>\d{6})(?!\d)"), lambda m, c: (False, "postal code after a place name"), 14),
    Rule("ADDRESS", re.compile(r"(?<![\w.,$#-])(?:\d{1,4}[A-Z]?,?[ ])?(?:Jalan|Jln|Lorong|Lor)(?:[ ](?:[A-Z][A-Za-z']{1,20}|\d{1,3}[A-Z]?)){1,3}(?:,?[ ](?:No\.?[ ]|#)?\d{1,4}[A-Z]?)?(?![\w%/:.-]\w)"), lambda m, c: (False, "Singapore street name"), 15),
    Rule("VEHICLE", re.compile(r"(?:vehicle|car|plate|licence|license)\s?(?:plate|registration)?\s?(?:number|no\.?)?\s?(?:is)?\s?[:=]?\s?(?P<v>(?-i:S[A-Z]{2}\s?\d{1,4}\s?[A-Z]))(?![A-Za-z\d])", re.I),
         always("labelled as a vehicle number"), 65),
)
