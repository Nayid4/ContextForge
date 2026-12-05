---
title: 'Patrones de diseño GoF y análisis de beneficios y costos'
module: architecture
library_id: default
tags: [architecture, design-patterns, gof, solid, adr]
description: 'Catálogo completo de patrones GoF implementados en ContextForge con análisis de beneficios y costos.'
---

# Patrones de diseño GoF implementados — Beneficios y Costos

> **Diagramas UML completos (Mermaid seccionados por Dominio y por Patrones GoF):** [docs/02-arquitectura-y-diseno.md](../02-arquitectura-y-diseno.md#3-diagramas-de-clases-uml-seccionados)  
> **Diagramas Draw.io editables:** [`design-patterns.drawio`](design-patterns.drawio) · [`architecture-overview.drawio`](architecture-overview.drawio) · [`../diagramas/componente/05_uml_clases_gof.drawio`](../diagramas/componente/05_uml_clases_gof.drawio)

Principios base aplicados: **SOLID** (SRP, OCP, LSP, ISP, DIP), **GRASP** y **Clean Architecture** (`presentation → application → domain ← infrastructure`). Todos los módulos del componente distribuible `src/shared/contextforge/` se mantienen en `<= 300` líneas verificados por `scripts/audit_component_quality.py`.

---

## 1. Creacionales

### 1.1 Builder — Ensamblaje del componente `ContextForge`
- **Código:** `src/shared/contextforge/builder.py` (`ContextForgeBuilder`), `src/shared/contextforge/models.py` (`ContextForgeConfig`).
- **Por qué:** Configurar simultáneamente almacenes, LLM, reglas, estrategias, exportadores, reloj y observadores con un único constructor genera firmas largas y propensas a errores.
- **Beneficios:** Construcción fluida y autodocumentada; validación temprana de contratos en `with_*()`; facilita ensamblar dobles de prueba en tests unitarios sin acoplarse a `_internal/`.
- **Costos:** Una clase adicional que mantener sincronizada cuando se añaden opciones a `ContextForgeConfig`; añade código repetitivo en usos mínimos (mitigado manteniendo `ContextForge()` con valores por defecto sin argumentos).

### 1.2 Simple Factory y Registry — Motores IA, Storage, Configuración y Estrategias
- **Código:** `AIStrategyFactory`, `FileStorageFactory`, `SettingsFactory`, `UnitOfWorkFactory`, `StrategyFactory`, `RetrieverFactory`, `BundleExporterRegistry`.
- **Por qué:** Seleccionar dinámicamente entre 14 proveedores IA, adaptadores de almacenamiento (Local FS vs Vercel Blob), motores de BD (SQLite vs PostgreSQL) y estrategias/exportadores por nombre sin `if/elif` dispersos.
- **Beneficios:** Un único punto de creación (GRASP *Creator*); agregar un motor o exportador no modifica los casos de uso (OCP); permite configuración 12-factor en local, Docker y Vercel con el mismo artefacto.
- **Costos:** Gestión explícita de claves/alias de registro y errores tipados (`UnknownStrategyError`, `UnknownExportFormatError`); añade indirección para descubrir qué implementación concreta corre en cada entorno.

---

## 2. Estructurales

### 2.1 Facade — Frontera pública del componente reutilizable
- **Código:** `src/shared/contextforge/client.py` (`ContextForge`), `src/shared/contextforge/__init__.py` (`__all__`).
- **Por qué:** Quien integra `contextforge` solo necesita aprender 4 operaciones (`ingest`, `search`, `ask`, `compile_bundle`), no los 13 módulos privados de `_internal/`.
- **Beneficios:** API pública mínima y estable (`v1.x`); permite evolucionar el motor interno sin rupturas; 0 dependencias externas obligatorias.
- **Costos:** Riesgo de crecimiento excesivo («clase Dios») si no se delega la lógica a `_internal/pipelines.py` (mitigado por el límite automático `<= 300` líneas en CI).

### 2.2 Adapter — Desacoplamiento de LLMs, Embeddings, Índices y Storage
- **Código:** `HttpMultiLlmAdapter`, `CliLlmAdapter`, `ExtractiveFallbackAdapter` (`ILLMProviderPort`); `HttpDenseEmbeddingProvider` (`IEmbeddingProviderPort`); `LocalFileStorageService`, `VercelBlobStorageService` (`IFileStorageService`); `SqliteFts5LexicalIndex`, `SovereignVectorStoreAdapter`.
- **Por qué:** Cada proveedor externo tiene protocolos distintos (OpenAI `/v1/chat/completions`, Ollama `/api/embed`, CLIs por subproceso, Vercel Blob HTTP, SQLite FTS5) y el disco local falla en entornos serverless como Vercel.
- **Beneficios:** Portabilidad total Local ↔ Docker ↔ Vercel sin tocar `domain/` ni `application/`; sustitución limpia por fakes/stubs en pruebas deterministas; soporte multi-proveedor real (OpenAI, Gemini, Anthropic, OpenRouter, DeepSeek, LM Studio, Ollama, CLIs y fallback extractivo).
- **Costos:** Código de traducción por cada adaptador; el contrato común representa el mínimo común denominador y oculta características específicas de cada proveedor (ej. *tool calling* nativo o URLs firmadas); requiere tratar `storage_key` como identificador lógico y no como ruta de disco.

### 2.3 Decorator — Auditoría y medición temporal no invasiva
- **Código:** `src/shared/contextforge/_internal/decorators.py` (`AuditingOperationDecorator`), `src/shared/contextforge/_internal/clock.py` (`IClock`, `SystemClock`).
- **Por qué:** Registrar latencia, éxitos y errores de cada operación pública sin mezclar código de telemetría con los algoritmos de búsqueda y RAG.
- **Beneficios:** Separación limpia de responsabilidades (SRP); pruebas deterministas de latencia inyectando un `IClock` falso sin depender del reloj real del sistema.
- **Costos:** Un nivel adicional en la pila de llamadas al depurar y tipado genérico (`Generic[TResult]`) más exigente bajo `mypy --strict`.

---

## 3. Comportamentales

### 3.1 Strategy — Chunking, Ranking Híbrido, Exportación y DLP
- **Código:** `IChunkingStrategy` (`HeadingAwareChunkingStrategy`, `SlidingWindowChunkingStrategy`), `IHybridRankingStrategy` (`ReciprocalRankFusionStrategy`, `WeightedLinearRankingStrategy`), `IBundleExporter` (`MarkdownBundleExporter`, `JsonBundleExporter`, `XmlBundleExporter`), `ILLMProvider` (`ExtractiveFallbackLLMProvider`), `DlpRedactionStrategy`.
- **Por qué:** Distintos proyectos requieren distintas políticas de fragmentación, fusión de puntajes y formato de salida sin alterar el núcleo del componente.
- **Beneficios:** Extensibilidad OCP demostrada en `examples/agent_knowledge_cli.py`; cumplimiento de LSP verificado por contrato en CI; cambio de algoritmo en tiempo de ejecución sin condicionales rígidos.
- **Costos:** Mayor número de clases pequeñas incluso para algoritmos breves; obliga a documentar las estrategias disponibles y sus parámetros.

### 3.2 Chain of Responsibility — Reglas de ingesta y Pipeline CQRS
- **Código:** `DocumentRuleChain` + `IDocumentRule` (`TitleRequiredRule`, `NonEmptyContentRule`, `MaxDocumentSizeRule`) en `_internal/rules.py`; `IPipelineBehavior` (`ValidationPipelineBehavior`, `LoggingAndTimingBehavior`, `AuditEventStoreBehavior`) en `src/application/common/`.
- **Por qué:** Componer validaciones documentales extensibles (en modo *fail-fast* o *collect-all*) y políticas transversales (validación, medición y auditoría SHA-256) sin duplicar lógica en cada comando o consulta.
- **Beneficios:** Orden determinista FIFO; incorporación de nuevas reglas o middlewares sin editar casos de uso existentes (OCP); reporte consolidado de violaciones (`DocumentValidationError.violations`).
- **Costos:** El orden de registro es crítico y puede sorprender si no se documenta; depurar qué eslabón interrumpió el flujo requiere incluir identificadores explícitos (`rule_name`, `trace_id`).

### 3.3 Mediator — Orquestación CQRS multicanal
- **Código:** `src/application/common/mediator.py` (`Mediator`), `i_request_handler.py` (`IRequestHandler`), `src/infrastructure/di/register_handlers.py`.
- **Por qué:** Los routers REST `/api/v1`, el Gateway OpenAI `/v1/*`, el servidor MCP `/mcp` y la Web UI comparten los mismos casos de uso con validación y auditoría consistentes.
- **Beneficios:** Un handler cohesivo por caso de uso (SRP); aplicación uniforme de *cross-cutting concerns* en todos los canales; casos de uso testeables directamente sin levantar HTTP.
- **Costos:** Más ficheros por operación (`Command`/`Query`, `Validation`, `Handler`); mayor indirección al navegar desde un endpoint hasta su implementación; curva de aprendizaje para equipos no familiarizados con CQRS.

### 3.4 Observer — Bus de eventos del conocimiento y Webhooks HMAC
- **Código:** `KnowledgeEventBus` + `IKnowledgeObserver` (`src/shared/contextforge/_internal/events.py`); `WebhookDispatcher` (`src/infrastructure/integrations/webhooks/webhook_dispatcher.py`).
- **Por qué:** Emitir notificaciones del ciclo de vida (`knowledge.ingested`, `document.published`, `document.indexed`) hacia auditoría, métricas o sistemas externos sin acoplar el motor principal.
- **Beneficios:** Suscripción abierta sin modificar el emisor; aislamiento de fallos por observador (`observer_errors`); despacho asíncrono opcional (`async_event_dispatch=True`) y firmas HMAC-SHA256 con protección anti-SSRF (`BR-22`).
- **Costos:** Flujo implícito más difícil de rastrear en depuración; los observadores síncronos penalizan latencia si realizan E/S y los asíncronos requieren `flush_events()` / `close()` antes de finalizar procesos cortos.

### 3.5 State — Ciclo de vida editorial inmutable
- **Código:** `EditorialStateMachine` + `EditorialStatus` (`src/domain/documents/editorial_state_machine.py`).
- **Por qué:** Impedir transiciones inválidas y garantizar que los borradores nunca contaminen las respuestas de agentes públicos (`BR-04`, `BR-05`).
- **Beneficios:** Reglas de transición centralizadas en un único lugar del dominio puro; separación garantizada entre `published_version` y borrador en edición (`current_version`).
- **Costos:** Incorporar nuevos estados editoriales requiere coordinar la tabla de transiciones, la matriz RBAC y las insignias de UI.

---

## Resumen comparativo de Trade-offs

| Categoría | Patrón GoF | Beneficio principal | Costo principal |
| :--- | :--- | :--- | :--- |
| Creacional | **Builder** | Ensamblaje fluido y seguro | Clase adicional sincronizada con config |
| Creacional | **Simple Factory / Registry** | Desacople de 14 LLMs, storage y estrategias | Gestión de claves e indirección creacional |
| Estructural | **Facade** | API pública mínima (4 operaciones) y estable | Riesgo de crecer si no delega a `_internal/` |
| Estructural | **Adapter** | Portabilidad Local ↔ Docker ↔ Vercel y Multi-LLM | Código de traducción y contrato mínimo común |
| Estructural | **Decorator** | Latencia y auditoría sin ensuciar lógica | Capa extra en stack trace y tipado genérico |
| Comportamental | **Strategy** | Extensibilidad OCP en algoritmos y formatos | Más clases pequeñas para lógicas simples |
| Comportamental | **Chain of Responsibility** | Reglas FIFO y middlewares transversales sin duplicación | Sensibilidad al orden de registro |
| Comportamental | **Mediator** | Casos de uso compartidos por Web, REST, OpenAI y MCP | Más archivos por operación e indirección |
| Comportamental | **Observer** | Auditoría y webhooks desacoplados con aislamiento de fallos | Flujo implícito y gestión de `flush` asíncrono |
| Comportamental | **State** | Invariantes editoriales `BR-04`/`BR-05` blindadas | Coordinación en cambios de estados |
