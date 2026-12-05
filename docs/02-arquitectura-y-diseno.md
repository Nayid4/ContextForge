# Documentación Técnica, Arquitectura y Diseño — ContextForge (`v1.0.0`)

## 1. Requerimientos No Funcionales (ISO/IEC 25010)

| Característica ISO/IEC 25010 | Subcaracterística | Requisito Concreto en ContextForge | Mecanismo de Verificación |
| :--- | :--- | :--- | :--- |
| **Mantenibilidad** | **Reusabilidad** | El componente `contextforge` no depende de frameworks web, bases de datos ni APIs externas (`dependencies = []`) y funciona en cualquier proyecto Python `>= 3.11`. | Instalación aislada vía `pyproject.toml` y ejecución de `examples/agent_knowledge_cli.py`. |
| **Mantenibilidad** | **Modularidad** | Separación estricta entre API pública (`src/shared/contextforge/{__init__,client,builder,contracts,models,exceptions}.py`) e implementación interna (`src/shared/contextforge/_internal/`). Todo archivo fuente mantiene `<= 300` líneas. | Script verificable [scripts/audit_component_quality.py](../scripts/audit_component_quality.py) ejecutado en CI ([.github/workflows/ci.yml](../.github/workflows/ci.yml)) e inspección de `__all__` en `tests/unit/contextforge/test_boundary_and_builder.py`. |
| **Mantenibilidad** | **Capacidad de prueba** | Toda dependencia colaboradora (`ILexicalStore`, `IVectorStore`, `ILLMProvider`, `IDocumentLoader`, `IClock`, `IKnowledgeObserver`) es inyectable y reemplazable por dobles de prueba (fakes, stubs, spies). | Suite modular `pytest tests/unit/contextforge --cov=contextforge --cov-fail-under=70` ejecutada en CI (cobertura real `>= 96%`). |
| **Mantenibilidad** | **Facilidad de modificación** | Agregar nuevos chunkers, rankers, exportadores o reglas de validación no exige editar código existente del núcleo (OCP). | Pruebas de extensión externa y contrato LSP en `tests/unit/contextforge/test_contracts_lsp_and_dip.py::test_liskov_substitution_across_builtin_and_custom_strategies`. |
| **Adecuación Funcional** | **Corrección funcional** | Las operaciones `ingest`, `search`, `ask` y `compile_bundle` validan entradas y lanzan excepciones tipadas derivadas de `ContextForgeError`. | Tipado estricto `python -m mypy --strict src/shared/contextforge` sin errores (ejecutado en CI) y pruebas de caminos de error. |
| **Eficiencia de Desempeño** | **Comportamiento temporal** | Las operaciones en memoria se ejecutan en milisegundos y registran `latency_ms` mediante `AuditingOperationDecorator`. | Inspección de `engine.audit_trail`. |

---

## 2. Arquitectura del Componente — Modelo C4

### Nivel 1: Diagrama de Contexto del Sistema

![C4 Nivel 1 Contexto](diagramas/componente/02_c4_contexto_n1.png)

> Editable en Draw.io: [diagramas/componente/02_c4_contexto_n1.drawio](diagramas/componente/02_c4_contexto_n1.drawio)

**Justificación**: El sistema consumidor depende únicamente de la frontera pública de `ContextForge`, aislando su lógica de negocio de los detalles de indexación, fusión de puntajes y proveedores generativos.

### Nivel 2: Diagrama de Contenedores

![C4 Nivel 2 Contenedores](diagramas/componente/03_c4_contenedores_n2.png)

> Editable en Draw.io: [diagramas/componente/03_c4_contenedores_n2.drawio](diagramas/componente/03_c4_contenedores_n2.drawio)

**Justificación**: La separación física en subpaquete `_internal/` impide acoplamientos accidentales a clases concretas y permite evolucionar estructuras internas (p. ej. cambiar el índice BM25 o el vectorizador) preservando compatibilidad semántica (`v1.x`).

### Nivel 3: Diagrama de Componentes Internos

![C4 Nivel 3 Componentes Internos](diagramas/componente/04_c4_componentes_n3.png)

> Editable en Draw.io: [diagramas/componente/04_c4_componentes_n3.drawio](diagramas/componente/04_c4_componentes_n3.drawio)

