# Documentación Técnica, Arquitectura y Diseño — ContextForge (`v1.0.0` / Plataforma `v2.0.0`)

> **Repositorio oficial:** `https://github.com/Nayid4/ContextForge.git`  
> **Alcance:** Arquitectura de referencia del componente reutilizable Python (`src/shared/contextforge/`, `v1.0.0`, 0 dependencias externas) y de la plataforma web self-hosted (`src/{domain,application,infrastructure,presentation}/`, `v2.0.0`).

---

## 1. Requerimientos No Funcionales (ISO/IEC 25010)

| Característica ISO/IEC 25010 | Subcaracterística | Requisito Concreto en ContextForge | Mecanismo de Verificación |
| :--- | :--- | :--- | :--- |
| **Mantenibilidad** | **Reusabilidad** | El componente `contextforge` no depende de frameworks web, bases de datos ni APIs externas (`dependencies = []`) y funciona en cualquier proyecto Python `>= 3.11`. | Instalación aislada vía `pyproject.toml` y ejecución de `examples/agent_knowledge_cli.py`. |
| **Mantenibilidad** | **Modularidad** | Separación estricta entre API pública (`src/shared/contextforge/{__init__,client,builder,contracts,models,exceptions}.py`) e implementación interna (`src/shared/contextforge/_internal/`). Todo archivo fuente del componente mantiene `<= 300` líneas. | Script verificable [scripts/audit_component_quality.py](../scripts/audit_component_quality.py) ejecutado en CI ([.github/workflows/ci.yml](../.github/workflows/ci.yml)) e inspección de `__all__` en `tests/unit/contextforge/test_boundary_and_builder.py`. |
| **Mantenibilidad** | **Capacidad de prueba** | Toda dependencia colaboradora (`ILexicalStore`, `IVectorStore`, `ILLMProvider`, `IDocumentLoader`, `IClock`, `IKnowledgeObserver`) es inyectable y reemplazable por dobles de prueba (fakes, stubs, spies). | Suite modular `pytest tests/unit/contextforge --cov=contextforge --cov-fail-under=70` (cobertura `>= 96%`) + suite integral `pytest -q`. |
| **Mantenibilidad** | **Facilidad de modificación** | Agregar nuevos chunkers, rankers, exportadores, reglas o proveedores de IA/storage no exige editar código existente del núcleo (OCP). | Pruebas de extensión externa y contrato LSP en `tests/unit/contextforge/test_contracts_lsp_and_dip.py`. |
| **Adecuación Funcional** | **Corrección funcional** | Las operaciones `ingest`, `search`, `ask` y `compile_bundle` validan entradas y lanzan excepciones tipadas derivadas de `ContextForgeError`; los endpoints HTTP devuelven Problem Details RFC 7807. | Tipado estricto `python -m mypy --strict src/shared/contextforge` (0 errores) y verificador anti-drift `scripts/verify_context_drift.py`. |
| **Eficiencia de Desempeño** | **Comportamiento temporal** | Las operaciones en memoria se ejecutan en milisegundos y registran `latency_ms` mediante `AuditingOperationDecorator` y `LoggingAndTimingBehavior`. | Inspección de `engine.audit_trail` y métricas Prometheus `/metrics`. |

---

## 2. Arquitectura del Componente — Modelo C4

### Nivel 1: Diagrama de Contexto del Sistema

![C4 Nivel 1 Contexto](diagramas/componente/02_c4_contexto_n1.png)

> Editable en Draw.io: [diagramas/componente/02_c4_contexto_n1.drawio](diagramas/componente/02_c4_contexto_n1.drawio)

**Justificación:** El sistema consumidor depende únicamente de la frontera pública de `ContextForge`, aislando su lógica de negocio de los detalles de indexación, fusión de puntajes y proveedores generativos.

### Nivel 2: Diagrama de Contenedores

![C4 Nivel 2 Contenedores](diagramas/componente/03_c4_contenedores_n2.png)

> Editable en Draw.io: [diagramas/componente/03_c4_contenedores_n2.drawio](diagramas/componente/03_c4_contenedores_n2.drawio)

**Justificación:** La separación física en `_internal/` impide acoplamientos accidentales a clases concretas y permite evolucionar estructuras internas preservando compatibilidad semántica (`v1.x`). En la plataforma, Clean Architecture separa estrictamente `presentation → application → domain ← infrastructure`.

### Nivel 3: Diagrama de Componentes Internos

![C4 Nivel 3 Componentes Internos](diagramas/componente/04_c4_componentes_n3.png)

> Editable en Draw.io: [diagramas/componente/04_c4_componentes_n3.drawio](diagramas/componente/04_c4_componentes_n3.drawio)

---

## 3. Diagramas de Clases UML (Seccionados)

Para facilitar tanto el análisis del **modelo de negocio** como la auditoría de **patrones de diseño GoF**, el diseño UML se divide en dos diagramas complementarios:

