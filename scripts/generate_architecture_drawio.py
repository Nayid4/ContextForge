#!/usr/bin/env python3
"""Generates the native Draw.io diagrams of docs/architecture/ (re-runnable: `python scripts/generate_architecture_drawio.py`).

- architecture-overview.drawio : components, layers and data flow (1 page)
- design-patterns.drawio       : class/sequence diagrams of the patterns implemented in code (5 pages)
Names used here mirror real classes in src/ so the diagrams stay verifiable against the code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import quoteattr

OUT = Path(__file__).resolve().parent.parent / "docs" / "architecture"

STYLES = {
    "client": "rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f4;strokeColor=#a8a29e;fontColor=#1c1917;",
    "pres": "rounded=1;whiteSpace=wrap;html=1;fillColor=#dbeafe;strokeColor=#3b82f6;fontColor=#1e3a8a;",
    "app": "rounded=1;whiteSpace=wrap;html=1;fillColor=#fef3c7;strokeColor=#d97706;fontColor=#78350f;",
    "domain": "rounded=1;whiteSpace=wrap;html=1;fillColor=#dcfce7;strokeColor=#16a34a;fontColor=#14532d;",
    "infra": "rounded=1;whiteSpace=wrap;html=1;fillColor=#ffedd5;strokeColor=#ea580c;fontColor=#7c2d12;",
    "ext": "shape=cylinder3;whiteSpace=wrap;html=1;fillColor=#ede9fe;strokeColor=#7c3aed;fontColor=#4c1d95;boundedLbl=1;",
    "layer": "rounded=1;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#78716c;dashed=1;verticalAlign=top;align=left;spacingLeft=10;fontStyle=1;fontColor=#57534e;",
    "iface": "swimlane;fontStyle=3;childLayout=stackLayout;horizontal=1;startSize=34;fillColor=#dcfce7;strokeColor=#16a34a;whiteSpace=wrap;html=1;",
    "class": "swimlane;fontStyle=1;childLayout=stackLayout;horizontal=1;startSize=34;fillColor=#ffedd5;strokeColor=#ea580c;whiteSpace=wrap;html=1;",
    "cclass": "swimlane;fontStyle=1;childLayout=stackLayout;horizontal=1;startSize=34;fillColor=#dbeafe;strokeColor=#3b82f6;whiteSpace=wrap;html=1;",
    "member": "text;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;spacingLeft=6;overflow=hidden;whiteSpace=wrap;html=1;fontSize=11;",
    "note": "shape=note;whiteSpace=wrap;html=1;fillColor=#fff9c4;strokeColor=#ca8a04;fontSize=11;align=left;spacing=6;",
    "life": "shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;recursiveResize=0;outlineConnect=0;fillColor=#fef3c7;strokeColor=#d97706;",
}
ARROW = "endArrow=block;endFill=1;html=1;rounded=0;strokeColor=#44403c;fontSize=11;"
INHERIT = "endArrow=block;endFill=0;dashed=1;html=1;strokeColor=#16a34a;fontSize=11;"  # realization
ASSOC = "endArrow=open;html=1;strokeColor=#44403c;fontSize=11;"
RETURN = "endArrow=open;dashed=1;html=1;strokeColor=#78716c;fontSize=11;"


@dataclass
class Page:
    name: str
    cells: list[str] = field(default_factory=list)
    _id: int = 1

    def nid(self) -> str:
        self._id += 1
        return f"c{self._id}"

    def box(self, style: str, label: str, x: int, y: int, w: int, h: int, parent: str = "1") -> str:
        cid = self.nid()
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(label)} style="{STYLES.get(style, style)}" vertex="1" parent="{parent}">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )
        return cid

    def klass(self, kind: str, title: str, members: list[str], x: int, y: int, w: int = 250) -> str:
        h = 34 + 22 * len(members) + 4
        cid = self.box(kind, title, x, y, w, h)
        for i, text in enumerate(members):
            mid = self.nid()
            self.cells.append(
                f'<mxCell id="{mid}" value={quoteattr(text)} style="{STYLES["member"]}" vertex="1" parent="{cid}">'
                f'<mxGeometry y="{34 + 22 * i}" width="{w}" height="22" as="geometry"/></mxCell>'
            )
        return cid

    def edge(self, src: str, dst: str, label: str = "", style: str = ARROW, points: list[tuple[int, int]] | None = None) -> None:
        pts = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points or [])
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        self.cells.append(
            f'<mxCell id="{self.nid()}" value={quoteattr(label)} style="{style}" edge="1" parent="1" source="{src}" target="{dst}">'
            f'<mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell>'
        )

    def msg(self, x1: int, x2: int, y: int, label: str, style: str = ARROW) -> None:
        self.cells.append(
            f'<mxCell id="{self.nid()}" value={quoteattr(label)} style="{style}" edge="1" parent="1">'
            f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y}" as="sourcePoint"/>'
            f'<mxPoint x="{x2}" y="{y}" as="targetPoint"/></mxGeometry></mxCell>'
        )

    def xml(self, index: int) -> str:
        body = "".join(self.cells)
        return (
            f'<diagram id="p{index}" name={quoteattr(self.name)}><mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" '
            f'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1600" pageHeight="1100" math="0" shadow="0">'
            f'<root><mxCell id="0"/><mxCell id="1" parent="0"/>{body}</root></mxGraphModel></diagram>'
        )


def write(filename: str, pages: list[Page]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    xml = '<mxfile host="app.diagrams.net" agent="ContextForge generator" version="24.0.0">' + "".join(p.xml(i) for i, p in enumerate(pages)) + "</mxfile>"
    (OUT / filename).write_text(xml, encoding="utf-8")
    print("✔", OUT / filename)


# ----------------------------------------------------------------------------------------------------------------------
def overview() -> Page:
    p = Page("Arquitectura general")
    p.box("note", "<b>ContextForge — Arquitectura general</b><br>Regla de dependencia: Presentation → Application → Domain ← Infrastructure.<br>"
                  "Colores: azul=presentación, ámbar=aplicación, verde=dominio, naranja=infraestructura, violeta=servicios externos.", 20, 10, 560, 70)
    clients = [("Navegador<br>(Landing + Workspace)", 40), ("IDE / Agente<br>(cliente MCP)", 240), ("SDK OpenAI<br>(Gateway)", 440), ("Widget embebido<br>(sitios externos)", 640), ("Código Python<br>from contextforge import …", 840)]
    cids = [p.box("client", t, x, 100, 170, 56) for t, x in clients]

    p.box("layer", "PRESENTACIÓN  src/presentation", 20, 190, 1130, 130)
    pres = [
        p.box("pres", "Landing / Docs<br>GET /  ·  /app", 40, 225, 150, 70),
        p.box("pres", "Web UI (Jinja2 + Alpine)<br>/docs · /chat · /bundles · /agents", 205, 225, 190, 70),
        p.box("pres", "REST API v1<br>/api/v1 + Playground", 410, 225, 160, 70),
        p.box("pres", "Gateway OpenAI<br>/v1/chat/completions", 585, 225, 160, 70),
        p.box("pres", "Servidor MCP<br>/mcp (SSE)", 760, 225, 140, 70),
        p.box("pres", "Middlewares<br>Trace · Auth · RateLimit · RFC 7807", 915, 225, 215, 70),
    ]
    p.box("layer", "APLICACIÓN  src/application  (CQRS)", 20, 350, 1130, 120)
    mediator = p.box("app", "Mediator<br>+ pipeline: Logging → Validation → Audit", 40, 385, 300, 65)
    handlers = p.box("app", "Commands / Queries + Handlers<br>CompileContextBundle · AskRagAssistant · …", 365, 385, 360, 65)
    p.box("app", "Casos de uso por contexto<br>documents · projects · rag · bundles · users", 750, 385, 380, 65)

    p.box("layer", "DOMINIO  src/domain  (sin dependencias de frameworks)", 20, 500, 1130, 120)
    ports = p.box("domain", "Puertos (Protocol)<br>IFileStorageService · ILLMProviderPort · I*RepositoryPort", 40, 535, 400, 65)
    p.box("domain", "Entidades y reglas<br>DocumentAggregate · ContextBundleEntity · Grounding/Routing policies", 465, 535, 420, 65)
    p.box("domain", "ErrorOr / DomainError<br>(RFC 7807)", 910, 535, 220, 65)

    p.box("layer", "INFRAESTRUCTURA  src/infrastructure  (adaptadores)", 20, 650, 1130, 150)
    repos = p.box("infra", "Repositorios SQL<br>SQLAlchemy async<br>SQLite WAL | PostgreSQL (NullPool)", 40, 690, 210, 90)
    store = p.box("infra", "Storage Adapter<br>LocalFileStorage | VercelBlobStorage<br>(FileStorageFactory)", 265, 690, 220, 90)
    llm = p.box("infra", "LLM Strategies<br>HttpMulti · Cli · ExtractiveFallback<br>(AIStrategyFactory)", 500, 690, 230, 90)
    idx = p.box("infra", "Índices híbridos<br>SQLite FTS5 (BM25) + vector 4-gram", 745, 690, 210, 90)
    cfg = p.box("infra", "Options / Config<br>env vars · runtime Vercel", 970, 690, 160, 90)

    db = p.box("ext", "PostgreSQL<br>Neon / Vercel Postgres", 40, 850, 150, 90)
    blob = p.box("ext", "Vercel Blob", 270, 850, 130, 90)
    prov = p.box("ext", "Proveedores LLM<br>OpenAI · Anthropic · Gemini · Ollama", 500, 850, 230, 90)
    p.box("ext", "/tmp (efímero)<br>SQLite + índices", 790, 850, 150, 90)
    comp = p.box("cclass", "Componente reutilizable  src/contextforge\n(0 dependencias)", 1010, 850, 140, 90)

    for c, t in zip(cids[:4], pres[:4] + [pres[3]]):
        pass
    p.edge(cids[0], pres[0], "HTTP"); p.edge(cids[0], pres[1], "HTTP")
    p.edge(cids[1], pres[4], "JSON-RPC"); p.edge(cids[2], pres[3], "HTTPS"); p.edge(cids[3], pres[2], "HTTPS")
    p.edge(cids[4], comp, "import", points=[(925, 600), (1080, 600)])
    for pr in (pres[1], pres[2], pres[3], pres[4]):
        p.edge(pr, mediator, "", points=[])
    p.edge(mediator, handlers, "send()")
    p.edge(handlers, ports, "usa puertos")
    p.edge(ports, repos, "implementa", INHERIT); p.edge(ports, store, "implementa", INHERIT); p.edge(ports, llm, "implementa", INHERIT)
    p.edge(repos, db, "asyncpg · pooler"); p.edge(store, blob, "SDK vercel.blob"); p.edge(llm, prov, "HTTPS (claves solo servidor)")
    p.edge(cfg, store, "elige adaptador", ASSOC)
    p.edge(handlers, idx, "búsqueda híbrida", ASSOC, points=[(850, 475)])
    return p


# ----------------------------------------------------------------------------------------------------------------------
def pattern_adapter() -> Page:
    p = Page("1 · Adapter + Factory (Storage)")
    p.box("note", "<b>Adapter + Factory — almacenamiento de archivos</b><br>Problema: el código local (disco) no funciona en Vercel (FS de solo lectura).<br>"
                  "Solución: el dominio depende del puerto IFileStorageService; la fábrica elige el adaptador por configuración.", 20, 10, 700, 70)
    port = p.klass("iface", "«interface» IFileStorageService", ["+ save_bytes(category, project_slug, file_name, content, mime_type)", "+ read_bytes(storage_key): bytes", "+ delete(storage_key): bool"], 330, 130, 400)
    local = p.klass("class", "LocalFileStorageService", ["- _base: Path", "+ save_bytes(…)  → disco, anti path-traversal", "+ read_bytes / delete"], 20, 340, 340)
    blob = p.klass("class", "VercelBlobStorageService", ["- _access, _prefix", "+ save_bytes(…)  → put_blob()", "+ read_bytes → get_blob() · delete → delete_blob()", "- _assert_in_prefix(key)"], 420, 340, 400)
    fac = p.klass("cclass", "FileStorageFactory", ["+ create(options: StorageOptions): IFileStorageService"], 900, 130, 330)
    opt = p.klass("cclass", "StorageOptions", ["storage_provider: local | vercel_blob", "blob_read_write_token (secreto)", "local_storage_path"], 900, 270, 330)
    uc = p.klass("cclass", "UploadAttachmentCommandHandler", ["- _storage: IFileStorageService", "+ handle(request)"], 20, 130, 270)
    p.edge(local, port, "", INHERIT); p.edge(blob, port, "", INHERIT)
    p.edge(uc, port, "depende de (DIP)", ASSOC)
    p.edge(fac, local, "crea", ARROW, [(1065, 300), (190, 300)]); p.edge(fac, blob, "crea", ARROW, [(1065, 320), (620, 320)])
    p.edge(opt, fac, "configura", ASSOC)
    return p


def pattern_strategy() -> Page:
    p = Page("2 · Strategy (LLM, ranking, chunking)")
    p.box("note", "<b>Strategy</b> — proveedor LLM (plataforma) y chunking / ranking / exportadores (componente).<br>"
                  "Problema: múltiples motores intercambiables sin if/else en los casos de uso.", 20, 10, 700, 60)
    port = p.klass("iface", "«interface» ILLMProviderPort", ["+ generate(...)  / stream(...)"], 40, 120, 300)
    a = p.klass("class", "HttpMultiLlmAdapter", ["OpenAI · Anthropic · Gemini · Ollama…", "API key resuelta de la env var"], 40, 250, 300)
    b = p.klass("class", "CliLlmAdapter", ["claude / gemini / agy CLI (solo local)"], 40, 350, 300)
    c = p.klass("class", "ExtractiveFallbackAdapter", ["RAG determinista, sin red"], 40, 430, 300)
    f = p.klass("cclass", "AIStrategyFactory", ["+ create(config, vault, timeout): ILLMProviderPort"], 420, 120, 330)
    r = p.klass("cclass", "resolve_seed_presets()", ["AI_PROVIDER / <PROV>_MODEL / <PROV>_BASE_URL", "Vercel: 1ª API key presente o extractive"], 420, 240, 330)
    for x in (a, b, c):
        p.edge(x, port, "", INHERIT)
    p.edge(f, a, "elige", ARROW, [(585, 285)]); p.edge(r, f, "proveedor activo", ASSOC)
    p.klass("iface", "«interface» IHybridRankingStrategy", ["+ fuse(lexical, vector, top_k)"], 880, 120, 330)
    p.klass("class", "RRF · Weighted", ["registro por alias: register_ranking_strategy()"], 880, 215, 330)
    p.klass("iface", "«interface» IChunkingStrategy", ["+ chunk(document)"], 880, 330, 330)
    p.klass("class", "heading_aware · sliding_window", ["register_chunking_strategy()"], 880, 410, 330)
    return p


def pattern_facade_builder() -> Page:
    p = Page("3 · Facade + Builder + Observer (componente)")
    p.box("note", "<b>Facade</b> ContextForge oculta la tubería ingest→index→search→RAG→bundle.<br><b>Builder</b> compone el motor con extensiones. "
                  "<b>Observer</b> publica eventos (knowledge.ingested …).", 20, 10, 760, 60)
    b = p.klass("cclass", "ContextForgeBuilder", ["+ with_config / with_stores / with_llm_provider", "+ with_chunking_strategy / with_ranking_strategy", "+ with_exporter / with_rule / with_observer", "+ build(): ContextForge"], 20, 110, 320)
    f = p.klass("class", "«Facade» ContextForge", ["+ ingest(documents)", "+ search(query, top_k, mode, ranking)", "+ ask(question)", "+ compile_bundle(name, max_tokens, format)", "+ register_*() / subscribe()"], 420, 110, 340)
    obs = p.klass("iface", "«interface» IKnowledgeObserver", ["+ on_event(event: KnowledgeEvent)"], 860, 110, 300)
    lex = p.klass("iface", "«interface» ILexicalStore", ["BM25 en memoria (por defecto)"], 420, 330, 240)
    vec = p.klass("iface", "«interface» IVectorStore", ["n-gramas en memoria (por defecto)"], 690, 330, 240)
    llm = p.klass("iface", "«interface» ILLMProvider", ["extractivo por defecto"], 960, 330, 240)
    p.edge(b, f, "build()"); p.edge(f, obs, "publish()", ASSOC)
    p.edge(f, lex, "", ASSOC); p.edge(f, vec, "", ASSOC); p.edge(f, llm, "", ASSOC, [(960, 290)])
    return p


def pattern_cqrs() -> Page:
    p = Page("4 · Mediator + pipeline (CQRS) — secuencia")
    p.box("note", "<b>Mediator + Chain of Responsibility</b>: POST /api/v1/bundles/compile.<br>Cada behavior es un decorador del handler (OCP): se añaden sin tocar los casos de uso.", 20, 10, 760, 60)
    names = ["Router<br>bundles_router", "Mediator", "Validation<br>Behavior", "Audit<br>Behavior", "CompileContext<br>BundleHandler", "SqlBundle<br>Repository", "IFileStorage<br>Service"]
    xs = [60 + i * 200 for i in range(len(names))]
    for n, x in zip(names, xs):
        p.box("life", n, x, 100, 110, 50)
        p.cells.append(f'<mxCell id="{p.nid()}" value="" style="endArrow=none;dashed=1;html=1;strokeColor=#a8a29e;" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{x + 55}" y="150" as="sourcePoint"/><mxPoint x="{x + 55}" y="640" as="targetPoint"/></mxGeometry></mxCell>')
    c = [x + 55 for x in xs]
    steps = [(0, 1, 190, "execute_or_raise(CompileContextBundleCommand)"), (1, 2, 240, "handle(request, next)"),
             (2, 2, 280, "validate(): errores → ErrorOr.fail"), (2, 3, 320, "next()"), (3, 4, 360, "next()  → handle(request)"),
             (4, 5, 410, "save(bundle)"), (4, 6, 460, "save_bytes('bundles', …)  (best-effort)"),
             (6, 4, 500, "StoredFileDescriptor"), (4, 3, 540, "ErrorOr[ContextBundleEntity]"), (3, 3, 575, "append audit event"), (1, 0, 620, "bundle / ProblemDetails")]
    for a, b, y, label in steps:
        if a == b:
            p.msg(c[a], c[a] + 70, y, label, ASSOC)
        else:
            p.msg(c[a], c[b], y, label, RETURN if a > b else ARROW)
    return p


def pattern_vercel() -> Page:
    p = Page("5 · Configuración cloud-native (Options)")
    p.box("note", "<b>Options + detección de runtime</b>: toda la infraestructura se resuelve por variables de entorno (12-factor).<br>"
                  "RuntimeEnvironment decide rutas escribibles (/tmp), NullPool y valores seguros por defecto.", 20, 10, 760, 60)
    rt = p.klass("cclass", "RuntimeEnvironment", ["is_vercel · is_serverless · is_production", "writable_path(local, tmp)", "apply_serverless_safe_defaults()"], 20, 120, 320)
    db = p.klass("class", "DatabaseOptions", ["DATABASE_URL | POSTGRES_URL | …", "normalize_async_database_url()", "serverless → NullPool + statement_cache_size=0"], 420, 120, 360)
    st = p.klass("class", "StorageOptions", ["BLOB_READ_WRITE_TOKEN → vercel_blob", "local → /tmp en serverless"], 420, 270, 360)
    ai = p.klass("class", "AiOptions + resolve_seed_presets", ["AI_PROVIDER · <PROV>_API_KEY", "sin clave → extractive_fallback"], 420, 390, 360)
    fa = p.klass("cclass", "SettingsFactory.load()", ["EnvFileLoader → safe defaults → Options"], 860, 200, 320)
    for x in (db, st, ai):
        p.edge(rt, x, "", ASSOC)
        p.edge(x, fa, "", ASSOC)
    return p


if __name__ == "__main__":
    write("architecture-overview.drawio", [overview()])
    write("design-patterns.drawio", [pattern_adapter(), pattern_strategy(), pattern_facade_builder(), pattern_cqrs(), pattern_vercel()])