---

## 3. Diagramas UML

### 3.1 Diagrama de Clases UML (API Pública, Colaboradores y Patrones GoF)

![Diagrama de Clases UML con Patrones GoF](diagramas/componente/05_uml_clases_gof.png)

> Editable en Draw.io: [diagramas/componente/05_uml_clases_gof.drawio](diagramas/componente/05_uml_clases_gof.drawio)

### 3.2 Diagrama de Secuencia UML — Funcionalidad Principal `ask()` (RAG Híbrido con Citas)

![Diagrama de Secuencia UML ask()](diagramas/componente/06_uml_secuencia_ask.png)

> Editable en Draw.io: [diagramas/componente/06_uml_secuencia_ask.drawio](diagramas/componente/06_uml_secuencia_ask.drawio)

---

## 4. Matriz de Principios SOLID, Patrones GRASP y Patrones GoF

### 4.1 Principios SOLID

| Principio | Evidencia en Código (Clase / Módulo) | Justificación Técnica |
| :--- | :--- | :--- |
| **S — Single Responsibility** | `stores.py` (índices BM25/vector), `loaders.py` (lectura Markdown de disco), `llm.py` (fallback extractivo), `strategies.py` (chunking/ranking), `exporters.py` (serialización), `rules.py` (reglas), `events.py` (bus de eventos), `decorators.py` (auditoría), `clock.py` (reloj), `constants.py` (constantes). | Cada módulo tiene una única razón de cambio; la E/S de disco, el reloj y el formato están desacoplados del dominio. |
| **O — Open/Closed** | `contracts.py` + `register_chunking_strategy`, `register_ranking_strategy`, `register_exporter`, `register_rule`, `subscribe` en `client.py`, y despacho polimórfico por mapa en `RetrieverFactory`. | Un tercero agrega un exportador YAML o una política de ranking sin editar el núcleo ni cadenas `if/elif` por tipo. |
| **L — Liskov Substitution** | `HeadingAwareChunkingStrategy` / `SlidingWindowChunkingStrategy` (`IChunkingStrategy`); `ReciprocalRankFusionStrategy` / `WeightedLinearRankingStrategy` (`IHybridRankingStrategy`); `Markdown/Json/XmlBundleExporter` (`IBundleExporter`). | Cualquier implementación (incorporada o externa) respeta pre/postcondiciones y es intercambiable transparentemente en tiempo de ejecución (verificado en prueba de contrato LSP). |
| **I — Interface Segregation** | Contratos pequeños y focalizados en `src/shared/contextforge/contracts.py` (`IChunkingStrategy`, `IHybridRankingStrategy`, `IBundleExporter`, `ILLMProvider`, `IDocumentRule`, `ILexicalStore`, `IVectorStore`, `IKnowledgeObserver`, `IDocumentLoader`, `IClock` — 1 a 3 métodos cada uno). | Ningún implementador se ve obligado a implementar métodos que no usa (por ejemplo, un exportador solo implementa `format_name` y `export`). |
| **D — Dependency Inversion** | `ContextForge` y `ContextForgeBuilder` dependen de abstracciones (`ILexicalStore`, `IVectorStore`, `ILLMProvider`, `IDocumentLoader`, `IClock`, `IDocumentRule`); la composición de defaults vive aislada en `_internal/defaults.py`. | Permite inyectar fakes/stubs de stores, LLM, disco (`IDocumentLoader`) y reloj (`IClock`) en pruebas unitarias sin dependencias ocultas. |

### 4.2 Patrones GRASP