1. **Diagrama 3.1 (Solo Dominio):** agregados, entidades, value objects, máquinas de estado, políticas de dominio y modelos inmutables del componente — **sin infraestructura ni frameworks**.
2. **Diagrama 3.2 (General por Patrones GoF):** vista estructural completa organizada por categoría GoF (**Creacionales**, **Estructurales** y **Comportamentales**) mostrando interfaces, implementaciones y relaciones reales en `src/`.

### 3.1 Diagrama de Clases UML — Dominio Puro (`src/domain/` y Modelos de `contextforge`)

```mermaid
classDiagram
    direction TB

    namespace Nucleo_Comun {
        class AggregateRoot {
            <<abstract>>
            -_domain_events : list~DomainEvent~
            +record_event(event)
            +pull_events() list~DomainEvent~
        }
        class DomainEvent {
            <<dataclass>>
            +event_id : str
            +occurred_at : datetime
        }
        class ErrorOr~T~ {
            <<dataclass>>
            +value : T
            +errors : tuple~DomainError~
            +is_error() bool
        }
        class DomainError {
            <<dataclass>>
            +code : str
            +message : str
            +error_type : ErrorType
        }
    }

    namespace Proyectos_y_Gobierno {
        class ProjectEntity {
            +slug : str
            +name : str
            +docs_path : str
            +max_quota_mb : int
            +sovereign_only : bool
        }
        class ProjectSlugVO {
            <<value object>>
            +value : str
            +create(raw) ErrorOr~ProjectSlugVO~
        }
        class ProjectMemberEntity {
            +project_slug : str
            +user_id : str
            +role : UserRole
        }
        class TaxonomyItemEntity {
            +project_slug : str
            +kind : TaxonomyKind
            +slug : str
            +name : str
        }
        class WebhookEntity {
            +webhook_id : str
            +project_slug : str
            +url : str
            +events : tuple~str~
            +is_active : bool
        }
    }

    namespace Documentacion_y_Ciclo_Editorial {
        class DocumentAggregate {
            +id : str
            +project_slug : str
            +path : str
            +title : str
            +status : EditorialStatus
            +current_version : int
            +published_version : int
            +etag : str
            +content_markdown : str
            +transition_status(target)
        }
        class DocumentVersionEntity {
            +version_id : str
            +book_id : str
            +version_number : int
            +content_markdown : str
            +content_hash : str
        }
        class AttachmentEntity {
            +id : str
            +book_id : str
            +project_slug : str
            +file_name : str
            +storage_key : str
            +extracted_text : str
        }
        class EditorialStatus {
            <<enumeration>>
            DRAFT
            IN_REVIEW
            PUBLISHED
            DEPRECATED
        }
        class EditorialStateMachine {
            <<domain service>>
            +can_transition(current, target) bool
            +assert_transition(current, target)
        }
        class StandardGovernancePipeline {
            +validate(document) ErrorOr
        }
    }

    namespace RAG_Chat_y_Agentes {
        class AgentEntity {
            +agent_id : str
            +project_slug : str
            +slug : str
            +name : str
            +visibility : str
            +llm_provider : str
            +llm_model : str
            +current_version : int
            +min_grounding_score : float
        }
        class AgentVersionEntity {
            +version_id : str
            +agent_id : str
            +version_number : int
            +system_prompt : str
        }
        class AgentEvalCaseEntity {
            +eval_id : str
            +agent_id : str
            +question : str
            +expected_substrings : tuple~str~
        }
        class ChunkVO {
            <<value object>>
            +chunk_id : str
            +doc_id : str
            +project_slug : str
            +text : str
            +headers : tuple~str~
        }
        class SearchHitVO {
            <<value object>>
            +chunk : ChunkVO
            +score : float
            +source : str
        }
        class GroundingPolicy {
            <<domain policy>>
            +evaluate(hits, min_score) bool
            +validate_citations(text, hits)
        }
        class HybridFusionStrategy {
            <<domain policy>>
            +fuse(lexical, vector, policy) list~SearchHitVO~
        }
        class SovereignRoutingPolicy {
            <<domain policy>>
            +classify_egress(engine, url, provider) str
            +check_provider_allowed(sovereign_only, ...) ErrorOr
            +requires_dlp(dlp_enabled, ...) bool
        }
        class ChatSessionEntity {
            +session_id : str
            +project_slug : str
            +title : str
        }
        class ChatMessageEntity {
            +message_id : str
            +session_id : str
            +role : str
            +content : str
        }
        class KnowledgeGapEntity {
            +gap_id : str
            +project_slug : str
            +question : str
            +occurrences : int
            +status : str
        }
        class AnswerFeedbackEntity {
            +feedback_id : str
            +project_slug : str
            +is_useful : bool
        }
        class IndexingJobEntity {
            +job_id : str
            +project_slug : str
            +status : IndexingJobStatus
            +attempts : int
        }
    }

    namespace Bundles_Seguridad_y_Ajustes {
        class ContextBundleEntity {
            +bundle_id : str
            +project_slug : str
            +name : str
            +export_format : str
            +estimated_tokens : int
            +bundle_hash : str
        }
        class UserEntity {
            +user_id : str
            +email : str
            +role : UserRole
            +must_change_password : bool
        }
        class UserRole {
            <<enumeration>>
            ADMIN
            OWNER
            CURATOR
            CONSUMER
            AGENT_CLIENT
        }
        class ApiKeyEntity {
            +key_id : str
            +key_prefix : str
            +role_scope : UserRole
            +is_publishable : bool
            +allowed_origins : tuple~str~
            +allowed_agents : tuple~str~
        }
        class DlpRedactionStrategy {
            <<domain policy>>
            +redact(text, redact_emails) tuple
        }
        class CliSecurityPolicy {
            <<domain policy>>
            +validate(binary, args) ErrorOr
        }
        class LlmProviderConfigEntity {
            +provider : str
            +engine_type : str
            +egress_class : str
            +default_model : str
            +is_active : bool
        }
        class SystemSettingsEntity {
            +docs_path : str
            +ollama_url : str
            +embedding_model : str
            +min_grounding_score : float
            +enable_dlp_redaction : bool
        }
    }

    namespace Componente_ContextForge_Modelos {
        class KnowledgeDocument {
            <<frozen dataclass>>
            +doc_id : str
            +title : str
            +content : str
            +collection : str
            +tags : tuple~str~
            +word_count() int
        }
        class DocumentChunk {
            <<frozen dataclass>>
            +chunk_id : str
            +doc_id : str
            +text : str
        }
        class SearchHit {
            <<frozen dataclass>>
            +chunk_id : str
            +doc_id : str
            +score : float
        }
        class SourceCitation {
            <<frozen dataclass>>
            +doc_id : str
            +title : str
            +score : float
        }
        class RagResponse {
            <<frozen dataclass>>
            +question : str
            +answer : str
            +citations : tuple~SourceCitation~
            +grounded : bool
        }
        class ContextBundle {
            <<frozen dataclass>>
            +bundle_id : str
            +export_format : str
            +estimated_tokens : int
            +max_tokens : int
        }
        class KnowledgeEvent {
            <<frozen dataclass>>
            +event_type : str
            +payload : dict
        }
    }

    AggregateRoot <|-- ProjectEntity
    AggregateRoot <|-- DocumentAggregate
    AggregateRoot o-- DomainEvent
    ErrorOr o-- DomainError

    ProjectEntity *-- ProjectSlugVO
    ProjectEntity "1" *-- "0..*" ProjectMemberEntity
    ProjectEntity "1" *-- "0..*" TaxonomyItemEntity
    ProjectEntity "1" *-- "0..*" WebhookEntity
    ProjectEntity "1" *-- "0..*" DocumentAggregate
    ProjectEntity "1" *-- "0..*" AgentEntity
    ProjectEntity "1" *-- "0..*" ContextBundleEntity

    DocumentAggregate "1" *-- "1..*" DocumentVersionEntity
    DocumentAggregate "1" *-- "0..*" AttachmentEntity
    DocumentAggregate --> EditorialStatus
    DocumentAggregate ..> EditorialStateMachine : valida transiciones
    DocumentAggregate ..> StandardGovernancePipeline : valida reglas

    AgentEntity "1" *-- "1..*" AgentVersionEntity
    AgentEntity "1" *-- "0..*" AgentEvalCaseEntity
    AgentEntity ..> SovereignRoutingPolicy : verifica egreso
    SearchHitVO *-- ChunkVO
    ChatSessionEntity "1" *-- "0..*" ChatMessageEntity
    GroundingPolicy ..> SearchHitVO
    HybridFusionStrategy ..> SearchHitVO

    UserEntity --> UserRole
    ProjectMemberEntity --> UserRole
    ApiKeyEntity --> UserRole

    KnowledgeDocument "1" --> "1..*" DocumentChunk
    RagResponse "1" *-- "0..*" SourceCitation
```

