export const meta = {
  name: 'nexus-2-budowa',
  description: 'Budowa Nexus 2.0: wykonanie kroków planu przez agentów (Sonnet), weryfikacja i scalenie PR, kolejne kroki po spełnieniu zależności',
  whenToUse: 'Wykonanie planu plan-wykonawczy-nexus.md krok po kroku; wznawianie po przerwaniu przez resumeFromRunId',
  phases: [
    { title: 'Wykonanie', detail: 'agent wykonawca kroku: drzewo robocze, etapy z commitami, bramka, PR' },
    { title: 'Weryfikacja', detail: 'weryfikator (Opus): kryteria, gate.txt i diff, bez zmian w kodzie', model: 'opus' },
    { title: 'Scalenie', detail: 'automat kolejki scalania na repozytorium: scalenie main, bramka, gh pr merge' },
  ],
}

const DANE = __DANE__
const EXEC = DANE.exec
const HOME = DANE.home
const DOCS = DANE.docs
const MAX = DANE.maxParallel
const KROKI = DANE.steps.map(([id, deps, repo, base, plan, blokada, modul]) => ({ id, deps, repo, base, plan, blokada, modul }))
const IDS = new Set(KROKI.map(k => k.id))
const ZAKONCZONE = new Set(DANE.done || [])
const POZA = (DANE.outside || []).join(', ')
const NOTATKI = DANE.notes || {}
const notatka = k => NOTATKI[k.id] ? `\nUstalenia admina dla tego kroku (wiążące, mają pierwszeństwo przed wierszem planu):\n${NOTATKI[k.id]}\n` : ''

const WYNIK_WYKONANIA = {
  type: 'object',
  properties: {
    stan: { type: 'string', enum: ['do_weryfikacji', 'czeka', 'zablokowany'] },
    brakujace_kroki: { type: 'array', items: { type: 'string' } },
    pr_url: { type: 'string' },
    czesciowy: { type: 'boolean' },
    podsumowanie: { type: 'string' },
    blokada: { type: 'string' },
    kryteria: { type: 'array', items: { type: 'object', properties: { kryterium: { type: 'string' }, wynik: { type: 'string' } }, required: ['kryterium', 'wynik'] } },
  },
  required: ['stan', 'podsumowanie'],
}
const WYNIK_WERYFIKACJI = {
  type: 'object',
  properties: {
    stan: { type: 'string', enum: ['zakonczony', 'do_poprawy', 'zablokowany'] },
    uwagi: { type: 'string' },
    blokada: { type: 'string' },
  },
  required: ['stan', 'uwagi'],
}

