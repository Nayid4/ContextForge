"""Visual manual manifest: screenshots captured from the running app (public/docs/screenshots/)."""

from __future__ import annotations

from dataclasses import dataclass

SCREENSHOT_BASE = "/docs/screenshots"


@dataclass(frozen=True)
class Callout:
    number: int
    text: str


@dataclass(frozen=True)
class ManualStep:
    step: int
    slug: str  # file: <NN>-<slug>.png
    title: str
    route: str
    summary: str
    callouts: tuple[Callout, ...]

    @property
    def image(self) -> str:
        return f"{SCREENSHOT_BASE}/{self.step:02d}-{self.slug}.png"


MANUAL: tuple[ManualStep, ...] = (
    ManualStep(1, "workspace", "Explorador de documentos", "/app",
        "Punto de entrada del workspace: lista la documentación Markdown publicada del proyecto activo.",
        (Callout(1, "Selector de proyecto: cambia el espacio de conocimiento."), Callout(2, "Buscador y filtros por módulo."), Callout(3, "Tarjetas con estado editorial y versión."))),
    ManualStep(2, "reader", "Lector de documento", "/docs/view/…",
        "Vista de lectura con tabla de contenidos, historial de versiones y comentarios.",
        (Callout(1, "Contenido renderizado desde Markdown."), Callout(2, "Historial de versiones y diff."), Callout(3, "Comentarios y adjuntos del documento."))),
    ManualStep(3, "chat", "Chat RAG con citas", "/chat",
        "Pregunta en lenguaje natural y recibe respuestas ancladas a fragmentos citables.",
        (Callout(1, "Selección del agente y motor activo."), Callout(2, "Respuesta en streaming con citas."), Callout(3, "Valoración para detectar brechas de conocimiento."))),
    ManualStep(4, "bundler", "Compilador de Context Bundles", "/bundles",
        "Selecciona módulos, fija el presupuesto de tokens y descarga el paquete con su huella SHA-256.",
        (Callout(1, "Módulos incluidos en el bundle."), Callout(2, "Presupuesto de tokens y formato."), Callout(3, "Bundles guardados y descarga verificable."))),
    ManualStep(5, "agents", "Estudio de agentes", "/agents",
        "Crea agentes con reglas propias y publícalos vía API, OpenAI Gateway, MCP o widget.",
        (Callout(1, "Catálogo de agentes por proyecto."), Callout(2, "Plantillas y evaluaciones."), Callout(3, "Claves publicables y visibilidad."))),
    ManualStep(6, "settings", "Configuración e infraestructura", "/settings",
        "Motores de IA, base de datos y almacenamiento; las claves se muestran siempre enmascaradas.",
        (Callout(1, "Proveedores de IA (local y cloud)."), Callout(2, "Prueba de conexión con feedback inmediato."), Callout(3, "Diagnóstico de DB y storage."))),
    ManualStep(7, "knowledge-health", "Salud del conocimiento", "/knowledge-health",
        "Panel de brechas, documentos por revisar y calidad de las respuestas.",
        (Callout(1, "Indicadores clave."), Callout(2, "Brechas detectadas automáticamente."), Callout(3, "Acciones de remediación."))),
)
