<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/one/0013-proprietary-media-widevine.md -->
<!-- Responsibility:   Documents 0013-proprietary-media-widevine.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# ADR-0013: Widevine i kodeki własnościowe domyślnie wyłączone

- Status: przyjęta
- Data: 2026-09-29

## Wynik decyzji

Domyślny build: `proprietary_codecs=false`, `ffmpeg_branding="Chromium"`, `enable_widevine=false`.
Obsługiwane są kodeki otwarte: VP8, VP9, AV1, Opus, Vorbis, FLAC, oraz H.264 dekodowany sprzętowo przez system,
gdy dostępny (VA-API na Linux, Media Foundation na Windows, VideoToolbox na macOS — nie wymaga licencji po stronie Nexus).

Procedura włączenia (po uzyskaniu licencji, `BLOCKERS.md`, blokada „Widevine, kodeki własnościowe”):

1. Licencja Widevine (umowa z Google, Widevine CDM Component) — dostęp do `third_party/widevine/cdm` z podpisem VMP.
2. `args.gn`: `enable_widevine=true`, `bundle_widevine_cdm=true` (Linux/Windows), `ignore_missing_widevine_signing_cert=false`.
3. Podpis VMP: `third_party/widevine/scripts/signature_generator.py` w pipeline wydań po podpisie Authenticode/codesign.
4. Kodeki własnościowe (H.264/AAC w oprogramowaniu): `proprietary_codecs=true`, `ffmpeg_branding="Chrome"` po licencji MPEG LA / Via LA.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