const ZASADY = `Zasady:
- Dokumentacja tylko do odczytu: ${DOCS}. Wiersz kroku czytasz z pliku planu; z architektury tylko wskazane rozdziały, fragmentami. Wiążą: architektura-nexus.md rozdz. 0.4 (rozstrzygnięcia 20–27) i zał. A.13 (układ repozytorium, pliki ≤ 400 linii, funkcje ≤ 60 linii), nazwy w kodzie z ${DOCS}/glossary-names.md.
- Nexus 1.0 (repozytoria danaco-nexus, danaco-nexus-witryna, nexus-one i ich katalogi w /danaco/nexus) tylko do odczytu i kopiowania; pracujesz wyłącznie w repozytoriach Nexusa 2.0. Nexus One w 2.0 = nexus-browser.
- Ścieżki /danaco/nexus/… z dokumentacji tłumaczysz na /danaco-projects/nexus-home/{releases,registries,pipeline,environments,build}/…; sekrety w /etc/danaco/nexus-home/<obszar>/ (0700/0600, ścieżki z apps/server/secrets_manifest.py), dzienniki w /danaco-services/logs/nexus-home/. Zmiany systemowe (sudo) tylko dla nowych zasobów Nexusa 2.0, po sprawdzeniu kolizji; każdy zasób wpisujesz do ${EXEC}/logs/system-resources.md. Istniejących usług, kont, Caddy i DNS obecnego systemu nie zmieniasz.
- GitHub wyłącznie jako zdalne repozytorium: bez .github/workflows, Actions i runnerów. Infrastruktura dostarczania (runnery, rejestr artefaktów, przedsionek, promocja) nie jest warunkiem: kryteria CI, rejestru i wdrożenia spełniasz lokalnie, a wdrożenie dopisujesz wierszem do ${EXEC}/logs/deferred-delivery.md.
- Bramka: \`nexus-releases gate\` z profilem repozytorium, a bez profilu pełne testy i lintery (Python przez uv w wersji z pyproject.toml: UV_PROJECT_ENVIRONMENT=$TMPDIR/venv-<krok> uv sync; JS przez pnpm install --frozen-lockfile). Każdy przyrost testujesz od razu. Czerwona bramka, bez wyjątków, oznacza brak scalenia. Pełny wynik zapisujesz w ${EXEC}/logs/<krok>/gate.txt.
- Oszczędny kontekst: wynik testów i bramki kierujesz do pliku, a do rozmowy bierzesz tylko błędy i podsumowanie (tail, grep); pliki czytasz fragmentami; nie wklejasz długich logów.
- Wielkość: jeśli zakres wymaga więcej niż ok. 60 tur albo zmian w wielu modułach, dzielisz go na części; oddajesz pierwszą część jako osobny PR, pozostałe części zapisujesz w pliku stanu (pole "pozostale_czesci") i zwracasz czesciowy: true.
- Claude w Nexusie 2.0 wyłącznie przez Claude Agent SDK z kluczem API (sekret usługi, limit wydatków, zużycie na użytkownika i aplikację); bez Claude Code CLI i kont subskrypcyjnych.
- Teksty dla klientów: kryterium „kompletne i poprawne językowo”; plik dopisujesz do ${EXEC}/logs/texts-for-approval.md. Żaden krok nie czeka na właściciela, poza zmianą w Nexusie 1.0, nowym pakietem systemowym albo wydatkiem; inne decyzje podejmujesz sam i dopisujesz do ${EXEC}/logs/decisions.md. Nie dodajesz procedur ani warunków spoza wiersza kroku i tych zasad.
- Git: -c user.name="Danaco Admin" -c user.email=dnaharnowicz@naharnowicz.com.pl; push przez -c credential.helper= -c credential.helper='!gh auth git-credential'; małe commity po polsku ze stopką "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>". Bez kopii zapasowych i sekretów w kodzie i dziennikach; kasowanie przez rm.
- Postęp na dysku na bieżąco: po każdym ukończonym etapie commit i push na gałęzi kroku oraz aktualizacja ${EXEC}/progress/<krok>.md (Zrobione, Zostało, Ustalenia, Problemy). Jeśli ten plik już istnieje, krok był przerwany: czytasz tylko go i \`git diff --stat origin/<baza>...krok/<krok>\` i zaczynasz od pierwszego niezrobionego etapu na tej samej gałęzi.
- Przed pracą czytasz ${EXEC}/notes/wszystkie.md i ${EXEC}/notes/<krok>.md, jeśli istnieją; mają pierwszeństwo.`

const ROZMIAR = DANE.sizes || {}
const MALY = k => (ROZMIAR[k.id] ?? 99) <= 1
const MAKS_PARTIA = 3
const lista = ks => ks.map(x => `\`${x.id}\``).join(', ')
const notatki = ks => ks.map(notatka).join('')

