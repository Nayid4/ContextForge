"""ContextForge Universal MCP Server Tools Registration using CQRS Mediator (BR-04, BR-10)."""

from __future__ import annotations

from application.bundles.queries.McpQueryContext import McpQueryContextQuery
from infrastructure.di import get_container
from presentation.mcp.fastmcp_engine import FastMCP
from presentation.mcp.mcp_tool_definition import MCPToolDefinition

mcp_server = FastMCP(
    name="ContextForge-Knowledge-Hub",
    instructions=(
        "Base de conocimiento publicada de ContextForge por proyecto. "
        "1) Usa list_project_structure para descubrir qué documentos publicados existen; "
        "2) usa search_project_context para buscar reglas, arquitectura o respuestas con citas por tema; "
        "3) usa get_document_full cuando necesites leer completo un archivo exacto por su doc_path. "
        "Consulta siempre estas herramientas antes de proponer cambios para respetar las reglas del proyecto."
    ),
)


@mcp_server.tool()
async def search_project_context(query: str, project_slug: str = "default", top_k: int = 5) -> str:
    """Busca fragmentos relevantes en la documentación publicada del proyecto mediante búsqueda híbrida (BM25 + vectorial).

    Úsala primero cuando tengas una pregunta técnica, una regla de negocio o un tema sin conocer la ruta exacta del archivo.
    Devuelve extractos citados con la ruta del documento (BR-04: solo documentos publicados).
    """
    c = get_container()
    res = await c.mediator.send(
        McpQueryContextQuery(tool_name="search_project_context", query=query, project_slug=project_slug, top_k=top_k)
    )
    if not res.is_error and res.value:
        return str(res.value)
    return (
        f"No se encontraron resultados publicados para '{query}' en el proyecto '{project_slug}'. "
        "Sugerencia: llama a list_project_structure(project_slug) para revisar qué documentos están publicados."
    )


@mcp_server.tool()
async def get_document_full(doc_path: str, project_slug: str = "default") -> str:
    """Lee el contenido Markdown completo de un documento publicado por su ruta exacta (doc_path).

    Úsala después de search_project_context o list_project_structure cuando necesites revisar todos los detalles,
    tablas o contratos de un archivo específico. Incluye ruta, estado editorial y versión publicada.
    """
    c = get_container()
    doc = await c.doc_repo.get_by_path(doc_path, project_slug=project_slug)
    if doc is None or doc.status.value != "published":
        return (
            f"Documento publicado '{doc_path}' no encontrado en el proyecto '{project_slug}'. "
            "Verifica la ruta con list_project_structure(project_slug) o confirma que el documento esté en estado published."
        )
    pub_v = doc.published_version or doc.current_version
    header = f"<!-- doc_path: {doc.path} | status: {doc.status.value} | published_version: v{pub_v} -->\n"
    return header + str(doc.content_markdown)


@mcp_server.tool()
async def list_project_structure(project_slug: str = "default") -> str:
    """Lista todas las rutas, títulos, módulos y versiones de los documentos publicados del proyecto.

    Úsala al iniciar una tarea para orientarte en la biblioteca del proyecto y elegir qué archivos leer con get_document_full.
    """
    c = get_container()
    docs = await c.doc_repo.list_all(project_slug=project_slug, only_published=True)
    if not docs:
        return f"El proyecto '{project_slug}' no contiene documentos publicados actualmente."
    lines = [f"# Estructura de Documentos Publicados — Proyecto `{project_slug}`\n"]
    for doc in sorted(docs, key=lambda d: d.path):
        pub_v = doc.published_version or doc.current_version
        lines.append(f"- `{doc.path}` — **{doc.title}** (`[{doc.module_name}]` · estado: `published` · v{pub_v})")
    return "\n".join(lines)


__all__ = ["FastMCP", "MCPToolDefinition", "get_document_full", "list_project_structure", "mcp_server", "search_project_context"]
