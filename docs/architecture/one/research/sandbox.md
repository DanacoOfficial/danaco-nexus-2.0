<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/one/research/sandbox.md -->
<!-- Responsibility:   Documents sandbox.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Sandbox

| Platforma | Mechanizm | Ścieżki |
|---|---|---|
| Linux | przestrzenie nazw (user/pid/net) + seccomp-BPF per typ procesu, broker plików | `sandbox/linux/services/namespace_sandbox.cc`, `sandbox/linux/seccomp-bpf/sandbox_bpf.cc`, `sandbox/policy/linux/bpf_renderer_policy_linux.cc`, `sandbox/policy/linux/bpf_gpu_policy_linux.cc`, `sandbox/policy/linux/bpf_network_policy_linux.cc` |
| Windows | token ograniczony, job object, integrity level „untrusted”, AppContainer/LPAC dla wybranych usług, broker | `sandbox/win/src/broker_services.cc`, `sandbox/win/src/restricted_token.cc`, `sandbox/win/src/job.cc`, `sandbox/win/src/target_process.cc` |
| macOS | Seatbelt z profilami `.sb` per typ procesu | `sandbox/policy/mac/renderer.sb`, `sandbox/policy/mac/gpu.sb`, `sandbox/policy/mac/network.sb`, `sandbox/mac/seatbelt.cc` |

## Reguła Nexus

Nakładka nie zmienia żadnego pliku w `sandbox/`. Kod Nexus działa w procesie przeglądarki albo w rendererze WebUI
(standardowy sandbox renderera). Test przeglądu bezpieczeństwa uruchamia `chrome://sandbox` (Linux) i porównuje z buildem Chromium bez nakładki.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