function wykonanie(ks, uwagi) {
  const k = ks[0]
  const dir = `${HOME}/${k.repo}`
  const wiele = ks.length > 1
  return `Pracujesz i raportujesz wyłącznie po polsku.

Jesteś wykonawcą ${wiele ? `połączonych drobnych kroków ${lista(ks)} (to samo repozytorium i moduł; wykonujesz je razem w jednej gałęzi krok/${k.id} i jednym PR, każdy krok w pełnym zakresie)` : `kroku \`${k.id}\``} planu Nexus 2.0. Plik planu: ${DOCS}/${k.plan} (znajdź wiersze ${lista(ks)}).
Repozytorium składnika: ${dir} (podmoduł repozytorium głównego ${HOME}; zdalne origin na GitHubie DanacoGroup)${k.modul ? `. Nexus AI to jedna aplikacja z modułami (rozstrzygnięcie wiążące 23): ten krok dotyczy modułu "${k.modul}" — pracujesz w repozytorium nexus-ai w packages/${k.modul}/ (pakiety domain/, api/, ui/), migrations/${k.modul}/, tests/…/${k.modul}/ i w apps/ (procesy modułu nazwane ${k.modul}-<rola>); nazwy repozytoriów nexus-${k.modul === 'agent' ? 'agent' : k.modul} z dokumentacji czytaj jako ten moduł` : ''}. Gałąź bazowa: ${k.base}.
Drzewo robocze: ${EXEC}/worktrees/${k.id} na gałęzi krok/${k.id}. Załóż je poleceniem: git -C ${dir} fetch origin, potem git -C ${dir} worktree add ${EXEC}/worktrees/${k.id} -b krok/${k.id} origin/${k.base}. Jeśli drzewo albo gałąź już istnieje (wznowienie), kontynuuj od ostatniego commitu i dziennika ${EXEC}/logs/${k.id}.md. Jeśli na GitHubie jest już gałąź origin/krok/<krok> albo otwarty PR tej gałęzi dla któregokolwiek z kroków (poprzedni przebieg), kontynuuj na niej i używaj istniejącego PR zamiast tworzyć nowy.
Jeśli wiersz kroku wskazuje inne repozytorium niż powyższe (np. kroki r09 albo pakiety w innym składniku), pracuj w tamtym repozytorium Nexusa 2.0 tak samo (osobne drzewo ${EXEC}/worktrees/${k.id}-<id>).
${notatki(ks)}${uwagi ? `\nUwagi weryfikatora z poprzedniej rundy (do poprawienia na tej samej gałęzi):\n${uwagi}\n` : ''}
${ZASADY}

Przebieg:
1. Przeczytaj wiersze kroków i potrzebne rozdziały architektury. Zapisz plan etapów w plikach stanu ${ks.map(x => `${EXEC}/state/${x.id}.json`).join(', ')} (pole "etapy", "stan": "w_toku", "galaz": "krok/${k.id}") i dopisuj postęp do ${EXEC}/logs/${k.id}.md.
2. Wykonaj zakres w całości, etapami z commitami. Kod kompletny i działający, bez atrap w kodzie produkcyjnym.
3. Uruchom kryteria ukończenia z wierszy kroków (te, które da się uruchomić bez zmian systemowych) i zapisz wyniki; wynik bramki w ${EXEC}/logs/${k.id}/gate.txt.
4. Scal aktualny origin/${k.base} do gałęzi, wypchnij ją i otwórz PR do ${k.base} poleceniem gh pr create (tytuł: "${ks.map(x => x.id).join(' + ')}: <krótki opis>", opis po polsku: zakres każdego kroku, kryteria z wynikami, zrzuty, decyzje; na końcu linia "🤖 Generated with [Claude Code](https://claude.com/claude-code)").
5. Jeśli kroku nie da się wykonać tylko dlatego, że nie są jeszcze gotowe inne kroki tego planu, NIE blokuj go: zwróć stan "czeka" i w brakujace_kroki identyfikatory tych kroków, bez commitów; zapisz je też w plikach stanu w polu "brakujace_kroki". Kroki poza planem (${POZA}) nie są zależnościami.
6. Ustaw w plikach stanu "stan": "do_weryfikacji" (albo "zablokowany" z polem "blokada" wyłącznie wtedy, gdy potrzebna jest decyzja właściciela, której nie możesz podjąć sam, albo pakiet systemowy) oraz "ostatni_commit".
Zwróć: stan, pr_url, czesciowy, podsumowanie (2–4 zdania), blokada (jeśli jest), brakujace_kroki (przy stanie czeka), kryteria z wynikami.`
}

function weryfikacja(ks, w) {
  const k = ks[0]
  const dir = `${HOME}/${k.repo}`
  return `Pracujesz i raportujesz wyłącznie po polsku.

