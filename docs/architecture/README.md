---
title: 'Arquitectura de ContextForge — Índice'
module: architecture
library_id: default
tags: [architecture, diagrams, gof, adr]
description: 'Índice de diagramas UML (Dominio y GoF), diagramas Draw.io, patrones de diseño y ADRs de ContextForge.'
---

# Arquitectura de ContextForge

> **Repositorio oficial:** `https://github.com/Nayid4/ContextForge.git`

| Documento | Contenido |
| :--- | :--- |
| [`../02-arquitectura-y-diseno.md`](../02-arquitectura-y-diseno.md) | ISO/IEC 25010, C4 (Niveles 1–3), **Diagrama de Clases UML del Dominio**, **Diagrama de Clases UML General por Patrones GoF**, SOLID, GRASP y matriz de beneficios/costos. |
| [`design-patterns.md`](design-patterns.md) | Análisis detallado por categoría GoF (Creacionales, Estructurales y Comportamentales) con beneficios y costos de implementación. |
| [`architecture-overview.drawio`](architecture-overview.drawio) | Diagrama Draw.io de componentes, capas Clean Architecture y flujo de datos. |
| [`design-patterns.drawio`](design-patterns.drawio) | 5 páginas Draw.io: Adapter+Factory, Strategy, Facade+Builder+Observer, Mediator (secuencia), Options cloud-native. |
| [`../informe-ui-ux-flujos-y-negocio.md`](../informe-ui-ux-flujos-y-negocio.md) | Mapa completo AS-IS de pantallas, flujos de negocio, tema claro/oscuro, comboboxes y RBAC. |
| [`../propuesta-alineacion-ui-ux.md`](../propuesta-alineacion-ui-ux.md) | Diagnóstico auditado y cierre de Fases 0–3 de alineación UI/UX. |
| [`adrs/002_vercel_cloud_native.md`](adrs/002_vercel_cloud_native.md) | ADR: despliegue en Vercel (DB, Storage, IA, secretos). |
| [`adrs/003_bundles_gitignore.md`](adrs/003_bundles_gitignore.md) | ADR: paquetes `bundles` reconstruidos y `.gitignore` corregido. |

Abre los archivos `.drawio` en [diagrams.net](https://app.diagrams.net) o con la extensión *Draw.io Integration* de VS Code.
Los diagramas Draw.io se regeneran con `python scripts/generate_architecture_drawio.py` (los nombres de clases coinciden con `src/`).