---

### 3.2 Diagrama de Clases UML General — Seccionado por Patrones de Diseño GoF

Este diagrama agrupa las clases del **componente reutilizable (`src/shared/contextforge/`)** y de la **plataforma (`src/{domain,application,infrastructure}/`)** por categoría GoF para identificar de forma directa qué patrón implementa cada módulo y cómo se colaboran.

```mermaid
classDiagram
    direction TB

    namespace GoF_Creacional_Builder {
        class ContextForgeBuilder {
            <<Builder>>
            +with_config(cfg) ContextForgeBuilder
            +with_stores(lexical, vector) ContextForgeBuilder
            +with_llm_provider(llm) ContextForgeBuilder
            +with_exporter(exp) ContextForgeBuilder
            +with_rule(rule) ContextForgeBuilder
            +with_observer(obs) ContextForgeBuilder
            +build() ContextForge
        }
        class ContextForgeConfig {
            <<product config>>
            +default_chunking : str
            +default_ranking : str
            +collect_all_validation_errors : bool
            +async_event_dispatch : bool
        }
    }

    namespace GoF_Creacional_Factories_y_Registries {
        class AIStrategyFactory {
            <<Simple Factory>>
            +create(cfg, vault, timeout) ILLMProviderPort
        }
        class FileStorageFactory {
            <<Simple Factory>>
            +create(options) IFileStorageService
        }
        class SettingsFactory {
            <<Factory>>
            +load(force_reload) AppSettings
        }
        class UnitOfWorkFactory {
            <<Factory>>
            +create() IUnitOfWork
        }
        class StrategyFactory {
            <<Registry / Factory>>
            +register_chunker(strategy)
            +register_ranker(strategy)
            +get_chunker(name) IChunkingStrategy
            +get_ranker(name) IHybridRankingStrategy
        }
        class RetrieverFactory {
            <<Registry / Factory>>
            +search(mode, query, top_k, ranker) list~SearchHit~
        }
        class BundleExporterRegistry {
            <<Registry / Factory>>
            +register(exporter)
            +get(format_name) IBundleExporter
        }
    }

    namespace GoF_Estructural_Facade {
        class ContextForge {
            <<Facade>>
            +ingest(documents, chunking_strategy) IngestionReport
            +ingest_directory(path, pattern) IngestionReport
            +search(query, top_k, mode, ranking) list~SearchHit~
            +ask(question, top_k, mode, ranking) RagResponse
            +compile_bundle(name, query, max_tokens, format) ContextBundle
            +register_exporter(exporter)
            +register_rule(rule)
            +subscribe(observer)
        }
    }

    namespace GoF_Estructural_Adapter {
        class ILLMProviderPort {
            <<interface>>
            +generate_stream(prompt, system) AsyncIterator
            +check_health() tuple
        }
        class HttpMultiLlmAdapter {
            <<Adapter>>
            +generate_stream(prompt, system)
            +list_ollama_models()
        }
        class CliLlmAdapter {
            <<Adapter>>
            +generate_stream(prompt, system)
        }
        class ExtractiveFallbackAdapter {
            <<Adapter>>
            +generate_stream(prompt, system)
        }
        class IFileStorageService {
            <<interface>>
            +save_file(project, name, data) StoredFileDescriptor
            +read_file(key) bytes
            +delete_file(key)
        }
        class LocalFileStorageService {
            <<Adapter>>
        }
        class VercelBlobStorageService {
            <<Adapter>>
        }
        class IEmbeddingProviderPort {
            <<interface>>
            +embed_texts(texts) list~list~float~~
        }
        class HttpDenseEmbeddingProvider {
            <<Adapter>>
        }
        class ILexicalIndexPort {
            <<interface>>
        }
        class SqliteFts5LexicalIndex {
            <<Adapter>>
        }
        class IVectorStorePort {
            <<interface>>
        }
        class SovereignVectorStoreAdapter {
            <<Adapter>>
        }
    }

    namespace GoF_Estructural_Decorator {
        class OperationExecutor~T~ {
            <<interface>>
            +execute(name, fn) T
        }
        class AuditingOperationDecorator~T~ {
            <<Decorator>>
            -_clock : IClock
            +audit_trail : list~AuditRecord~
            +execute(name, fn) T
        }
        class IClock {
            <<interface>>
            +now_ms() float
        }
        class SystemClock
    }

    namespace GoF_Comportamental_Strategy {
        class IChunkingStrategy {
            <<Strategy interface>>
            +name : str
            +chunk(document) list~DocumentChunk~
        }
        class HeadingAwareChunkingStrategy {
            <<ConcreteStrategy>>
        }
        class SlidingWindowChunkingStrategy {
            <<ConcreteStrategy>>
        }
        class IHybridRankingStrategy {
            <<Strategy interface>>
            +name : str
            +fuse(lexical, vector, top_k) list~SearchHit~
        }
        class ReciprocalRankFusionStrategy {
            <<ConcreteStrategy>>
        }
        class WeightedLinearRankingStrategy {
            <<ConcreteStrategy>>
        }
        class IBundleExporter {
            <<Strategy interface>>
            +format_name : str
            +export(name, docs, tokens, max_tokens) str
        }
        class MarkdownBundleExporter {
            <<ConcreteStrategy>>
        }
        class JsonBundleExporter {
            <<ConcreteStrategy>>
        }
        class XmlBundleExporter {
            <<ConcreteStrategy>>
        }
        class ILLMProvider {
            <<Strategy interface>>
            +provider_name : str
            +generate(prompt, system_prompt) str
        }
        class ExtractiveFallbackLLMProvider {
            <<ConcreteStrategy>>
        }
    }

    namespace GoF_Comportamental_Chain_of_Responsibility {
        class DocumentRuleChain {
            <<Handler Chain>>
            -_rules : list~IDocumentRule~
            +validate_all(doc, collect_all)
        }
        class IDocumentRule {
            <<Handler interface>>
            +rule_name : str
            +validate(document)
        }
        class TitleRequiredRule
        class NonEmptyContentRule
        class MaxDocumentSizeRule
        class IPipelineBehavior {
            <<Middleware Handler>>
            +handle(request, next_fn, ctx)
        }
        class ValidationPipelineBehavior
        class LoggingAndTimingBehavior
        class AuditEventStoreBehavior
    }

    namespace GoF_Comportamental_Mediator_Observer_State {
        class Mediator {
            <<Mediator>>
            +register(req_type, handler_factory, validator)
            +send(request, context) ErrorOr
            +execute_or_raise(request, context)
        }
        class IRequestHandler {
            <<Colleague interface>>
            +handle(request) ErrorOr
        }
        class KnowledgeEventBus {
            <<Subject / Observer>>
            +subscribe(observer)
            +publish(event)
            +flush()
        }
        class IKnowledgeObserver {
            <<Observer interface>>
            +on_event(event)
        }
        class WebhookDispatcher {
            <<Event Dispatcher>>
            +dispatch_event(hooks, event, payload)
        }
        class EditorialStateMachine {
            <<State>>
            +can_transition(current, target) bool
            +assert_transition(current, target)
        }
    }

    ContextForgeBuilder ..> ContextForge : construye
    ContextForgeBuilder --> ContextForgeConfig

    ContextForge --> StrategyFactory : usa
    ContextForge --> RetrieverFactory : usa
    ContextForge --> BundleExporterRegistry : usa
    ContextForge --> DocumentRuleChain : valida ingesta
    ContextForge --> AuditingOperationDecorator : audita operaciones
    ContextForge --> KnowledgeEventBus : publica eventos
    ContextForge --> ILLMProvider : genera respuesta

    StrategyFactory o-- IChunkingStrategy
    StrategyFactory o-- IHybridRankingStrategy
    BundleExporterRegistry o-- IBundleExporter

    AIStrategyFactory ..> ILLMProviderPort : crea
    ILLMProviderPort <|.. HttpMultiLlmAdapter
    ILLMProviderPort <|.. CliLlmAdapter
    ILLMProviderPort <|.. ExtractiveFallbackAdapter

    FileStorageFactory ..> IFileStorageService : crea
    IFileStorageService <|.. LocalFileStorageService
    IFileStorageService <|.. VercelBlobStorageService

    IEmbeddingProviderPort <|.. HttpDenseEmbeddingProvider
    ILexicalIndexPort <|.. SqliteFts5LexicalIndex
    IVectorStorePort <|.. SovereignVectorStoreAdapter

    OperationExecutor <|.. AuditingOperationDecorator
    AuditingOperationDecorator --> IClock
    IClock <|.. SystemClock

    IChunkingStrategy <|.. HeadingAwareChunkingStrategy
    IChunkingStrategy <|.. SlidingWindowChunkingStrategy
    IHybridRankingStrategy <|.. ReciprocalRankFusionStrategy
    IHybridRankingStrategy <|.. WeightedLinearRankingStrategy
    IBundleExporter <|.. MarkdownBundleExporter
    IBundleExporter <|.. JsonBundleExporter
    IBundleExporter <|.. XmlBundleExporter
    ILLMProvider <|.. ExtractiveFallbackLLMProvider

    DocumentRuleChain o-- IDocumentRule
    IDocumentRule <|.. TitleRequiredRule
    IDocumentRule <|.. NonEmptyContentRule
    IDocumentRule <|.. MaxDocumentSizeRule

    Mediator o-- IPipelineBehavior
    Mediator o-- IRequestHandler
    IPipelineBehavior <|.. ValidationPipelineBehavior
    IPipelineBehavior <|.. LoggingAndTimingBehavior
    IPipelineBehavior <|.. AuditEventStoreBehavior

    KnowledgeEventBus o-- IKnowledgeObserver
```