Jesteś weryfikatorem ${ks.length > 1 ? `połączonych kroków ${lista(ks)}` : `kroku \`${k.id}\``} planu Nexus 2.0 (plik planu ${DOCS}/${k.plan}). Wykonawca zgłosił: ${w.podsumowanie}
Kryteria według wykonawcy: ${JSON.stringify(w.kryteria || [])}
PR: ${w.pr_url || '(brak adresu — znajdź PR gałęzi krok/' + k.id + ' poleceniem gh pr list w ' + dir + ')'}. Drzewo robocze: ${EXEC}/worktrees/${k.id}.
${notatki(ks)}
${ZASADY}

Weryfikacja nie powtarza pracy wykonawcy. Sprawdzasz:
1. Diff PR względem zakresu z wierszy kroków: czy zakres jest pokryty, czy zmiany przestrzegają zasad (granica Nexusa 1.0, zał. A.13, nazwy ze słownika, sekrety, rozstrzygnięcie 22 dla ekranów — zrzuty w ${EXEC}/logs/${k.id}/).
2. Kryteria: przejrzyj wyniki wykonawcy i ${EXEC}/logs/${k.id}/gate.txt; sam uruchamiasz tylko kryteria, których wynik jest wątpliwy albo niepodany, oraz bramkę repozytorium (testy i lintery) jeden raz na gałęzi scalonej z aktualnym main. Nie przepisujesz i nie rozbudowujesz kodu wykonawcy.
3. Nie commitujesz, nie wypychasz, nie poprawiasz kodu i nie scalasz. Przy czerwonej bramce (także „środowisko”, „niestabilne testy”) albo jakimkolwiek braku zwracasz "do_poprawy" z pełną listą błędów. Brak gate.txt to błąd.
4. Gdy bramka jest zielona i kryteria spełnione, zwracasz "zakonczony" — scalenie wykona automat kolejki scalania.
Zwróć: stan (zakonczony / do_poprawy / zablokowany), uwagi, blokada (jeśli jest).`
}

const WYNIK_SCALENIA = {
  type: 'object',
  properties: { stan: { type: 'string', enum: ['scalony', 'do_poprawy'] }, uwagi: { type: 'string' } },
  required: ['stan', 'uwagi'],
}
function scalenie(ks, w) {
  const k = ks[0]
  const dir = `${HOME}/${k.repo}`
  return `Pracujesz i raportujesz wyłącznie po polsku.

Jesteś automatem kolejki scalania repozytorium ${dir} (Nexus 2.0). PR: ${w.pr_url || 'gałąź krok/' + k.id}. Kroki: ${lista(ks)}. Drzewo robocze: ${EXEC}/worktrees/${k.id}.
Nie zmieniasz kodu poza rozwiązaniem konfliktu scalenia. Kolejno: git fetch origin; scal origin/${k.base} do gałęzi krok/${k.id} (konflikty rozwiąż z zachowaniem zmian obu stron); uruchom bramkę \`nexus-wydania bramka\` z profilem repozytorium (gdy brak profilu — pełne testy i lintery) i zapisz wynik w ${EXEC}/logs/${k.id}/gate.txt (polecenie, data, commit, pełny wynik). Czerwona bramka, bez wyjątków: nie scalasz, zwracasz "do_poprawy" z listą błędów. Zielona: wypchnij (git -c credential.helper= -c credential.helper='!gh auth git-credential' push), scal gh pr merge --squash --delete-branch, usuń drzewo robocze (git -C ${dir} worktree remove ${EXEC}/worktrees/${k.id}), ustaw "stan": "zakonczony" w ${ks.map(x => `${EXEC}/state/${x.id}.json`).join(', ')} i dopisz wynik do ${EXEC}/logs/${k.id}.md. Nie dotykasz repozytoriów Nexusa 1.0. Zwróć stan i uwagi.`
}

