---
title: 'Patrones de diseño y análisis de trade-offs'
module: architecture
library_id: default
tags: [architecture, design-patterns, solid, adr]
description: 'Por qué, beneficios y costos de cada patrón implementado en ContextForge.'
---

# Patrones de diseño implementados

Diagramas: [`design-patterns.drawio`](design-patterns.drawio) (una página por patrón). Principios aplicados: SRP, OCP, DIP y arquitectura limpia
(`presentation → application → domain ← infrastructure`). Cada archivo nuevo se mantiene por debajo de 300 líneas.

## 1. Adapter + Factory — almacenamiento de archivos

*Código:* `domain/ports/file_storage_port.py`, `infrastructure/integrations/storage/{local_file_storage,vercel_blob_storage,file_storage_factory}.py`.

- **Por qué:** el almacenamiento en disco falla en Vercel (sistema de archivos de solo lectura, `/tmp` efímero). El dominio no debía conocer ese detalle.
- **Beneficios:** *mantenibilidad* (un solo punto de cambio por proveedor); *extensibilidad* (S3/GCS = una clase + una rama en la fábrica, OCP); *testabilidad* (se inyecta un doble de prueba; el adaptador Blob se probó con un SDK falso).
- **Costos:** una abstracción más entre el caso de uso y el disco; el contrato común limita funciones propias de cada proveedor (URLs firmadas, metadatos); `storage_key` pasa a ser un *pathname* lógico, no una ruta.

## 2. Strategy — proveedores LLM, ranking y chunking

*Código:* `AIStrategyFactory` + `HttpMultiLlmAdapter | CliLlmAdapter | ExtractiveFallbackAdapter`; en el componente `IHybridRankingStrategy`, `IChunkingStrategy`, `IBundleExporter`.

- **Por qué:** hay ≥ 7 motores de IA intercambiables y el RAG debe funcionar sin red. Evita cascadas `if provider == …` en los casos de uso.
- **Beneficios:** agregar un motor o un formato no toca código existente (OCP); el fallback extractivo hace los tests deterministas; cambiar de motor es configuración.
- **Costos:** más clases pequeñas; el mínimo común denominador de la interfaz oculta capacidades específicas (tool-calling); exige registro por alias y buena documentación.

## 3. Facade + Builder — consumo del componente reutilizable

*Código:* `contextforge/client.py` (`ContextForge`), `contextforge/builder.py` (`ContextForgeBuilder`).

- **Por qué:** quien integra el componente solo debe aprender 4 operaciones (`ingest`, `search`, `ask`, `compile_bundle`), no la tubería interna.
- **Beneficios:** frontera pública estable (`_internal/` puede cambiar sin ruptura); configuración legible con *fluent builder*; 0 dependencias.
- **Costos:** la fachada concentra responsabilidades (riesgo de «clase Dios» si crece); el Builder añade código repetitivo para pocas opciones.

## 4. Observer — eventos del conocimiento

*Código:* `IKnowledgeObserver`, `contextforge/_internal/events.py`.

- **Por qué:** auditoría y métricas sin acoplar el motor a ellas.
- **Beneficios:** extensibilidad (suscribir sin editar); testabilidad (observador espía).
- **Costos:** flujo implícito más difícil de depurar; los observadores síncronos pueden penalizar la latencia si hacen trabajo pesado.

## 5. Mediator + Chain of Responsibility (CQRS)

*Código:* `application/common/{mediator,validation_pipeline_behavior,audit_event_store_behavior,logging_and_timing_behavior}.py`.

- **Por qué:** los routers HTTP, MCP y la UI comparten los mismos casos de uso con validación, auditoría y métricas uniformes.
- **Beneficios:** SRP por handler; los *cross-cutting concerns* se añaden como behaviors (OCP); casos de uso testeables sin HTTP.
- **Costos:** más ficheros por caso de uso (Command, Validation, Handler); indirección al navegar el código; curva de aprendizaje para quien no conoce CQRS.

## 6. Repository + Ports (arquitectura hexagonal / DIP)

*Código:* `domain/*/…_port.py`, `infrastructure/persistence/repositories/sql_*.py`, `domain/bundles/bundle_repository_port.py`.

- **Por qué:** el mismo dominio corre con SQLite (local) y PostgreSQL (Vercel).
- **Beneficios:** cambio de motor de BD sin tocar el dominio; pruebas con repositorios en memoria.
- **Costos:** mapeo ORM ↔ entidad (código de traducción); riesgo de consultas ineficientes escondidas tras la interfaz.

## 7. Options + detección de runtime (12-factor)

*Código:* `infrastructure/options/{runtime_environment,db_url,database_options,storage_options,ai_provider_resolver}.py`.

- **Por qué:** eliminar rutas y secretos rígidos; Vercel inyecta variables propias (`POSTGRES_URL`, `BLOB_READ_WRITE_TOKEN`, `VERCEL_URL`).
- **Beneficios:** el mismo artefacto sirve en local, Docker y Vercel; valores seguros por defecto en serverless (`enterprise_rbac`, secretos obligatorios en producción); funciones puras fáciles de probar.
- **Costos:** más variables que documentar (`.env.example`); la resolución con prioridades puede sorprender; algunos valores (proveedor activo) solo se siembran en el primer arranque.

## Resumen de trade-offs

| Patrón | Beneficio principal | Costo principal |
| :--- | :--- | :--- |
| Adapter + Factory | Portabilidad Local ↔ Vercel Blob | Abstracción extra, contrato mínimo |
| Strategy | Motores intercambiables, OCP | Más clases, capacidades ocultas |
| Facade + Builder | API pública pequeña y estable | Fachada que puede crecer |
| Observer | Auditoría desacoplada | Flujo implícito |
| Mediator / CQRS | Cross-cutting uniforme | Más ficheros e indirección |
| Repository + Ports | Cambio de BD sin tocar dominio | Mapeo ORM ↔ entidad |
| Options / runtime | Un artefacto para todo entorno | Más configuración documentada |