> Diagrama editable Draw.io del componente: [diagramas/componente/05_uml_clases_gof.drawio](diagramas/componente/05_uml_clases_gof.drawio) ([PNG](diagramas/componente/05_uml_clases_gof.png)) · Diagrama de patrones de plataforma: [architecture/design-patterns.drawio](architecture/design-patterns.drawio).

### 3.3 Diagrama de Secuencia UML — Funcionalidad Principal `ask()` (RAG Híbrido con Citas)

![Diagrama de Secuencia UML ask()](diagramas/componente/06_uml_secuencia_ask.png)

> Editable en Draw.io: [diagramas/componente/06_uml_secuencia_ask.drawio](diagramas/componente/06_uml_secuencia_ask.drawio)

---

## 4. Matriz de Principios SOLID, Patrones GRASP y Análisis de Patrones GoF (Beneficios y Costos)

### 4.1 Principios SOLID

| Principio | Evidencia en Código (Clase / Módulo) | Justificación Técnica |
| :--- | :--- | :--- |
| **S — Single Responsibility** | `stores.py` (índices BM25/vector), `loaders.py` (lectura Markdown de disco), `llm.py` (fallback extractivo), `strategies.py` (chunking/ranking), `exporters.py` (serialización), `rules.py` (reglas), `events.py` (bus de eventos), `decorators.py` (auditoría), `clock.py` (reloj), `constants.py` (constantes). | Cada módulo tiene una única razón de cambio; E/S de disco, reloj, serialización y dominio están aislados. |
| **O — Open/Closed** | `contracts.py` + `register_chunking_strategy`, `register_ranking_strategy`, `register_exporter`, `register_rule`, `subscribe` en `client.py`, y despacho polimórfico por mapa en `RetrieverFactory`. | Un equipo tercero agrega un exportador YAML o una política de ranking sin editar el núcleo ni cadenas `if/elif`. |
| **L — Liskov Substitution** | `HeadingAwareChunkingStrategy` / `SlidingWindowChunkingStrategy` (`IChunkingStrategy`); `ReciprocalRankFusionStrategy` / `WeightedLinearRankingStrategy` (`IHybridRankingStrategy`); `Markdown/Json/XmlBundleExporter` (`IBundleExporter`). | Cualquier implementación (incorporada o externa) respeta pre/postcondiciones y es intercambiable en tiempo de ejecución (verificado en pruebas LSP). |
| **I — Interface Segregation** | 10 contratos enfocados en `src/shared/contextforge/contracts.py` (`IChunkingStrategy`, `IHybridRankingStrategy`, `IBundleExporter`, `ILLMProvider`, `IDocumentRule`, `ILexicalStore`, `IVectorStore`, `IKnowledgeObserver`, `IDocumentLoader`, `IClock` — 1 a 3 métodos) y puertos específicos por agregado en `src/domain/`. | Ningún implementador se ve forzado a implementar métodos que no necesita. |
| **D — Dependency Inversion** | `ContextForge`, `ContextForgeBuilder` y los handlers de `src/application/` dependen solo de abstracciones; la composición de defaults vive en `_internal/defaults.py` y `infrastructure/di/container.py`. | Permite inyectar fakes/stubs de stores, LLM, disco (`IDocumentLoader`), BD y reloj (`IClock`) en pruebas deterministas. |