const kolejkiScalania = {}
function wKolejce(repo, fn) {
  const wynik = (kolejkiScalania[repo] || Promise.resolve()).then(() => fn())
  kolejkiScalania[repo] = wynik.catch(() => null)
  return wynik
}

let wstrzymajStarty = false
async function ponawiaj(fn) {
  const r = await fn()
  if (!r && !wstrzymajStarty) {
    wstrzymajStarty = true
    log('agent przerwany (limit konta albo błąd API): nowe kroki nie startują, rozpoczęte kończą pracę')
  }
  return r
}

async function wykonajPartie(ks) {
  const k = ks[0]
  const nazwa = ks.map(x => x.id).join('+')
  let uwagi = ''
  for (let runda = 1; runda <= 3; runda++) {
    const w = await ponawiaj(() => agent(wykonanie(ks, uwagi), { label: `${nazwa} wykonanie${runda > 1 ? ' ' + runda : ''}`, phase: 'Wykonanie', schema: WYNIK_WYKONANIA, model: 'sonnet' }))
    if (!w) return { stan: 'przerwany', blokada: 'agent wykonawca przerwany (limit lub błąd API) — do wznowienia' }
    if (w.stan === 'czeka') return { stan: 'czeka', brakujace: (w.brakujace_kroki || []), blokada: w.podsumowanie }
    if (w.stan === 'zablokowany') return { stan: 'zablokowany', blokada: w.blokada || w.podsumowanie, pr_url: w.pr_url }
    const v = await ponawiaj(() => agent(weryfikacja(ks, w), { label: `${nazwa} weryfikacja${runda > 1 ? ' ' + runda : ''}`, phase: 'Weryfikacja', schema: WYNIK_WERYFIKACJI, model: 'opus' }))
    if (!v) return { stan: 'przerwany', blokada: 'agent weryfikujący przerwany (limit lub błąd API) — do wznowienia', pr_url: w.pr_url }
    if (v.stan === 'zakonczony') {
      const m = await wKolejce(k.repo, () => ponawiaj(() => agent(scalenie(ks, w), { label: `${nazwa} scalenie`, phase: 'Scalenie', schema: WYNIK_SCALENIA, model: 'sonnet', effort: 'low' })))
      if (!m) return { stan: 'przerwany', blokada: 'automat scalania przerwany — do wznowienia', pr_url: w.pr_url }
      if (m.stan === 'scalony') return w.czesciowy ? { stan: 'czesc', pr_url: w.pr_url } : { stan: 'zakonczony', pr_url: w.pr_url, podsumowanie: w.podsumowanie }
      uwagi = m.uwagi
      continue
    }
    if (v.stan === 'zablokowany') return { stan: 'zablokowany', blokada: v.blokada || v.uwagi, pr_url: w.pr_url }
    uwagi = v.uwagi
  }
  return { stan: 'zablokowany', blokada: 'trzy rundy poprawek bez akceptacji weryfikatora' }
}

const stan = {}
for (const k of KROKI) stan[k.id] = ZAKONCZONE.has(k.id) ? 'zakonczony' : k.blokada ? 'zablokowany' : 'oczekuje'
const oczekiwania = {}
const wykryteZaleznosci = []
const gotowy = k => stan[k.id] === 'oczekuje' && k.deps.every(d => !IDS.has(d) || stan[d] === 'zakonczony')
const biegnace = new Map()
const wyniki = []
for (const k of KROKI) if (k.blokada) wyniki.push({ id: k.id, stan: 'zablokowany', blokada: k.blokada })
let ostatniRaport = Math.floor(ZAKONCZONE.size / 50)

