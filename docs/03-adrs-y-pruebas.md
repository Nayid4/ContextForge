# Registro de Decisiones de Diseño (ADRs) y Guía de Compilación y Pruebas

## 1. Registro de Decisiones de Diseño (ADRs)

### ADR-001: Separación Estricta entre API Pública (`contextforge`) e Implementación Privada (`_internal`)
- **Contexto**: Los consumidores y equipos pares (Parte II) deben reutilizar y extender el componente sin depender de detalles internos susceptibles de cambiar.
- **Decisión**: Exponer únicamente `ContextForge`, `ContextForgeBuilder`, DTOs inmutables (`models.py`), contratos (`contracts.py`) y excepciones (`exceptions.py`) mediante `__all__` en `src/shared/contextforge/__init__.py`. Toda implementación concreta reside en `src/shared/contextforge/_internal/`.
- **Alternativas consideradas**: Exponer todos los módulos del proyecto FastAPI directamente; descartado por alto acoplamiento y fuga de dependencias web/ORM.
- **Consecuencias**: Contratos estables y superficie de aprendizaje pequeña; obliga a mantener sincronizado `__all__` cuando se incorporan nuevos contratos públicos.

### ADR-002: Núcleo Reutilizable con Cero Dependencias Externas Obligatorias
- **Contexto**: El componente debe poder instalarse y probarse en cualquier proyecto Python sin exigir Docker, bases de datos ni servidores LLM.
- **Decisión**: Implementar `InMemoryLexicalStore` (BM25 puro en Python), `InMemoryVectorStore` (similitud coseno por n-gramas), `parse_markdown_file` y `ExtractiveFallbackLLMProvider` usando únicamente la biblioteca estándar de Python (`dependencies = []` en `pyproject.toml`), manteniendo FastAPI/ChromaDB/SQLite como extras opcionales (`[web]`).
- **Alternativas consideradas**: Requerir `chromadb` y `rank-bm25` en el núcleo; descartado por peso de instalación (~500 MB) y fricción en entornos académicos/CI.
- **Consecuencias**: Instalación instantánea (`pip install -e .`) y ejecución determinista en cualquier máquina; los equipos que necesiten embeddings neuronales inyectan su propio `IVectorStore` o usan el extra `[web]`.

### ADR-003: Búsqueda Híbrida Pluggable con Estrategias RRF y Ponderación Lineal
- **Contexto**: La documentación técnica mezcla términos exactos (códigos, endpoints, símbolos) con preguntas conceptuales en lenguaje natural.
- **Decisión**: Combinar recuperación léxica y vectorial mediante `IHybridRankingStrategy` con `ReciprocalRankFusionStrategy` por defecto y `WeightedLinearRankingStrategy` como alternativa, más registro abierto para estrategias de terceros.
- **Alternativas consideradas**: Usar únicamente búsqueda vectorial; descartado porque degrada coincidencias exactas de identificadores técnicos.
- **Consecuencias**: Mejor precisión general y extensibilidad total; introduce doble consulta sobre ambos almacenes en modo `hybrid`.

### ADR-004: Gobernanza Documental Ordenada mediante `DocumentRuleChain` (`IDocumentRule`)
- **Contexto**: Cada proyecto que adopte ContextForge puede exigir metadatos distintos (tags obligatorios, límites de tamaño, convenciones de título).
- **Decisión**: Encapsular las validaciones de ingesta en `DocumentRuleChain` ejecutando instancias de `IDocumentRule` en orden **FIFO determinista** (primero las 3 reglas base y luego las registradas con `register_rule()`). Soporta modo *fail-fast* por defecto y modo de agregación completa (`ContextForgeConfig(collect_all_validation_errors=True)`), que reporta todas las infracciones en `DocumentValidationError.violations`.
- **Alternativas consideradas**: Validar con condicionales fijos dentro de `ingest()`; descartado por violar el principio Abierto/Cerrado (OCP).
- **Consecuencias**: Reglas altamente cohesivas y contrato de orden explícito y verificable en `tests/unit/contextforge/test_ingestion_and_rules.py`.

### ADR-005: Unificación del Repositorio y Eliminación de `packages/sdd_governance_engine/`
- **Contexto**: La coexistencia previa de `src/presentation/frontend/` y `packages/sdd_governance_engine/` duplicaba convenciones y confundía cuál era el paquete distribuible real.
- **Decisión**: Consolidar la interfaz web bajo `src/presentation/web/`, encapsular el componente distribuible `contextforge v1.0.0` en `src/shared/contextforge/` (respetando las 4 capas Clean Architecture en `src/`) y eliminar físicamente `packages/sdd_governance_engine/` del repositorio.
- **Alternativas consideradas**: Mantener dos paquetes independientes en el mismo repositorio; descartado porque fragmentaba el dominio real.
- **Consecuencias**: Árbol de directorios coherente y único paquete distribuible `contextforge v1.0.0` (etiqueta Git `v1.0.0`).

---

## 2. Instrucciones para Compilar, Instalar y Ejecutar Pruebas

### 2.1 Preparación del entorno e instalación del paquete

```bash
# Clonar el repositorio oficial
git clone https://github.com/Nayid4/ContextForge.git
cd ContextForge

# Crear y activar entorno virtual (opcional si ya existe .venv)
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

# Instalar el componente reutilizable y herramientas de desarrollo
pip install -e ".[dev]"

# Opcional: instalar dependencias de la plataforma web completa
pip install -r requirements-dev.txt
```

### 2.2 Ejecutar la aplicación de ejemplo de consola

```bash
python examples/agent_knowledge_cli.py
```

### 2.3 Ejecutar pruebas unitarias modulares y verificar cobertura (>= 70%)

```bash
# Suite modular del componente reutilizable (cobertura >= 70% requerida; real >= 96%)
pytest tests/unit/contextforge --cov=contextforge --cov-report=term-missing --cov-fail-under=70

# Suite completa de la plataforma (dominio, aplicación, infraestructura, API, MCP y UI)
pytest -q
```

### 2.4 Ejecutar verificación de tipado estricto (`mypy --strict`)

```bash
python -m mypy --strict src/shared/contextforge
```

### 2.5 Ejecutar auditoría automática de calidad (<= 300 líneas, 0 deps, 0 fugas `__all__`, 0 stubs LSP)

```bash
# Auditoría estructural del componente distribuible
python scripts/audit_component_quality.py

# Verificación de drift entre Context.md y el código real
python scripts/verify_context_drift.py
```

*(Todos estos pasos se ejecutan automáticamente en GitHub Actions vía [.github/workflows/ci.yml](../.github/workflows/ci.yml).)*

### 2.6 Empaquetar distribución (wheel / sdist)

```bash
pip install build
python -m build
```

Los artefactos distribuibles (`contextforge-1.0.0-py3-none-any.whl` y `.tar.gz`) se generan en `dist/`.
