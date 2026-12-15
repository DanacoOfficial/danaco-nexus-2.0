# Danaco Nexus 2.0: Architecture overview

The diagram shows the main parts of the product and the direction of requests. It omits hosts, addresses and implementation details.

```mermaid
flowchart LR
    U([User])
    C0["Web applications<br/><small>account panel, chat, cloud, home site</small>"]
    C1["Nexus One<br/><small>browser, sync and update services</small>"]
    C2["Platform services<br/><small>accounts, billing, chat, cloud</small>"]
    C3["AI services<br/><small>audio, video, studio, workspace, builder</small>"]
    U --> C0
    C0 --> C1
    C0 --> C2
    C0 --> C3
```

| Part | Role |
|---|---|
| Web applications | account panel, chat, cloud, home site |
| Nexus One | browser, sync and update services |
| Platform services | accounts, billing, chat, cloud |
| AI services | audio, video, studio, workspace, builder |