### 4.2 Patrones GRASP

| Patrón GRASP | Evidencia en Código | Justificación |
| :--- | :--- | :--- |
| **Information Expert** | `KnowledgeDocument.word_count` (`models.py`), `InMemoryLexicalStore.search()` (`stores.py`), `DocumentRuleChain.validate_all()` (`rules.py`), `EditorialStateMachine`. | La responsabilidad vive en la clase que posee los datos necesarios para calcularla. |
| **Creator** | `StrategyFactory`, `BundleExporterRegistry`, `ContextForgeBuilder`, `AIStrategyFactory`, `FileStorageFactory`. | Centralizan la creación y ensamblaje de colaboradores con parámetros consistentes. |
| **Controller / Facade** | `ContextForge` (`client.py`) y `Mediator` (`application/common/mediator.py`). | Coordinan casos de uso ocultando la complejidad de pipelines y políticas transversales. |
| **Polymorphism** | `IChunkingStrategy.chunk()`, `IHybridRankingStrategy.fuse()`, `IBundleExporter.export()`, `IDocumentRule.validate()`, `ILLMProviderPort.generate_stream()`. | Elimina cascadas `if/elif` por tipo de formato, ranker, motor LLM o almacenamiento. |
| **Low Coupling & High Cohesion** | Paquete `src/shared/contextforge/_internal/` en módulos `<= 300` líneas conectados únicamente por DTOs e interfaces públicas; Screaming Web Architecture en `src/presentation/web/features/`. | Minimiza el radio de impacto ante cambios y facilita la auditoría y reutilización. |
| **Protected Variations** | Contratos en `src/shared/contextforge/contracts.py`, puertos en `src/domain/ports/` y excepciones tipadas en `exceptions.py`. | Protege a los consumidores frente a cambios de motor LLM, BD, almacenamiento o formato. |

