---
title: 'Arquitectura de ContextForge — Índice'
module: architecture
library_id: default
tags: [architecture, diagrams, adr]
description: 'Índice de diagramas Draw.io, patrones de diseño y ADRs de ContextForge.'
---

# Arquitectura de ContextForge

| Documento | Contenido |
| :--- | :--- |
| [`architecture-overview.drawio`](architecture-overview.drawio) | Diagrama UML de componentes, capas y flujo de datos. |
| [`design-patterns.drawio`](design-patterns.drawio) | 5 páginas: Adapter+Factory, Strategy, Facade+Builder+Observer, Mediator (secuencia), Options cloud-native. |
| [`design-patterns.md`](design-patterns.md) | Por qué se eligió cada patrón, beneficios y costos (trade-offs). |
| [`adrs/002_vercel_cloud_native.md`](adrs/002_vercel_cloud_native.md) | ADR: despliegue en Vercel (DB, Storage, IA, secretos). |
| [`adrs/003_bundles_gitignore.md`](adrs/003_bundles_gitignore.md) | ADR: paquetes `bundles` reconstruidos y `.gitignore` corregido. |

Abre los `.drawio` en [diagrams.net](https://app.diagrams.net) o con la extensión *Draw.io Integration* de VS Code.
Se regeneran con `python scripts/generate_architecture_drawio.py` (los nombres de clases coinciden con `src/`).
