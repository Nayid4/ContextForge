"""Read-only sample knowledge base used by the live sandbox (published docs of a fictional payments team)."""

from __future__ import annotations

from contextforge import KnowledgeDocument

DEFAULT_QUERY = "¿Cuántos reintentos aplica un webhook?"

SAMPLE_DOCUMENTS: tuple[KnowledgeDocument, ...] = (
    KnowledgeDocument(
        doc_id="engineering/retries.md", title="Política de Reintentos", collection="engineering", tags=("webhooks", "resilience"),
        content="# Reintentos de Webhooks\nLos webhooks fallidos aplican backoff exponencial hasta 5 intentos antes de enviarse a la DLQ.\n"
                "## Códigos de error\nERR_WEBHOOK_504 indica timeout del receptor: se reintenta. ERR_WEBHOOK_410 indica endpoint eliminado: no se reintenta.",
    ),
    KnowledgeDocument(
        doc_id="engineering/auth.md", title="Autenticación y Tokens", collection="engineering", tags=("security", "jwt"),
        content="# Autenticación\nLos tokens JWT de acceso expiran a los 15 minutos. El refresh token dura 7 días y se rota en cada uso.\n"
                "## API Keys\nLas claves de servicio usan el encabezado X-API-Key y se almacenan solo como hash SHA-256.",
    ),
    KnowledgeDocument(
        doc_id="ops/deploy.md", title="Runbook de Despliegue", collection="ops", tags=("deploy", "vercel"),
        content="# Despliegue\nCada pull request genera un preview en Vercel. La rama main despliega a producción tras pasar CI.\n"
                "## Rollback\nPara revertir, promueve el despliegue anterior desde el panel; las migraciones son aditivas.",
    ),
    KnowledgeDocument(
        doc_id="ops/incidents.md", title="Gestión de Incidentes", collection="ops", tags=("oncall", "sev"),
        content="# Incidentes\nSEV1: respuesta en 15 minutos y puente de guardia. SEV2: respuesta en 1 hora.\n"
                "## Postmortem\nTodo SEV1 requiere postmortem sin culpables en las 72 horas siguientes.",
    ),
    KnowledgeDocument(
        doc_id="product/pricing.md", title="Reglas de Precios", collection="product", tags=("billing",),
        content="# Precios\nEl plan Team incluye 10 proyectos y 5 GB de adjuntos. Las cuotas se recalculan al inicio de cada mes.\n"
                "## Facturación\nLas facturas se emiten en USD con corte el día 1.",
    ),
)
