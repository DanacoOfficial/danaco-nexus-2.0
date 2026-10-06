"""Składa skrypt orkiestracji do wznowienia: szablon + dane z aktualnym stanem kroków.

Kroki zakończone trafiają do `done`, kroki przerwane (w toku, w sprawdzaniu, zablokowane przez
niegotowe zależności) wracają do stanu `oczekuje`; kroki czekające na właściciela zostają zablokowane.
"""
import glob
import json
from pathlib import Path

R = Path("/danaco-projects/nexus-home/build/tools")
STAN = Path("/danaco-projects/nexus-home/build/state")
POZA_PLANEM = set()
CZEKA_NA_WLASCICIELA = set()
ONE = lambda k: k.startswith("one.")

dane = json.load(open(R / "args-orkiestracji-min.json"))
stany = {json.load(open(p))["krok"]: (p, json.load(open(p))) for p in glob.glob(str(STAN / "*.json"))}

done = sorted(k for k, (_, d) in stany.items() if d["stan"] == "zakonczony")
dane["done"] = done
BLOKADY = {
}
NOTATKI = {
    "witryna.02": "Ten krok tworzy także szkielet aplikacji witryny w Astro (apps/web) w repozytorium nexus-website: układ stron, budowa, podgląd, bramka. Kod i zasoby obecnej witryny kopiujesz z danaco-nexus-witryna i /danaco/nexus/danaco-nexus-pl (tylko odczyt) do nexus-website i przebudowujesz na kopii. Zakres wyłączonego kroku witryna.01 w części dotyczącej nowego repozytorium (łatki SEO, Z45, Z46) wykonujesz tutaj, na kopii.",
    "witryna.10": "Szkielet Astro powstaje w witryna.02 (nie w witryna.01, który jest poza planem). Kontynuuj gałąź krok/witryna.10 (PR nexus-website#2).",
}
NOWE_ZALEZNOSCI = {k: ["witryna.02"] for k in ("witryna.01", "witryna.03", "witryna.04", "witryna.05", "witryna.08", "witryna.09", "witryna.10", "witryna.11")}
INFRA = {"platforma.E31", "platforma.E33", "platforma.W05", "platforma.W07", "platforma.W08", "platforma.W09", "platforma.W10"}
NOTATKI["one.01"] = ("Decyzja admina 06.10.2026 (granica produktów): nexus-one jest repozytorium Nexusa 1.0 i zostaje nietknięte. "
    "Zakładasz nowe repozytorium Nexusa 2.0 DanacoGroup/nexus-browser (prywatne), kopiujesz do niego zawartość nexus-one z gałęzi main "
    "(kopia z historią przez klon do $TMPDIR i push do nowego zdalnego; nexus-one tylko do odczytu), w repozytorium głównym nexus-home "
    "przepinasz podmoduł products/apps/nexus-one na adres nexus-browser (git submodule set-url, commit i PR w nexus-home), "
    "a przebudowę układu z wiersza kroku wykonujesz w nexus-browser. Kryteria kroku sprawdzasz na nexus-browser.")
for x in [k[0] for k in dane["steps"] if k[0].startswith("one.") and k[0] != "one.01"]:
    NOTATKI[x] = "Repozytorium Nexus One w Nexusie 2.0 to DanacoGroup/nexus-browser (podmoduł products/apps/nexus-one w nexus-home wskazuje na nie po kroku one.01). Repozytorium nexus-one należy do Nexusa 1.0 — tylko odczyt."
dane["maxParallel"] = 256
ROZMIARY = json.load(open(R / "harmonogram-wynik.json"))
dane["sizes"] = {k: v.get("dur") for k, v in ROZMIARY.items() if isinstance(v.get("dur"), (int, float))}
NOTATKI["witryna.01"] = "Wariant dla Nexusa 2.0 z wiersza planu: wszystkie czynności w nowym repozytorium nexus-website (kopia kodu i łatek z danaco-nexus-witryna i /danaco/nexus/danaco-nexus-pl tylko do odczytu, bez zmiany nazwy starego repozytorium). Część mogła już wykonać witryna.02 — uzupełniasz brakujące elementy (łatki SEO 0001–0010, Z45, Z46, package.json name) i sprawdzasz kryteria na nexus-website."
for x in ("witryna.01",):
    for krok in dane["steps"]:
        if krok[0] == x:
            krok[5] = None