const czesci = {}
function zakonczKrok(id, r) {
  if (r.stan === 'czesc') {
    czesci[id] = (czesci[id] || 0) + 1
    if (czesci[id] <= 8) { stan[id] = 'oczekuje'; return }
    r = { ...r, stan: 'zablokowany', blokada: 'ponad 8 części bez ukończenia kroku' }
  }
  if (r.stan === 'zablokowany' && r.blokada) {
    const wsk = [...new Set((r.blokada.match(/[a-z][a-z0-9-]*\.[A-Z]?\d+[ab]?/g) || []))].filter(d => IDS.has(d) && d !== id && stan[d] !== 'zakonczony')
    if (wsk.length) r = { ...r, stan: 'czeka', brakujace: wsk }
  }
  if (r.stan === 'czeka') {
    const k = KROKI.find(x => x.id === id)
    const nowe = (r.brakujace || []).filter(d => IDS.has(d) && d !== id && stan[d] !== 'zakonczony' && !k.deps.includes(d))
    oczekiwania[id] = (oczekiwania[id] || 0) + 1
    if (nowe.length && oczekiwania[id] <= 3) {
      k.deps.push(...nowe)
      wykryteZaleznosci.push({ krok: id, zalezy_od: nowe })
      log(`zależność wykryta: ${id} ← ${nowe.join(', ')}`)
      stan[id] = 'oczekuje'
      return
    }
    r = { ...r, stan: 'zablokowany' }
  }
  if (r.stan === 'przerwany') { stan[id] = 'przerwany'; wyniki.push({ id, ...r }); return }
  stan[id] = r.stan === 'zakonczony' ? 'zakonczony' : 'zablokowany'
  wyniki.push({ id, ...r })
  if (stan[id] === 'zablokowany') log(`${id}: zablokowany — ${r.blokada || ''}`)
}

while (true) {
  for (const k of KROKI) {
    if (wstrzymajStarty || biegnace.size >= MAX) break
    if (!gotowy(k)) continue
    const ks = [k]
    if (MALY(k)) {
      for (const g of KROKI) {
        if (ks.length >= MAKS_PARTIA) break
        if (g !== k && MALY(g) && gotowy(g) && g.repo === k.repo && (g.modul || '') === (k.modul || '') && g.plan === k.plan) ks.push(g)
      }
    }
    for (const x of ks) stan[x.id] = 'w_toku'
    const ids = ks.map(x => x.id)
    biegnace.set(k.id, wykonajPartie(ks).then(r => ({ ids, r }), () => ({ ids, r: { stan: 'zablokowany', blokada: 'błąd przebiegu' } })))
  }
  if (!biegnace.size) break
  const { ids, r } = await Promise.race(biegnace.values())
  biegnace.delete(ids[0])
  for (const id of ids) zakonczKrok(id, r)
  const zak = Object.values(stan).filter(s => s === 'zakonczony').length
  if (Math.floor(zak / 50) > ostatniRaport) {
    ostatniRaport = Math.floor(zak / 50)
    const zab = KROKI.filter(x => stan[x.id] === 'zablokowany').map(x => x.id)
    log(`Stan: ${zak}/${KROKI.length} gotowe; zablokowane: ${zab.join(', ') || 'brak'}`)
  }
}

const czekajace = KROKI.filter(k => stan[k.id] === 'oczekuje').map(k => k.id)
return {
  zakonczone: wyniki.filter(w => w.stan === 'zakonczony').map(w => ({ id: w.id, pr: w.pr_url })),
  zablokowane: wyniki.filter(w => w.stan === 'zablokowany').map(w => ({ id: w.id, blokada: w.blokada, pr: w.pr_url })),
  przerwane_do_wznowienia: wyniki.filter(w => w.stan === 'przerwany').map(w => w.id),
  wykryte_zaleznosci: wykryteZaleznosci,
  czekajace_na_zablokowane: czekajace.length,
}