---

### 4.3 Catálogo Completo de Patrones de Diseño GoF Implementados: Beneficios y Costos

#### Tabla comparativa ejecutiva (3 categorías GoF)

| Categoría GoF | Patrón | Ámbito | Evidencia en Código | Beneficio Principal | Costo de Implementación |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Creacional** | **Builder** | Componente | `ContextForgeBuilder` (`src/shared/contextforge/builder.py`) | Construcción fluida, legible y validada de instancias con múltiples colaboradores sin constructores telescópicos. | Clase adicional que debe mantenerse sincronizada con las opciones de `ContextForge.__init__`. |
| **Creacional** | **Simple Factory / Registry** *(soporte creacional)* | Componente y Plataforma | `StrategyFactory`, `RetrieverFactory`, `BundleExporterRegistry`, `AIStrategyFactory`, `FileStorageFactory`, `SettingsFactory`, `UnitOfWorkFactory` | Desacopla la instanciación de proveedores (14 LLMs, SQLite/Postgres, Local/Vercel Blob) y estrategias por nombre. | Requiere mantener claves de registro, validación de nombres (`UnknownStrategyError`) y mapeo de configuraciones. |
| **Estructural** | **Facade** | Componente | `ContextForge` (`src/shared/contextforge/client.py`) | Expone solo 4 operaciones públicas (`ingest`, `search`, `ask`, `compile_bundle`) sobre una tubería interna compleja. | Riesgo de convertirse en «clase Dios» si no se delega la orquestación a `_internal/pipelines.py` (controlado por regla `<= 300` líneas). |
| **Estructural** | **Adapter** | Plataforma y Componente | `HttpMultiLlmAdapter`, `CliLlmAdapter`, `ExtractiveFallbackAdapter`, `HttpDenseEmbeddingProvider`, `LocalFileStorageService`, `VercelBlobStorageService`, `SqliteFts5LexicalIndex`, `SovereignVectorStoreAdapter` | Unifica proveedores heterogéneos (OpenAI, Gemini, Anthropic, Ollama, CLIs, Vercel Blob, SQLite FTS5) bajo puertos uniformes del dominio (DIP). | Cada adaptador añade código de traducción/mapeo y el contrato común puede ocultar funciones exclusivas de un proveedor (ej. *tool calling* nativo o URLs prefirmadas). |
| **Estructural** | **Decorator** | Componente | `AuditingOperationDecorator` (`src/shared/contextforge/_internal/decorators.py`) | Agrega medición de latencia (`IClock` inyectable) y trazabilidad de éxitos/errores sin contaminar la lógica de negocio. | Añade una capa extra en la pila de llamadas durante la depuración y exige mantener firmas genéricas (`Generic[TResult]`). |
| **Comportamental** | **Strategy** | Componente y Plataforma | `IChunkingStrategy`, `IHybridRankingStrategy`, `IBundleExporter`, `ILLMProvider`, `DlpRedactionStrategy`, `HybridFusionStrategy` | Permite intercambiar o añadir algoritmos (RRF vs Weighted, Markdown/JSON/XML/YAML, 14 motores IA) en tiempo de ejecución cumpliendo OCP. | Incrementa el número de clases pequeñas para algoritmos simples y exige que el cliente conozca las claves/estrategias disponibles. |
| **Comportamental** | **Chain of Responsibility** | Componente y Plataforma | `DocumentRuleChain` + `IDocumentRule` (`_internal/rules.py`); `IPipelineBehavior` (`ValidationPipelineBehavior`, `LoggingAndTimingBehavior`, `AuditEventStoreBehavior`) | Compone validaciones ordenadas FIFO (*fail-fast* o *collect-all*) y middlewares transversales CQRS sin duplicar código en cada caso de uso. | El orden de registro altera el comportamiento (en *fail-fast* o middlewares); rastrear qué eslabón rechazó una operación requiere trazabilidad explícita (`rule_name` / `trace_id`). |
| **Comportamental** | **Mediator** | Plataforma (Application) | `Mediator` + `IRequestHandler` (`src/application/common/mediator.py`, `infrastructure/di/register_handlers.py`) | Desacopla routers HTTP, Gateway OpenAI, MCP y Web UI de los casos de uso; aplica validación, timing y auditoría SHA-256 de forma uniforme. | Aumenta el número de archivos por caso de uso (`Command`/`Query` + `Validation` + `Handler`), añade indirección al navegar el código y eleva la curva de aprendizaje para equipos nuevos en CQRS. |
| **Comportamental** | **Observer** | Componente y Plataforma | `KnowledgeEventBus` + `IKnowledgeObserver` (`_internal/events.py`); `WebhookDispatcher` (`infrastructure/integrations/webhooks/webhook_dispatcher.py`) | Permite suscribir auditoría, telemetría y webhooks HMAC-SHA256 sin modificar el núcleo; incluye aislamiento de fallos (`observer_errors`) y despacho asíncrono opcional. | Flujo de ejecución implícito más difícil de seguir; en modo síncrono un observador lento impacta latencia y en modo asíncrono exige `flush_events()` / `close()`. |
| **Comportamental** | **State** *(máquina de estados editorial)* | Plataforma (Domain) | `EditorialStateMachine` + `EditorialStatus` (`src/domain/documents/editorial_state_machine.py`) | Centraliza y blinda las transiciones válidas (`draft ↔ in_review → published → deprecated`, `BR-04`), impidiendo estados inconsistentes o publicación de borradores en agentes públicos (`BR-05`). | Agregar un nuevo estado editorial exige actualizar la tabla de transiciones, permisos RBAC y etiquetas de UI de forma coordinada. |