# Krok dodany decyzją właściciela 06.10.2026: po agent-nexus.01 przejście na Claude Agent SDK
if not any(k[0] == "agent-nexus.01a" for k in dane["steps"]):
    wzor = next(k for k in dane["steps"] if k[0] == "agent-nexus.01")
    dane["steps"].append(["agent-nexus.01a", ["agent-nexus.01"], wzor[2], wzor[3], wzor[4], None] + wzor[6:])
NOTATKI["agent-nexus.01a"] = ("Krok spoza wiersza planu (decyzja właściciela): kod przeniesiony w agent-nexus.01 korzysta z claude -p / Claude Code CLI; "
    "przerabiasz go na Claude Agent SDK z kluczem API (rozstrzygnięcie 27: sekret usługi, limit wydatków, zużycie na użytkownika i aplikację). "
    "Zakres dzielisz na części z osobnymi PR (pole pozostale_czesci), zaczynając od warstwy wywołania modelu.")
WSTRZYMANE = json.load(open(R / "wstrzymane.json")) if (R / "wstrzymane.json").exists() else {}
for krok in dane["steps"]:
    if krok[0] in WSTRZYMANE:
        krok[5] = WSTRZYMANE[krok[0]]
dane["notes"] = NOTATKI
for krok in dane["steps"]:
    if krok[0] in NOWE_ZALEZNOSCI:
        krok[1] = sorted(set(krok[1]) - {"witryna.01"} | set(NOWE_ZALEZNOSCI[krok[0]]))
    if krok[0].startswith("one."):
        krok[3] = "main"
        krok[5] = None
    if not krok[0].startswith("platforma.") and set(krok[1]) & INFRA:
        krok[1] = sorted((set(krok[1]) - INFRA) | ({"platforma.W04", "platforma.W06"} - set(dane["done"])))
    if krok[0] == "platforma.E33":
        krok[5] = None
    if krok[0] in BLOKADY:
        krok[5] = BLOKADY[krok[0]]

# Zależności wykryte przez wykonawców (stan „czeka”) zostają na stałe w danych planu
WYKRYTE = {}
for _, (_, d) in stany.items():
    for x in d.get("brakujace_kroki") or []:
        WYKRYTE.setdefault(d["krok"], set()).add(x)
ID = {k[0] for k in dane["steps"]}
for krok in dane["steps"]:
    nowe = {x for x in WYKRYTE.get(krok[0], ()) if x in ID and x != krok[0]}
    if nowe - set(krok[1]):
        krok[1] = sorted(set(krok[1]) | nowe)
przywrocone = []
for k, (p, d) in stany.items():
    if d["stan"] in ("w_toku", "do_weryfikacji", "zablokowany", "czeka", "przerwany") and k not in POZA_PLANEM | CZEKA_NA_WLASCICIELA and not ONE(k):
        d["stan"] = "oczekuje"
        d.pop("blokada", None)
        Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        przywrocone.append(k)

json.dump(dane, open(R / "args-orkiestracji-min.json", "w"), ensure_ascii=False)
szablon = (R / "orkiestracja-szablon.js").read_text()
(R / "nexus-2-budowa.js").write_text(szablon.replace("__DANE__", json.dumps(dane, ensure_ascii=False)))
print(f"done={len(done)} outside={len(dane['outside'])} przywrócone={sorted(przywrocone)}")

# Stan orkiestracji na dysku: co gotowe, co do kontynuacji (gałąź i plik postępu)
POSTEP = Path("/danaco-projects/nexus-home/build/progress")
kontynuacje = {k: {"galaz": d.get("galaz"), "postep": (POSTEP / f"{k}.md").exists()}
               for k, (_, d) in stany.items() if k in przywrocone or (POSTEP / f"{k}.md").exists() and d["stan"] != "zakonczony"}
json.dump({"gotowe": len(done), "razem": len(dane["steps"]), "kontynuacje": kontynuacje},
          open(STAN.parent / "logs" / "orchestration-state.json", "w"), ensure_ascii=False, indent=1)
