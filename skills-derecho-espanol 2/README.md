# Skills de Derecho español para Claude

Seis skills para trabajar con Derecho español y de la UE en Claude: consultar la ley en su fuente oficial, redactar escritos, comprobar sus citas, resumir textos jurídicos y poner a prueba una posición antes de que lo haga la otra parte.

| Skill | Qué hace | Para qué sirve |
|---|---|---|
| [`boe-legislacion`](boe-legislacion/) | Consulta la API de datos abiertos del BOE | Texto vigente de un artículo, redacciones anteriores, vigencia de una norma y sumario del día |
| [`derecho-ue`](derecho-ue/) | Consulta los actos de la UE que reproduce el BOE | Reglamentos, directivas y Tratados en español, con sus modificaciones y la ley española que los transpone |
| [`verificador-citas`](verificador-citas/) | Contrasta con el BOE las citas de un trabajo o escrito | Detectar artículos que no existen, normas derogadas y citas que no dicen lo que se les atribuye |
| [`equipo-juridico`](equipo-juridico/) | Redacta escritos con tres agentes: Intern, Associate y Senior | Demandas, recursos, contratos y otros escritos, con una lista de lo que no se ha podido corroborar |
| [`resumen-juridico`](resumen-juridico/) | Resume sin relleno y en lenguaje llano | Sentencias, leyes, contratos y apuntes, sin perder plazos, cifras ni excepciones |
| [`louis-litt`](louis-litt/) | Actúa como el abogado contrario | Anticipar los argumentos de la otra parte y ensayar una vista o un moot |

## Por qué

Los modelos de lenguaje pueden inventar el contenido de un artículo o citar una redacción antigua. En Derecho, una cita falsa es peor que no citar nada. `boe-legislacion` y `derecho-ue` indican a Claude que localice primero el texto oficial y que dé siempre el enlace a la fuente. `verificador-citas` hace lo mismo con un texto ya escrito.

Las otras dos siguen la misma idea: `resumen-juridico` no puede completar huecos de memoria y `louis-litt` no puede inventar artículos ni sentencias para atacar mejor.

## Ejemplos

### `boe-legislacion`

Pregunta a Claude: *«¿Qué dice el artículo 1902 del Código Civil?»*. La skill ejecuta:

```
$ python3 boe-legislacion/scripts/boe.py articulo CC 1902

Art 1902  —  BOE-A-1889-4763  [bloque art1902]

--- Versión publicada 25/07/1889, vigente desde 16/08/1889 (norma: BOE-A-1889-4763) ---
Artículo 1902.
El que por acción u omisión causa daño a otro, interviniendo culpa o negligencia, está obligado a reparar el daño causado.

Fuente: https://www.boe.es/buscar/act.php?id=BOE-A-1889-4763#art1902
```

Otras preguntas que puedes hacerle:

- «¿Ha cambiado el artículo 9 de la LAU? Enséñame las redacciones anteriores.»
- «¿Sigue vigente la Ley de Propiedad Horizontal?»
- «¿Qué disposiciones generales ha publicado hoy el BOE?»

### `derecho-ue`

- «¿Qué dice el artículo 17 del RGPD?»
- «¿Qué ley española transpone la Directiva 93/13/CEE?»
- «¿Ha cambiado el artículo 10 de la Directiva (UE) 2019/771?»

### `verificador-citas`

Adjunta un Word, un PDF o un texto y pide: *«Comprueba las citas de este trabajo»*. El script pone cada afirmación junto al texto oficial:

```
=== 2. art. 1968.2 CC -> EXISTE
EL TRABAJO DICE: La acción prescribe a los tres años conforme al art. 1968.2 CC.
TEXTO OFICIAL (vigente desde 16/08/1889, de 1 redacción(es)):
Artículo 1968.
Prescriben por el transcurso de un año:
[...]
```

El artículo existe, pero el plazo es de un año. Esa comparación la hace Claude; el script solo localiza el texto.

### `equipo-juridico`

- «Usa el equipo jurídico: redacta la demanda de este caso. Defiendo al arrendatario y pido la devolución de la fianza.»

Trabajan en cadena:

1. **Intern** ordena los hechos y las pruebas y busca las normas en la fuente oficial.
2. **Associate** redacta solo con ese expediente y deja los huecos a la vista.
3. **Senior** vuelve a comprobar las fuentes, corrige el escrito y avisa de lo que debe verificar el usuario.

Funciona mejor junto a `boe-legislacion`, `derecho-ue` y `verificador-citas`.

### `resumen-juridico`

- «Resume esta sentencia.»
- «Explícame este contrato de alquiler como si no supiera nada de Derecho.»

### `louis-litt`

- «Louis, defiendo al inquilino y pido que le devuelvan la fianza. Destroza mi posición.»
- «Simula la vista: hazme las preguntas del abogado contrario, de una en una.»

Devuelve los ataques ordenados por peligro, la mejor respuesta a cada uno y lo que falta para sostenerla.

## Instalación

**En la app de Claude:** comprime en un zip la carpeta de la skill que quieras y súbela en el apartado de skills de los ajustes. Para `boe-legislacion`, `derecho-ue` y `verificador-citas`, permite también el acceso a `boe.es` y `www.boe.es` en los ajustes de red.

**En Claude Code:** copia las carpetas en `~/.claude/skills/`.

**Sin Claude:** los scripts funcionan solo con Python 3. Para leer PDF, `verificador-citas` necesita además `pypdf` (`pip install pypdf`) o `pdftotext`.

## Límites

- El texto consolidado del BOE es informativo. Solo tiene valor jurídico el publicado en el diario oficial.
- Las normas muy recientes pueden tardar en aparecer consolidadas.
- `derecho-ue` muestra los actos tal como se publicaron en el Diario Oficial de la UE, sin consolidar. Avisa de las modificaciones que anota el BOE y enlaza a EUR-Lex.
- `verificador-citas` no comprueba jurisprudencia: solo la lista para revisarla a mano. Puede pasar por alto citas escritas de forma poco habitual.
- La búsqueda de actos de la UE usa el formulario web del BOE y puede dejar de funcionar si cambia. No está pensada para descargas masivas.
- Este repositorio no contiene textos legales descargados. Su reutilización se rige por las condiciones del BOE.
- `equipo-juridico` entrega un borrador de trabajo. Debe revisarlo y, si se presenta, firmarlo quien corresponda según la ley. Sin acceso a una fuente oficial, la jurisprudencia queda marcada como pendiente de verificar.
- `equipo-juridico`, `resumen-juridico` y `louis-litt` son instrucciones para Claude, sin código. Pueden equivocarse: contrasta el resultado con el texto original.
- No subas datos identificativos de casos reales.
- Son herramientas de estudio, no asesoramiento jurídico.

Proyecto independiente, sin relación con el BOE, con la Unión Europea, con Anthropic ni con la serie *Suits*, de la que `louis-litt` toma el nombre.

## Autor

Cris Caviedes, estudiante de Derecho en la Universidad Carlos III de Madrid. Las skills están hechas con ayuda de IA (Claude).

## Licencia

[MIT](LICENSE)
