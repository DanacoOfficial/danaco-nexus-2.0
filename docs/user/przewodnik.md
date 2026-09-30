# Nexus One — przewodnik użytkownika

## Pierwsze uruchomienie

- Przy pierwszym uruchomieniu przeglądarka prosi o wybór wyszukiwarki. Żadna nie jest wybrana z góry.
  Wybór można zmienić w `nexus://settings/search`.
- Podpowiedzi wyszukiwarki podczas pisania w pasku adresu są domyślnie wyłączone: wpisywany tekst nie trafia
  do wyszukiwarki przed zatwierdzeniem. Można je włączyć w ustawieniach.
- Strony wewnętrzne mają adresy `nexus://`, np. `nexus://settings`, `nexus://history`,
  `nexus://workspaces`, `nexus://version`.

## Konto Nexus i synchronizacja

1. Załóż konto w portalu Konto Nexus (`account.<domena>`) i potwierdź adres e-mail.
2. W przeglądarce otwórz `nexus://nexus-signin` i zaloguj się. Jeżeli konto ma weryfikację dwuetapową,
   podaj kod z aplikacji uwierzytelniającej albo kod zapasowy.
3. Ustaw frazę synchronizacji (co najmniej 12 znaków). Zakładki, hasła, historia i otwarte karty są
   szyfrowane tą frazą na urządzeniu. Serwer Nexus nie zna ich treści. Na kolejnych urządzeniach podaj tę samą
   frazę. Fraza nie jest przechowywana na koncie, więc jej utrata oznacza utratę zsynchronizowanych danych.

## Asystent Nexus

- Przycisk asystenta na pasku narzędzi otwiera panel boczny: rozmowy, podsumowanie i tłumaczenie strony.
- Treść bieżącej karty trafia do asystenta wyłącznie po kliknięciu „Podsumuj stronę” albo „Przetłumacz
  stronę”.
- **Tryb lokalny** (przełącznik w panelu) rozmawia z modelem Ollama uruchomionym na tym komputerze
  (`ollama serve`, model pobrany poleceniem `ollama pull`). Rozmowa nie opuszcza urządzenia, nie wymaga konta
  i nie jest zapisywana po zamknięciu panelu.

## Workspaces

- `nexus://workspaces` pokazuje zapisane grupy kart. „Zapisz karty tego okna” tworzy workspace z kart okna,
  pomijając karty przypięte i już zgrupowane.
- Workspace można otworzyć jednym kliknięciem na każdym urządzeniu zalogowanym tym samym kontem.

## Profile: prywatny, firmowy, rodzinny

- **Firmowy**: konto należy do organizacji. Organizacja może ustawić zasady przeglądarki, np. blokowane
  adresy, tryb incognito czy menedżer haseł. Strona nowej karty pokazuje „Profil firmowy” i nazwę organizacji.
- **Rodzinny**: rodzic tworzy rodzinę w portalu (sekcja Rodzina) i zaprasza dziecko e-mailem. Dziecko przyjmuje
  zaproszenie na swoim koncie. Rodzic wybiera tryb „Tylko dozwolone strony” albo „Wszystkie strony poza
  zablokowanymi” i bezpieczne wyszukiwanie. W przeglądarce zalogowanej kontem dziecka zasady obowiązują od
  pierwszego okna, a tryb incognito jest wyłączony.
- **Prywatny**: pozostałe konta, bez zasad z konta.

## Nexus Cloud

- Pliki, wersje i kosz w chmurze konta. Link udostępniania może mieć hasło i datę wygaśnięcia. Po 5 błędnych
  hasłach link jest czasowo blokowany.

## Prywatność

- Portal Konto Nexus → Prywatność: eksport wszystkich danych konta i usunięcie konta (30 dni na anulowanie).
