"""Zestawienie stanu budowy Nexus 2.0 dla właściciela: build/logs/status.md."""
import collections
import glob
import json
from pathlib import Path

B = Path("/danaco-projects/nexus-home/build")
NAZWY = {"oczekuje": "czeka na kolejkę", "w_toku": "w toku", "do_weryfikacji": "w sprawdzaniu", "czeka": "czeka na inne kroki",
         "zakonczony": "gotowe", "zablokowany": "zablokowane"}
S = [d for d in (json.load(open(p)) for p in glob.glob(str(B / "state" / "*.json"))) if not d["krok"].startswith("naprawa.")]
OPIS = {k: v["opis"] for k, v in json.load(open("/danaco-projects/nexus-home/build/tools/harmonogram-wynik.json")).items()}
c = collections.Counter(d["stan"] for d in S)
w = ["# Stan budowy Nexus 2.0", "", f"Kroków razem: {len(S)}", "", "| Stan | Liczba |", "|---|---|"]
w += [f"| {NAZWY.get(k, k)} | {v} |" for k, v in sorted(c.items(), key=lambda x: -x[1])]
for stan in ["zakonczony", "w_toku", "do_weryfikacji", "czeka", "zablokowany"]:
    lista = sorted(d["krok"] for d in S if d["stan"] == stan)
    if lista:
        w += ["", f"## {NAZWY[stan].capitalize()}", ""]
        for d in sorted((x for x in S if x["stan"] == stan), key=lambda x: x["krok"]):
            opis = (d.get("opis") or OPIS.get(d["krok"], ""))[:90].replace("|", "/")
            dop = f" — {(d.get('blokada') or '')[:160]}" if stan in ("zablokowany", "czeka") and d.get("blokada") else ""
            w.append(f"- `{d['krok']}` {opis}{dop}")
(B / "logs" / "status.md").write_text("\n".join(w) + "\n")
print(dict(c))
