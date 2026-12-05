<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/user-guide.md -->
<!-- Responsibility:   Documents user-guide.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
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

## Panel boczny

- Na pasku narzędzi są przyciski paneli: zakładki, lista czytelnicza, asystent i panel Nexus. Każdy przycisk można
  przypiąć albo odpiąć, a szerokość panelu zmienia się przez przeciągnięcie jego krawędzi.
- Skróty: `Alt+Shift+K` otwiera i zamyka panel asystenta, `Alt+Shift+S` panel Nexus.
- Panel Nexus ma cztery sekcje:
  - **Historia** — ostatnio odwiedzone strony i wyszukiwanie w historii tego urządzenia;
  - **Chmura** — foldery i pliki Nexus Cloud; kliknięcie pliku pobiera go do folderu pobranych;
  - **Notatki** — notatki w formacie Markdown zapisywane w chmurze w folderze `Nexus/Notatki`; każdy zapis
    tworzy nową wersję pliku, więc poprzednią treść można przywrócić w portalu;
  - **Kolekcje** — listy stron zapisywane w folderze `Nexus/Kolekcje`; „Dodaj bieżącą kartę” dopisuje otwartą
    stronę do wybranej kolekcji.
- Chmura, notatki i kolekcje wymagają zalogowania do konta Nexus. Historia działa bez konta.
- Chmurę i kolekcje można też otworzyć na całej karcie pod adresami `nexus://cloud` i `nexus://collections`.
- Każdy zapis w chmurze przechodzi skan antywirusowy. Plik z wykrytym zagrożeniem nie zostaje zapisany. Gdy skaner
  jest chwilowo niedostępny, zapis się nie udaje, a treść notatki zostaje w formularzu do ponownej próby.
- W sekcji **Chmura** lista „Pobrane” pokazuje ostatnio pobrane pliki. „Zapisz w chmurze” wysyła plik do folderu
  `Nexus/Pobrane`.
- **Kopia zapasowa profilu** (sekcja Chmura) zawiera zakładki, wybrane ustawienia (strona startowa, wygląd, język,
  prywatność) i listę rozszerzeń. Nie zawiera haseł, ciasteczek ani historii — te dane przenosi synchronizacja.
  - Kopia jest szyfrowana frazą synchronizacji. Frazę trzeba wpisać przy tworzeniu i przywracaniu kopii.
    Bez frazy kopii nie da się odczytać, także obsłudze Nexus.
  - „Przywróć” dodaje zakładki z kopii do osobnego folderu i ustawia zapisane ustawienia. Rozszerzenia z kopii
    są wymienione z przyciskiem „Zainstaluj” (Chrome Web Store).
  - Nexus Cloud przechowuje 5 ostatnich kopii dla każdej pary urządzenie — profil.

## Workspaces

- `nexus://workspaces` pokazuje zapisane grupy kart. „Zapisz karty tego okna” tworzy workspace z kart okna,
  pomijając karty przypięte i już zgrupowane.
- Workspace można otworzyć jednym kliknięciem na każdym urządzeniu zalogowanym tym samym kontem.

## Profile: prywatny, firmowy, rodzinny

- **Firmowy**: konto należy do organizacji. Organizacja może ustawić zasady przeglądarki, na przykład blokowane
  adresy, tryb incognito, menedżer haseł albo rozszerzenia instalowane obowiązkowo z Chrome Web Store
  (portal: Organizacje — Zasady przeglądarki). Strona nowej karty pokazuje „Profil firmowy” i nazwę organizacji.
- **Rodzinny**: rodzic tworzy rodzinę w portalu (sekcja Rodzina) i zaprasza dziecko e-mailem. Dziecko przyjmuje
  zaproszenie na swoim koncie. Rodzic wybiera tryb „Tylko dozwolone strony” albo „Wszystkie strony poza
  zablokowanymi” i bezpieczne wyszukiwanie. W przeglądarce zalogowanej kontem dziecka zasady obowiązują od
  pierwszego okna, a tryb incognito jest wyłączony.
- **Prywatny**: pozostałe konta, bez zasad z konta.

## Nexus Cloud

- Pliki, wersje i kosz w chmurze konta. Link udostępniania może mieć hasło i datę wygaśnięcia. Po 5 błędnych
  hasłach link jest czasowo blokowany.

## Prywatność

- Portal Konto Nexus — Prywatność: eksport wszystkich danych konta i usunięcie konta (30 dni na anulowanie).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
