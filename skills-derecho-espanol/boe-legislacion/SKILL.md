---
name: boe-legislacion
description: Consulta legislación española en el BOE a través de su API oficial de datos abiertos — texto vigente de artículos, índices de leyes, historial de versiones, vigencia/derogación y el sumario diario del BOE. Úsala SIEMPRE que el usuario pregunte qué dice un artículo de una ley española, pida citar o comprobar un precepto (Código Civil, Código Penal, Constitución, LEC, Estatuto de los Trabajadores, etc.), quiera saber si una norma sigue vigente o cuándo se modificó, busque una ley por tema, o pregunte qué ha salido hoy en el BOE, aunque no mencione el BOE expresamente.
---

# BOE — legislación consolidada

Esta skill da acceso directo al texto oficial y vigente de la legislación española a través de la API de datos abiertos del BOE (https://www.boe.es/datosabiertos/). El objetivo es que nunca se cite un artículo de memoria: el texto legal cambia, y la memoria del modelo puede estar desfasada o equivocada.

## Regla principal

Cuando la respuesta dependa de lo que dice una norma, **obtén el texto del BOE con el script antes de responder** y cítalo literalmente. Indica siempre:
- la norma y el artículo,
- la fecha de la versión (publicación y entrada en vigor de la redacción vigente),
- el enlace a la fuente que imprime el script.

Si el usuario solo pide una explicación general de un concepto jurídico, no hace falta consultar el BOE; si va a citar o aplicar un precepto concreto, sí.

## Herramienta

Script: `scripts/boe.py` (Python 3, solo librería estándar, no necesita instalar nada). Ejecútalo con la ruta de esta skill, por ejemplo `python3 <ruta-skill>/scripts/boe.py ...`.

| Comando | Para qué |
|---|---|
| `alias` | Lista los atajos de normas frecuentes (CC, CP, CE, LEC, LECRIM, ET, LOPJ, LPAC, LRJSP, LJCA, CCOM, LSC, TRLC, LAU, LOPDGDD). |
| `articulo <norma> <número>` | Texto vigente de un artículo. Acepta `1902`, `14 bis`, `"Artículo 9"`. Añade `--historico` para todas las redacciones. |
| `indice <norma> [--filtro texto]` | Índice de bloques (artículos, disposiciones, preámbulo). Úsalo para disposiciones adicionales/transitorias o cuando `articulo` no encuentre algo. |
| `bloque <norma> <id_bloque>` | Texto de un bloque concreto por su id del índice (p. ej. `a1902`, o el id de una disposición). |
| `info <norma>` | Metadatos: rango, fechas, si está derogada o anulada, estado de consolidación. |
| `buscar "<palabras>" [--en titulo\|texto] [-n 15] [--incluir-derogadas] [--orden asc\|desc]` | Encuentra el identificador de una norma por su título (o por su texto completo con `--en texto`). Por defecto oculta normas con vigencia agotada. |
| `sumario [AAAAMMDD] [--seccion 1]` | Disposiciones publicadas en el BOE de un día (por defecto, hoy). Sección 1 = disposiciones generales. |

`<norma>` puede ser un alias o un identificador BOE (`BOE-A-1889-4763`).

## Flujo de trabajo

1. **¿La norma tiene alias?** Úsalo directamente (`articulo CC 1902`).
2. **Si no**, busca el identificador: `buscar "propiedad horizontal"`. Si salen muchas leyes modificadoras, añade palabras distintivas, prueba `--orden asc` (las más antiguas primero, útil para códigos históricos) o comprueba con `info`.
3. **Pide el artículo** con `articulo`. Si no aparece (disposiciones, anexos, artículos con numeración rara), usa `indice <norma> --filtro "adicional"` y luego `bloque`.
4. **Para preguntas de vigencia o "¿qué decía antes?"**, usa `info` y `articulo ... --historico`.
5. **Responde** citando el texto literal (las notas `[Nota]` explican qué norma modificó el precepto; menciónalas si son relevantes) y añade el enlace de "Fuente".

Comprueba que el título que devuelve el script coincide con la norma que esperabas; si un alias apuntara a otra norma, avisa al usuario y usa `buscar`.

## Si falla la conexión

Si el script dice que no puede conectar con boe.es, el entorno no tiene ese dominio permitido. Díselo al usuario en una frase: en claude.ai debe añadir `boe.es` y `www.boe.es` a los dominios permitidos en Ajustes > Capacidades. Mientras tanto:
- Para normas cortas, se puede leer la página HTML consolidada con la herramienta de lectura web (`https://www.boe.es/buscar/act.php?id=<identificador>`). Con códigos largos (Código Civil, Código Penal, LEC) esa lectura se trunca y no llega a los artículos altos.
- No uses el navegador (Chrome) para esto: gasta muchos más créditos que la API.
- Si no hay forma de obtener el texto oficial, dilo claramente y no cites el artículo de memoria como si fuera literal.

## Límites

- La colección consolidada cubre sobre todo legislación estatal y parte de la autonómica; las normas muy recientes pueden tardar en consolidarse (en ese caso, mira el `sumario` del día de publicación).
- La versión consolidada tiene valor informativo; la única con valor jurídico es la publicada en el diario oficial. Menciónalo si el usuario necesita el texto para un escrito formal.
- La reutilización de los datos implica aceptar las condiciones de reutilización del BOE (cita la fuente).
