import re, sys, os
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
md = open(os.path.join(here, "md_claims.txt"), encoding="utf-8").read()
def section(name):
    m = re.search(r"### %s\n(.*?)(?=\n### |\Z)" % re.escape(name), md, re.S)
    return m.group(1).strip()
T_X, T_EX, T_U, T_EC = section("contradicted"), section("needs engine: refuted"), section("unsupported"), section("EC all")
T_PAIRS = open(os.path.join(here, "md_pairs.txt"), encoding="utf-8").read().strip()
T_PAIRS = T_PAIRS[T_PAIRS.index("| A | B |"):]
C_CLAIMS = open(os.path.join(here, "cnt_claims.txt"), encoding="utf-8").read().strip()
C_PAIRS = open(os.path.join(here, "cnt_pairs.txt"), encoding="utf-8").read().strip()
C_LAT = open(os.path.join(here, "cnt_lattice.txt"), encoding="utf-8").read().strip()
body = open(os.path.join(here, "doc_body.md"), encoding="utf-8").read()
for k, v in (("@@T_X@@", T_X), ("@@T_EX@@", T_EX), ("@@T_U@@", T_U), ("@@T_EC@@", T_EC), ("@@T_PAIRS@@", T_PAIRS),
             ("@@C_CLAIMS@@", C_CLAIMS), ("@@C_PAIRS@@", C_PAIRS), ("@@C_LAT@@", C_LAT)):
    assert k in body, k
    body = body.replace(k, v)
assert "@@" not in body
open("/home/user/florent-code-league/docs/rules-audit.md", "w", encoding="utf-8").write(body)
print("written", len(body.splitlines()), "lines")
