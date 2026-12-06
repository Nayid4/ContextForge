"""Code samples shown in the docs (single source of truth; highlighted client-side)."""

from __future__ import annotations

QS_INGEST = '''from contextforge import ContextForge, KnowledgeDocument

engine = ContextForge()

report = engine.ingest([
    KnowledgeDocument(
        doc_id="engineering/retries.md",
        title="Política de Reintentos",
        collection="engineering",
        tags=("webhooks", "resilience"),
        content="# Reintentos\\nBackoff exponencial hasta 5 intentos antes de DLQ.",
    ),
])
print(report.documents_indexed, report.chunks_created)'''

QS_SEARCH = '''hits = engine.search(
    "backoff exponencial DLQ",
    top_k=3,
    mode="hybrid",    # lexical | vector | hybrid
    ranking="rrf",    # rrf | weighted
)
for hit in hits:
    print(f"{hit.score:.3f}  {hit.doc_id}  {hit.title}")'''

QS_ASK = '''rag = engine.ask("¿Cuántos reintentos aplica un webhook?")

print(rag.answer)
print([c.doc_id for c in rag.citations])   # citas verificables
print(rag.grounded, rag.provider_name)     # True, extractive-local'''

QS_BUNDLE = '''bundle = engine.compile_bundle(
    "Agent Context",
    query="webhooks",
    max_tokens=2000,
    export_format="markdown",   # markdown | json | xml
)
assert bundle.estimated_tokens <= bundle.max_tokens
print(bundle.included_doc_ids, bundle.omitted_doc_ids)'''

EXTEND = '''from contextforge import ContextForgeBuilder, IBundleExporter

class YamlExporter(IBundleExporter):
    @property
    def format_name(self) -> str:
        return "yaml"

    def export(self, name, documents, estimated_tokens, max_tokens) -> str:
        lines = [f"name: {name}", f"tokens: {estimated_tokens}/{max_tokens}", "documents:"]
        lines += [f"  - {d.doc_id}" for d in documents]
        return "\\n".join(lines)

engine = ContextForgeBuilder().with_exporter(YamlExporter()).build()'''

DEPLOY_CLI = '''# 1. Instala la CLI e inicia sesión
npm i -g vercel && vercel login

# 2. Enlaza el repositorio y crea los recursos gestionados
vercel link
vercel integration add neon      # PostgreSQL con pooler  -> DATABASE_URL
vercel blob create-store         # Vercel Blob            -> BLOB_READ_WRITE_TOKEN

# 3. Secretos de la app (nunca en el repositorio)
vercel env add JWT_SECRET_KEY production
vercel env add MASTER_VAULT_KEY production
vercel env add ANTHROPIC_API_KEY production   # o OPENAI_API_KEY / GEMINI_API_KEY

# 4. Despliega
vercel --prod'''

VERCEL_JSON = '''{
  "functions": { "api/index.py": { "maxDuration": 60, "includeFiles": "{src,docs}/**" } },
  "rewrites": [{ "source": "/(.*)", "destination": "/api/index" }]
}'''

# --- BEGIN GENERATED SKILL SAMPLES (regenerar con: python scripts/capture_literal_skill_outputs.py --write) ---
SKILL_SAMPLE_VERSION = 'v1.0.0'
SKILL_SAMPLE_DATE = '2026-12-06'
SKILL_SAMPLE_GENERATOR_CMD = 'python scripts/capture_literal_skill_outputs.py --write'
SKILL_CHECK_SAMPLE = "$ python .agents/skills/contextforge-knowledge/scripts/cli.py check --repo ./pagos-core --dry-run\n# ContextForge Check (pagos-core) — 0 LLM tokens\n- Stack detectado: langs=['python'], frameworks=['fastapi'], orms=['alembic', 'sqlalchemy']\n- Borradores abiertos: 0/10\n- Modulos evaluados: 6 | Afectados/faltantes: 6 | Informativos (skill_version): 0\n- Tokens estimados para sincronizar: 780\n  [AFFECTED] engineering/08-config-and-deployment.md (config_env) -> missing_remote_doc | hash=14be1daa411fdf1e | est=0 (diff=0, skel=0, doc=0, out=0) | measured_llm=0\n  [AFFECTED] capabilities/payments.md (payments) -> missing_remote_doc | hash=817f88d616dea5f0 | est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0\n  [AFFECTED] capabilities/webhooks.md (webhooks) -> missing_remote_doc | hash=da04c173ba8fba95 | est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0\n  [AFFECTED] engineering/01-architecture-and-patterns.md (architecture_overview) -> missing_remote_doc | hash=e3b0c44298fc1c14 | est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0\n  [AFFECTED] engineering/03-data-model-and-dictionary.md (data_model) -> missing_remote_doc | hash=e3b0c44298fc1c14 | est=0 (diff=0, skel=0, doc=0, out=0) | measured_llm=0\n  [AFFECTED] engineering/06-business-rules.md (business_rules) -> missing_remote_doc | hash=e3b0c44298fc1c14 | est=0 (diff=0, skel=0, doc=0, out=0) | measured_llm=0"
SKILL_BOOTSTRAP_PLAN_SAMPLE = "$ python .agents/skills/contextforge-knowledge/scripts/cli.py bootstrap --repo ./pagos-core --plan\n# ContextForge Bootstrap Plan (pagos-core)\n- Stack: langs=['python'] | frameworks=['fastapi'] | orms=['alembic', 'sqlalchemy'] | tests=[]\n- Technical-audit seed: ninguno (deteccion por manifiestos)\n- Documentos faltantes: 6 | Tokens estimados: 780 | Presupuesto (--max-tokens): 8000\n  - [deterministic] engineering/08-config-and-deployment.md (modulo=config_env, prioridad=4, archivos=2, est=0 (diff=0, skel=0, doc=0, out=0) | measured_llm=0)\n  - [narrative] capabilities/payments.md (modulo=payments, prioridad=2, archivos=1, est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0)\n  - [narrative] capabilities/webhooks.md (modulo=webhooks, prioridad=2, archivos=1, est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0)\n  - [narrative] engineering/01-architecture-and-patterns.md (modulo=architecture_overview, prioridad=0, archivos=0, est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0)\n  - [deterministic] engineering/03-data-model-and-dictionary.md (modulo=data_model, prioridad=0, archivos=0, est=0 (diff=0, skel=0, doc=0, out=0) | measured_llm=0)\n  - [deterministic] engineering/06-business-rules.md (modulo=business_rules, prioridad=0, archivos=0, est=0 (diff=0, skel=0, doc=0, out=0) | measured_llm=0)"
# --- END GENERATED SKILL SAMPLES ---
