# Danaco Nexus 2.0: Przegląd architektury

Schemat pokazuje główne części produktu i kierunek żądań. Pomija hosty, adresy i szczegóły realizacji. Opis części zawiera [wersja angielska](architecture.md).

```mermaid
flowchart LR
    U([Użytkownik])
    C0["Aplikacje webowe"]
    C1["Nexus One"]
    C2["Usługi platformy"]
    C3["Usługi AI"]
    U --> C0
    C0 --> C1
    C0 --> C2
    C0 --> C3
```

Części produktu:

- Aplikacje webowe
- Nexus One
- Usługi platformy
- Usługi AI
