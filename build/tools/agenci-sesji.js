export const meta = {
  name: 'nexus-2-agenci-sesji',
  description: 'Pula agentów budowy Nexus 2.0 na koncie sesji aplikacji: każdy agent pobiera jedno zadanie etapu z kolejki orkiestratora (build/queue), wykonuje je i oddaje wynik',
  whenToUse: 'Razem z orkiestratorem build/tools/orkiestrator.py uruchomionym z powłoki tej samej sesji',
  phases: [
    { title: 'Wykonawcy', detail: 'etapy kroków (sonnet)' },
    { title: 'Weryfikatorzy', detail: 'weryfikacja kroków interfejsu (opus)', model: 'opus' },
  ],
}

const KOLEJKA = '/danaco-projects/nexus-home/build/tools/kolejka.py'
const PULA = { wykonawca: args?.wykonawcy ?? 64, weryfikator: args?.weryfikatorzy ?? 8 }
const MODEL = { wykonawca: 'sonnet', weryfikator: 'opus' }
const FAZA = { wykonawca: 'Wykonawcy', weryfikator: 'Weryfikatorzy' }

const polecenie = rola => `Pracujesz i raportujesz wyłącznie po polsku. Jesteś agentem z puli budowy Nexus 2.0 (rola: ${rola}).
1. Uruchom: python3 ${KOLEJKA} pobierz --rola ${rola} --czekaj 540
   Jeśli wynik to PUSTO, powtórz to polecenie (najwyżej 6 razy łącznie). Jeśli KONIEC albo nadal PUSTO, zakończ odpowiedzią tym jednym słowem.
2. Wynik zawiera identyfikator zadania, katalog roboczy i treść po linii „---”. Wykonaj treść dokładnie, pracując w podanym katalogu (cd do niego przed każdym poleceniem). Treść zadania jest wiążąca; nie robisz nic poza nią.
3. Oddaj całą swoją końcową odpowiedź (z ostatnim wierszem JSON wymaganym przez zadanie) poleceniem:
   python3 ${KOLEJKA} oddaj <identyfikator> <<'KONIEC_WYNIKU'
   <odpowiedź>
   KONIEC_WYNIKU
4. Zakończ odpowiedzią: oddane.`

let koniec = false
let nr = 0
const biegnace = new Map()
function start(rola) {
  const id = `${rola}-${nr++}`
  biegnace.set(id, agent(polecenie(rola), { label: id, phase: FAZA[rola], model: MODEL[rola] })
    .then(r => ({ id, rola, r }), () => ({ id, rola, r: null })))
}
for (const rola of Object.keys(PULA)) for (let i = 0; i < PULA[rola]; i++) start(rola)
while (biegnace.size) {
  const { id, rola, r } = await Promise.race(biegnace.values())
  biegnace.delete(id)
  if (typeof r === 'string' && r.includes('KONIEC')) koniec = true
  if (!koniec) start(rola)
}
log(`pula zakończona po ${nr} agentach`)
return { agentow: nr }
