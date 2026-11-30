# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Zestawienie stanu budowy Nexus 2.0 dla właściciela: build/workspace/dzienniki/stan-budowy.md."""

import collections
import glob
import json
from pathlib import Path

B = Path("/danaco-nexus/danaco-projects/danaco-nexus-2.0/build/workspace")
NAZWY = {
    "oczekuje": "czeka na kolejkę",
    "w_toku": "w toku",
    "do_weryfikacji": "w sprawdzaniu",
    "czeka": "czeka na inne kroki",
    "zakonczony": "gotowe",
    "zablokowany": "zablokowane",
}
S = [
    d
    for d in (json.loads(Path(p).read_text()) for p in glob.glob(str(B / "kroki" / "*.json")))
    if not d["krok"].startswith("naprawa.")
]
OPIS = {k: v["opis"] for k, v in json.loads((B / "dane" / "harmonogram.json").read_text()).items()}
c = collections.Counter(d["stan"] for d in S)
w = ["# Stan budowy Nexus 2.0", "", f"Kroków razem: {len(S)}", "", "| Stan | Liczba |", "|---|---|"]
w += [f"| {NAZWY.get(k, k)} | {v} |" for k, v in sorted(c.items(), key=lambda x: -x[1])]
for stan in ["zakonczony", "w_toku", "do_weryfikacji", "czeka", "zablokowany"]:
    lista = sorted(d["krok"] for d in S if d["stan"] == stan)
    if lista:
        w += ["", f"## {NAZWY[stan].capitalize()}", ""]
        for d in sorted((x for x in S if x["stan"] == stan), key=lambda x: x["krok"]):
            opis = (d.get("opis") or OPIS.get(d["krok"], ""))[:90].replace("|", "/")
            dop = (
                f" — {(d.get('blokada') or '')[:160]}"
                if stan in ("zablokowany", "czeka") and d.get("blokada")
                else ""
            )
            w.append(f"- `{d['krok']}` {opis}{dop}")
(B / "dzienniki" / "stan-budowy.md").write_text("\n".join(w) + "\n")
print(dict(c))
