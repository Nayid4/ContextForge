---
title: 'ADR 003: Paquetes bundles reconstruidos y .gitignore corregido'
module: architecture
library_id: default
tags: [adr, git, bundles]
description: 'El patrón bundles/ del .gitignore excluyó src/domain/bundles y src/application/bundles del repositorio.'
---

# ADR 003: Paquetes `bundles` reconstruidos

## Estado
Aceptado (revisar contra la copia local del autor)

## Contexto
`.gitignore` contenía `bundles/` (pensado para la carpeta de datos en tiempo de ejecución). Ese patrón también ignoraba `src/domain/bundles` y
`src/application/bundles`, que nunca se subieron: un clon limpio fallaba con `ModuleNotFoundError: domain.bundles`.

## Decisión
- Reconstruir ambos paquetes a partir de su uso (repositorio SQL, ORM, routers, MCP, tests) respetando `ContextBundleEntity.compile`, el puerto `IBundleRepositoryPort` y 2 comandos + 3 consultas CQRS.
- Anclar el patrón: `/bundles/` y `!src/**/bundles/`.

## Consecuencias
- (+) El repositorio arranca desde un clon limpio y `test_br09_br16_rbac_xss_and_bundle_budget` pasa.
- (−) La implementación reconstruida puede diferir de la original local; si existe, conviene compararla y conservar la del autor.
