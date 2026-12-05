<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/runbooks/ai/audio.md -->
<!-- Responsibility:   Documents audio.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Moduł audio: runbook silników mowy

## Cel
Opis uruchamiania, kontroli i zużycia pamięci procesu `audio-api`, który trzyma modele mowy w pamięci.

## Silniki w procesie
| Silnik | Model | Zmienna katalogu |
|---|---|---|
| `piper_engine` | głosy Piper `pl_PL-gosia-medium`, `pl_PL-darkman-medium`, `pl_PL-mc_speech-medium` | `DANACO_NEXUS_2_AUDIO_TTS_DIR` |
| `whisper_engine` | `whisper-large-v3-turbo` (faster-whisper) | `DANACO_NEXUS_2_AUDIO_STT_MODEL_DIR` |
| `google_provider` | usługa zewnętrzna, wyłączona domyślnie | `DANACO_NEXUS_2_AUDIO_GOOGLE_ENABLED`, `DANACO_NEXUS_2_AUDIO_GOOGLE_KEY_FILE` |

Dostawca Google przekazuje głos poza serwer, dlatego włącza go wyłącznie właściciel.

## Kontrola
Polecenie `audio-doctor` wczytuje modele i wypisuje raport JSON: `status`, `models` (wczytane modele), `failures` i `resident_memory_bytes`. Kod wyjścia 0 oznacza, że wszystkie modele są wczytane. Opcja `--no-warm-up` raportuje stan bez wczytywania.

## Pomiar pamięci (2026-10-06, serwer Nexus 1.0)
| Chwila | `process_resident_memory_bytes` |
|---|---|
| po rozgrzaniu (trzy głosy Piper i Whisper), dwa pomiary | 1 296 244 736 i 1 304 334 336 B (około 1,3 GB) |
| po syntezie ok. 40 s mowy i transkrypcji tego nagrania | 1 522 589 696 B (około 1,5 GB) |
| szczyt procesu od startu (`ru_maxrss`), wczytywanie modeli i synteza | 2 020 147 200 B (około 2,0 GB) |

Jednostka `danaco-nexus-2-audio.service` ma `MemoryHigh=2560M` i `MemoryMax=3G`: szczyt 2,0 GB plus zapas na dłuższe nagrania i równoległe żądania. Po zmianie zestawu modeli pomiar trzeba powtórzyć poleceniem `audio-doctor` i zaktualizować tę tabelę oraz limity jednostki.

## Sprzątanie
Dokument zarządzany przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