---

#### Análisis detallado de Beneficios y Costos por Categoría GoF

##### 1. Patrones Creacionales (`Builder` + `Simple Factory / Registry`)
- **Problema que resuelven:** Instanciar el motor `ContextForge` con stores, LLM, reglas, exportadores y observadores opcionales produce constructores telescópicos difíciles de leer; a su vez, elegir entre 14 proveedores de IA (HTTP local, Cloud API, CLI local, fallback) o entre SQLite/PostgreSQL y Local FS/Vercel Blob llenaría la lógica de negocio de condicionales acoplados.
- **Beneficios concretos:**
  - **Legibilidad y ergonomía:** `ContextForgeBuilder().with_exporter(...).with_rule(...).build()` documenta la intención de configuración y valida tipos al registrar.
  - **Portabilidad multi-entorno:** `SettingsFactory`, `AIStrategyFactory` y `FileStorageFactory` permiten que el mismo artefacto corra en local (`127.0.0.1`), Docker y Vercel serverless cambiando únicamente variables de entorno o ajustes en BD.
  - **Testabilidad:** En pruebas unitarias basta sustituir colaboradores vía Builder o inyectar adaptadores falsos sin tocar producción.
- **Costos de implementación:**
  - **Mantenimiento paralelo:** Añadir un parámetro a `ContextForgeConfig` implica exponerlo también en `ContextForgeBuilder`.
  - **Indirección creacional:** Un desarrollador nuevo debe revisar `register_handlers.py`, `defaults.py` o `AIStrategyFactory` para ver qué clase concreta se instancia finalmente.
  - **Límite pragmático:** Se eligió **Simple Factory / Registry** (y no Abstract Factory completa con jerarquías de fábricas) para evitar explosión de clases donde una tabla de registro o fábrica simple basta.

