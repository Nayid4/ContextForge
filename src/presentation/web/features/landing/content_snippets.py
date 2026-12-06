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

SKILL_CHECK_SAMPLE = '''$ python .agents/skills/contextforge-knowledge/scripts/cli.py check --repo ./pagos-core --dry-run
# ContextForge Check (default) — 0 LLM tokens
- Stack detectado: langs=['python'], frameworks=['fastapi'], orms=['alembic', 'sqlalchemy']
- Borradores abiertos: 0/10
- Modulos evaluados: 6 | Afectados/faltantes: 6 | Informativos (skill_version): 0
- Tokens estimados para sincronizar: 780
  [AFFECTED] capabilities/payments.md (payments) -> missing_remote_doc | hash=6880a6f5181c7773 | est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0
  [AFFECTED] engineering/08-config-and-deployment.md (config_env) -> missing_remote_doc | hash=cf76ac5a11bac3c3 | est=0 (diff=0, skel=0, doc=0, out=0) | measured_llm=0
  [AFFECTED] capabilities/webhooks.md (webhooks) -> missing_remote_doc | hash=6fc1c97f2ed94593 | est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0'''

SKILL_BOOTSTRAP_PLAN_SAMPLE = '''$ python .agents/skills/contextforge-knowledge/scripts/cli.py bootstrap --repo ./pagos-core --plan
# ContextForge Bootstrap Plan (default)
- Stack: langs=['python'] | frameworks=['fastapi'] | orms=['alembic', 'sqlalchemy'] | tests=[]
- Technical-audit seed: ninguno (deteccion por manifiestos)
- Documentos faltantes: 6 | Tokens estimados: 780 | Presupuesto (--max-tokens): 8000
  - [narrative] capabilities/payments.md (modulo=payments, prioridad=9, archivos=2, est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0)
  - [deterministic] engineering/08-config-and-deployment.md (modulo=config_env, prioridad=9, archivos=2, est=0 (diff=0, skel=0, doc=0, out=0) | measured_llm=0)
  - [narrative] capabilities/webhooks.md (modulo=webhooks, prioridad=7, archivos=1, est=260 (diff=0, skel=60, doc=0, out=200) | measured_llm=0)'''
