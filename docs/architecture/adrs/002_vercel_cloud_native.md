---
title: 'ADR 002: Despliegue cloud-native en Vercel'
module: architecture
library_id: default
tags: [adr, vercel, serverless, postgres, blob]
description: 'Decisiones para desplegar ContextForge (FastAPI) en Vercel: DB con pooling, Blob y secretos por entorno.'
---

# ADR 002: Despliegue cloud-native en Vercel

## Estado
Aceptado

## Contexto
La app asumía SQLite en disco, archivos locales y `AUTH_MODE=local` (Admin sin login). En Vercel el bundle es de solo lectura, `/tmp` es efímero,
cada invocación puede ser un contenedor nuevo y la URL es pública.

## Decisión
1. **Entrada:** `api/index.py` expone la app ASGI; `vercel.json` reescribe todo a ella; `requirements.txt` queda reducido al runtime (límite de 250 MB).
2. **Base de datos:** `DATABASE_URL` → `POSTGRES_URL` → … se normalizan a `postgresql+asyncpg`; en serverless se usa `NullPool` y `statement_cache_size=0` (pooler/PgBouncer).
3. **Archivos:** `STORAGE_PROVIDER=vercel_blob` (autodetectado con `BLOB_READ_WRITE_TOKEN`) mediante el adaptador `VercelBlobStorageService`.
4. **IA:** `AI_PROVIDER`, `<PROV>_MODEL`, `<PROV>_BASE_URL` y claves solo en servidor; sin clave → `extractive_fallback`.
5. **Seguridad por defecto:** en Vercel `AUTH_MODE=enterprise_rbac`; en producción no arranca con `JWT_SECRET_KEY`/`MASTER_VAULT_KEY` de desarrollo.

## Consecuencias
- (+) Mismo código en local, Docker y Vercel; sin secretos en el cliente.
- (−) El índice FTS5/vectorial vive en `/tmp` y se reconstruye en cada arranque en frío desde los documentos publicados (coste de cold start crece con el corpus).
- (−) Sin `DATABASE_URL` los datos son efímeros (solo demo). Las migraciones usan `create_all` al arrancar; para entornos grandes conviene ejecutar Alembic en CI.
- (−) Los agentes con motores CLI no funcionan en serverless.