##### 2. Patrones Estructurales (`Facade` + `Adapter` + `Decorator`)
- **Problema que resuelven:** Un consumidor que solo quiere indexar documentos y preguntar con citas no debe conocer 13 módulos internos (`stores`, `strategies`, `rules`, `events`, `decorators`, `pipelines`). Además, cada proveedor externo (OpenAI, Gemini, Anthropic, Ollama, CLIs, Vercel Blob, SQLite FTS5) expone protocolos, cabeceras y esquemas incompatibles.
- **Beneficios concretos:**
  - **Curva de adopción mínima (`Facade`):** Toda la API pública cabe en 4 métodos (`ingest`, `search`, `ask`, `compile_bundle`), permitiendo refactorizar `_internal/` sin romper a ningún consumidor (`ADR-001`).
  - **Aislamiento de proveedores (`Adapter`):** Cambiar de Ollama a Google Gemini o OpenAI, o pasar de almacenamiento en disco local a Vercel Blob, no modifica una sola línea de `src/domain/` ni `src/application/`.
  - **Observabilidad ortogonal (`Decorator`):** `AuditingOperationDecorator` mide tiempos con `IClock` determinista (testeable sin `time.sleep`) y captura errores sin mezclar telemetría dentro de los pipelines RAG.
- **Costos de implementación:**
  - **Riesgo de Fachada pesada:** Si no se impone disciplina modular (`audit_component_quality.py` con límite `<= 300` líneas), la fachada tiende a acumular lógica de negocio.
  - **Mínimo común denominador en Adaptadores:** Unificar 14 motores bajo `ILLMProviderPort` y varios storages bajo `IFileStorageService` dificulta exponer características propietarias de un solo proveedor sin extender el puerto.
  - **Depuración con Decoradores:** Los *stack traces* incluyen un nivel adicional (`OperationExecutor.execute`), requiriendo nombres de operación claros en los registros de auditoría.

##### 3. Patrones Comportamentales (`Strategy` + `Chain of Responsibility` + `Mediator` + `Observer` + `State`)
- **Problema que resuelven:** Los algoritmos de recuperación (BM25, vectorial, RRF, ponderado), segmentación, exportación (`markdown`, `json`, `xml`, `yaml`), redacción DLP y validación documental varían por proyecto y deben ser extensibles sin editar el núcleo. En la plataforma, múltiples canales (Web UI, REST, Gateway OpenAI, MCP) invocan los mismos casos de uso y requieren auditoría SHA-256, validación uniforme y reglas estrictas de transición editorial.
- **Beneficios concretos:**
  - **Extensibilidad real sin fork (`Strategy`):** Un equipo externo añade `YamlBundleExporter` o `CollectionBoostRanker` en su propio repositorio y los registra en tiempo de ejecución (verificado en `examples/agent_knowledge_cli.py` y pruebas LSP).
  - **Gobernanza componible (`Chain of Responsibility`):** `DocumentRuleChain` soporta tanto *fail-fast* como *collect-all* (`DocumentValidationError.violations`), y los `IPipelineBehavior` de CQRS garantizan que ninguna mutación escape a la validación ni a la bitácora SHA-256 (`BR-14`).
  - **Desacoplamiento multicanal (`Mediator` + `Observer`):** Los routers FastAPI, el Gateway OpenAI y el servidor MCP delegan en `Mediator.execute_or_raise(...)` sin conocer los detalles del handler; `KnowledgeEventBus` y `WebhookDispatcher` notifican eventos sin bloquear ni romper la operación principal ante fallos de suscriptores.
  - **Integridad editorial (`State`):** `EditorialStateMachine` hace imposible saltar estados ilegales o filtrar borradores en agentes públicos (`BR-04`, `BR-05`).
- **Costos de implementación:**
  - **Proliferación de archivos y clases pequeñas:** Especialmente en CQRS (`Mediator`), cada caso de uso se divide en 3 archivos (`Command/Query`, `Validation`, `Handler`), lo que exige convenciones claras de carpetas.
  - **Flujo menos lineal para depurar:** En `Observer` y `Chain of Responsibility`, el comportamiento final depende de qué observadores, reglas o middlewares se registraron y en qué orden; por eso se documenta explícitamente el orden FIFO y se expone `observer_errors` / `trace_id`.
  - **Overhead en escenarios triviales:** Para aplicaciones CRUD desechables sin requisitos de auditoría, multicanal ni extensibilidad por terceros, `Mediator` + `Chain of Responsibility` sería sobreingeniería; en ContextForge el costo se amortiza al compartir validación, RBAC y auditoría entre 4 interfaces distintas (Web, REST, OpenAI `/v1` y MCP).
