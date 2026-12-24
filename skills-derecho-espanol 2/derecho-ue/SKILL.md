---
name: derecho-ue
description: Consulta reglamentos, directivas y Tratados de la UE en su texto oficial en español, con sus modificaciones y la ley española que los transpone. Úsala al citar o explicar Derecho de la UE, como el RGPD.
---

# Derecho de la Unión Europea

Da acceso al texto en español de los actos de la UE a través del BOE, que reproduce la serie L del Diario Oficial de la Unión Europea (DOUE) y anota qué normas los modifican, derogan o transponen.

## Regla principal

Si la respuesta depende de lo que dice un acto de la UE, **obtén el texto con el script antes de responder** y cítalo literalmente, con el artículo, el acto y el enlace a la fuente. No cites de memoria.

## Herramienta

`python3 <ruta-skill>/scripts/ue.py ...` (Python 3, sin instalar nada)

| Comando | Para qué |
|---|---|
| `articulo <acto> <número>` | Texto de un artículo y avisos de cambios posteriores |
| `considerando <acto> <número>` | Texto de un considerando |
| `info <acto>` | Estado, transposición en España, modificaciones y enlace a EUR-Lex |
| `indice <acto> [--filtro texto]` | Lista de artículos con su título |
| `buscar "<palabras del título>" [--tipo reglamento\|directiva\|decision] [--anyo AAAA]` | Encuentra un acto por su título |
| `alias` | Atajos: TUE, TFUE, CDFUE, RGPD, RIA, ROMAI, BRUSELASIBIS, CLAUSULAS, CONSUMIDORES |

`<acto>` puede ser un alias, una cita (`"Directiva 93/13/CEE"`), un CELEX (`32016R0679`) o un identificador del BOE (`DOUE-L-2016-80807`).

`--parte 2` (en `articulo` e `indice`) sirve para anexos o convenios que tienen su propia numeración de artículos.

## Lo más importante: el texto no está consolidado

El script muestra el acto **tal como se publicó**. Si hay modificaciones posteriores, las avisa y marca las que pueden afectar al artículo.

- Si una modificación afecta al artículo, no lo presentes como vigente. Consulta el acto modificador (su identificador va entre corchetes: `articulo DOUE-L-... <número>`) y remite al enlace de EUR-Lex para la versión consolidada.
- Si la nota dice solo «SE MODIFICA» o «determinados preceptos», sin concretar, avisa de que el artículo podría haber cambiado.
- Un artículo «8 bis» no aparecerá en el texto original: búscalo en el acto que lo añadió.
- La versión consolidada también es solo informativa: el texto auténtico es el del DOUE.

## Cómo razonar con el resultado

- **Reglamento:** se aplica directamente. **Directiva:** obliga al Estado en cuanto al resultado y necesita transposición. No digas que una directiva obliga a un particular sin más: en principio no tiene efecto directo entre particulares.
- **Con una directiva, mira siempre la ley española** que indica `info`. En un caso práctico suele ser la norma aplicable, interpretada conforme a la directiva. Si la skill `boe-legislacion` está disponible, úsala para leerla.
- La lista de transposiciones del BOE puede estar incompleta o señalar leyes hoy derogadas o refundidas. Compruébalo.
- **Fechas:** entrada en vigor y aplicación pueden ser distintas. Mira los últimos artículos.
- **Considerandos:** ayudan a interpretar, pero no crean derechos ni obligaciones.
- **Tratados:** `TUE` y `TFUE` usan la versión consolidada de 2016; `CDFUE`, la publicada en 2010.

## Límites

- No incluye jurisprudencia del TJUE. No cites asuntos de memoria: remite a Curia o EUR-Lex.
- La serie C del DOUE (comunicaciones, propuestas) no está, salvo textos sueltos como los Tratados.
- Que algo no aparezca no prueba que no exista. Di «no localizado en el BOE».
- El buscador es un formulario web del BOE, no una API: si cambia, puede fallar. El BOE limita el ritmo de consultas; el script hace pausas. No lo uses para descargas masivas.
- **Si no conecta:** en claude.ai hay que permitir `boe.es` y `www.boe.es` en Ajustes > Capacidades. No uses el navegador como alternativa.