| Patrón GRASP | Evidencia en Código | Justificación |
| :--- | :--- | :--- |
| **Information Expert** | `KnowledgeDocument.word_count` (`models.py`), `InMemoryLexicalStore.search()` (`stores.py`), `DocumentRuleChain.validate_all()` (`rules.py`). | La responsabilidad vive en la clase que posee los datos necesarios para calcularla. |
| **Creator** | `StrategyFactory` y `BundleExporterRegistry` (`factories.py`, `exporters.py`), `ContextForgeBuilder` (`builder.py`). | Centralizan la creación y ensamblaje de colaboradores con sus parámetros consistentes. |
| **Controller / Facade** | `ContextForge` (`client.py`). | Coordina los casos de uso públicos (`ingest`, `search`, `ask`, `compile_bundle`) ocultando la complejidad interna. |
| **Polymorphism** | `IChunkingStrategy.chunk()`, `IHybridRankingStrategy.fuse()`, `IBundleExporter.export()`, `IDocumentRule.validate()`. | Elimina cadenas `if/elif` por tipo de formato, ranker o regla. |
| **Low Coupling & High Cohesion** | Paquete `src/shared/contextforge/_internal/` dividido en módulos enfocados (`stores`, `loaders`, `llm`, `strategies`, `exporters`, `factories`, `rules`, `events`, `decorators`, `pipelines`, `clock`, `defaults`, `constants`) conectados solo por DTOs e interfaces públicas. | Minimiza impacto de cambios y facilita la auditoría y reutilización. |
| **Protected Variations** | Contratos en `src/shared/contextforge/contracts.py` y excepciones en `src/shared/contextforge/exceptions.py`. | Protege a los consumidores frente a cambios en motores LLM, almacenes vectoriales o formatos de exportación. |

### 4.3 Patrones GoF Principales (1 por Categoría: Beneficios y Costos)

Para evitar sobreingeniería, la arquitectura del componente adopta **3 patrones GoF principales** (uno por categoría):

| Categoría | Patrón GoF | Implementación Exacta | Beneficio Técnico | Costo de Implementación |
| :--- | :--- | :--- | :--- | :--- |
| **Creacional** | **Builder** | `ContextForgeBuilder` (`src/shared/contextforge/builder.py`) | Ensamblado legible y seguro de configuración, dobles de prueba y extensiones sin constructores telescópicos. | Una clase adicional de configuración y leve duplicación de parámetros respecto a `ContextForge.__init__`. |
| **Estructural** | **Facade** | `ContextForge` (`src/shared/contextforge/client.py`) | API pública pequeña (4 operaciones principales) que delega los pipelines de ingesta, RAG y bundling a `_internal/pipelines.py`. | Requiere mantener la clase delgada (`<= 300` líneas) delegando toda lógica nueva en `_internal/`. |
| **Comportamiento** | **Strategy** | `IChunkingStrategy`, `IHybridRankingStrategy`, `IBundleExporter` (`contracts.py`, `strategies.py`) | Permite intercambiar y extender algoritmos de chunking, fusión híbrida y exportación sin condicionales rígidos (OCP). | Incrementa el número de clases pequeñas para algoritmos simples. |

#### Patrones Complementarios de Soporte (Uso Acotado en `_internal/`)

| Patrón | Implementación | Beneficio Técnico | Costo de Implementación |
| :--- | :--- | :--- | :--- |
| **Simple Factory / Registry** *(no es Factory Method GoF)* | `StrategyFactory`, `RetrieverFactory`, `BundleExporterRegistry` (`factories.py`, `exporters.py`) | Desacopla la selección dinámica de algoritmos/formatos por nombre y permite registrar extensiones en caliente. | Requiere gestionar claves de registro y validación explícita (`UnknownStrategyError`, `UnknownExportFormatError`). |
| **Pipeline de Reglas Ordenadas (Chain of Responsibility)** | `DocumentRuleChain` + `IDocumentRule` (`rules.py`) | Ejecuta reglas en orden FIFO determinista; soporta modo *fail-fast* por defecto y modo *collect-all* (`collect_all_validation_errors=True`) que agrega todas las violaciones en `DocumentValidationError.violations`. | El orden de registro define la prioridad en modo *fail-fast*. |
| **Decorator** | `AuditingOperationDecorator` (`decorators.py`) | Añade medición de latencia y trazabilidad de éxitos/fallos con `IClock` inyectable sin contaminar la lógica de negocio. | Introduce una capa extra de indirección en la pila de llamadas durante la depuración. |
| **Observer** | `KnowledgeEventBus` + `IKnowledgeObserver` (`events.py`) | Desacopla eventos del ciclo de vida (`knowledge.*`) con **aislamiento de excepciones** (`observer_errors`) y **despacho asíncrono opcional** (`async_event_dispatch=True`, `flush_events()`). | En modo asíncrono, el consumidor debe invocar `flush_events()` / `close()` si requiere esperar a observadores en segundo plano. |
