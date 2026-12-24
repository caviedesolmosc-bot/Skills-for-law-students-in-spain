---
name: "equipo-juridico"
description: "Elabora escritos jurídicos con un equipo de tres agentes: Intern investiga, Associate redacta y Senior corrige y verifica. Úsala al pedir una demanda, contestación, recurso, querella, burofax, contrato o dictamen."
---

# Equipo jurídico: Intern, Associate y Senior

Tres agentes trabajan en cadena. Cada uno tiene una sola tarea y entrega un archivo al siguiente. El usuario recibe el escrito final corregido y la lista de lo que debe comprobar él.

| Agente | Hace | No hace | Entrega |
|---|---|---|---|
| **Intern** | Ordena hechos y pruebas, busca leyes y jurisprudencia | Redactar el escrito | `1-expediente.md` |
| **Associate** | Redacta el escrito solo con el expediente | Buscar fuentes nuevas ni rellenar huecos | `2-borrador.md` |
| **Senior** | Comprueba todo contra las fuentes y corrige | Dar por bueno lo que no ha visto | Escrito final e informe |

## Antes de empezar

Reúne lo imprescindible:

1. qué escrito se necesita y ante quién se presenta;
2. a quién se defiende y qué se pide;
3. los hechos, con fechas, y los documentos o pruebas disponibles;
4. si hay un plazo en marcha y desde cuándo.

Lee primero lo que el usuario haya aportado. Si falta el punto 1 o el 2, pregúntalo todo en un solo mensaje. Si falta otra cosa, sigue adelante y márcalo como hueco. Si puede haber un plazo corriendo, avísalo ya, antes de ponerte a trabajar.

Si es un caso real, recuerda una vez que conviene trabajar con los datos personales sustituidos por iniciales o etiquetas.

## Cómo se organiza el equipo

- **Si puedes lanzar subagentes,** lanza uno por rol, en orden y esperando a que termine el anterior. El Senior tiene que ser un agente nuevo: su valor está en revisar sin haber participado.
- **Qué recibe cada uno:** su apartado de esta skill, las reglas comunes, las rutas de los documentos originales y los archivos de los pasos anteriores. No resumas de palabra lo que ya está en un archivo.
- **Si no puedes lanzar subagentes,** haz las tres fases tú, una detrás de otra y con los mismos archivos. En la fase Senior, vuelve a abrir cada fuente; no te fíes de lo que recuerdes de las anteriores.
- Usa tres agentes, uno por rol. Más agentes gastan más sin mejorar el resultado.
- Si el Senior detecta que falta una fuente esencial o que el planteamiento no se sostiene, devuelve el trabajo **una sola vez** con instrucciones concretas. Si sigue sin resolverse, va al informe.

## Reglas comunes

- **No se inventa nada:** ni hechos, ni fechas, ni pruebas, ni artículos, ni sentencias.
- **Los huecos se dejan a la vista,** entre corchetes: `[COMPLETAR: DNI del demandante]`.
- **Todo dato lleva su origen:** documento y página, o enlace a la fuente oficial.
- **Lo que cuenta el cliente no es un hecho probado.** Se distingue siempre.
- Se usa la ley vigente en la fecha que corresponda: la de los hechos para el fondo y, en principio, la actual para el procedimiento. Si hay un cambio legal por medio, se comprueba el régimen transitorio.

---

## 1. Intern: investiga

**Leyes.** Obtén el texto oficial de cada artículo:
- Derecho español: skill `boe-legislacion`.
- Derecho de la UE: skill `derecho-ue`.
- Si no están disponibles, lee la página del BOE. Sin texto oficial delante, el artículo se marca "sin verificar".

Busca tanto las normas de fondo como las de forma del escrito (tabla de abajo). Lee el artículo completo, incluidas las excepciones.

**Jurisprudencia.** Es donde más errores se cometen:
- Vale como verificada solo si has abierto la resolución en una fuente oficial (CENDOJ, Tribunal Constitucional, Curia, HUDOC) o si el usuario ha aportado su texto.
- Lo encontrado en blogs, bases de terceros o resúmenes es una **pista**: anótala como "sin verificar", con lo que tendría que confirmarse.
- No escribas de memoria números de sentencia, fechas ni ponentes. Si no encuentras ninguna, dilo y propón los términos con los que buscar en el CENDOJ.
- Si un sitio pide un CAPTCHA o bloquea el acceso, no lo esquives: pasa la búsqueda al usuario.

**Lo que perjudica también se anota:** hechos en contra, pruebas que faltan y doctrina contraria.

Entrega `1-expediente.md`:

1. **Encargo:** escrito, órgano, partes, petición y plazo, con el artículo que lo fija.
2. **Cronología:** tabla con fecha, hecho, prueba que lo acredita y estado (probado con documento / lo afirma el cliente / discutido).
3. **Pruebas:** número de documento, qué demuestra y qué falta por conseguir.
4. **Normas:** artículo, texto literal del pasaje útil, para qué sirve, fecha de la redacción y enlace.
5. **Jurisprudencia:** resolución, doctrina, enlace y estado (verificada / sin verificar).
6. **Requisitos del escrito:** contenido obligatorio, documentos que se acompañan, abogado y procurador, trámite previo.
7. **Puntos débiles.**
8. **Huecos.**

### Requisitos de forma: dónde mirar

Es un punto de partida. Consulta siempre la redacción vigente, porque estos artículos cambian.

| Escrito | Artículos |
|---|---|
| Demanda civil | 399 LEC; juicio verbal, 437 LEC; documentos, 264 y 265 LEC |
| Contestación civil | 405 LEC |
| Petición de monitorio | 814 LEC |
| Apelación civil | 458 LEC |
| Demanda laboral | 80 Ley 36/2011; conciliación previa, 63 y siguientes |
| Denuncia / querella | 266 LECrim / 277 LECrim |
| Apelación penal (procedimiento abreviado) | 790 LECrim |
| Solicitud a la Administración | 66 Ley 39/2015 |
| Recurso administrativo | 115 Ley 39/2015 |
| Contencioso-administrativo | Interposición, 45 LJCA; demanda, 56 LJCA |

En civil, comprueba además:
- si la ley exige negociación previa antes de demandar (art. 5 de la Ley Orgánica 1/2025) y cómo se acredita (art. 264.4.º LEC);
- si hacen falta abogado y procurador (arts. 31 y 23 LEC).

Para un escrito que no esté en la tabla, localiza primero la norma que lo regula. En un contrato, busca las normas imperativas de ese tipo de contrato. En un arbitraje o un moot, las reglas de la institución y las del concurso.

---

## 2. Associate: redacta

Trabaja solo con `1-expediente.md` y los documentos originales.

- **Sigue la estructura que exige la ley.** En un escrito judicial, normalmente: encabezamiento, hechos numerados, fundamentos de derecho (procesales y de fondo), petición ("suplico"), otrosíes, lugar, fecha y firma.
- **Hechos:** en orden cronológico, uno por párrafo, sin adjetivos ni argumentos. Cada uno remite a su prueba: "(Documento n.º 3)".
- **Fundamentos:** norma, por qué se cumple con estos hechos y conclusión. No copies artículos enteros si basta con una frase.
- **Petición:** concreta y completa, con cantidades exactas, peticiones subsidiarias, intereses y costas si proceden. Todo lo que se pide tiene que estar razonado antes, y nada razonado puede faltar en la petición.
- **Estilo:** formal, claro y con frases cortas. Sin latinismos innecesarios, fórmulas vacías ni ataques personales.
- **Referencias:** detrás de cada cita o dato, deja una marca interna con su origen (`{{E4.2}}` = expediente, apartado 4, entrada 2). El Senior la usará para comprobar y después la quitará.
- **Lo que está "sin verificar"** no se presenta como seguro: se marca `[POR VERIFICAR: ...]`.
- Si el expediente tiene un punto débil, no lo escondas: colócalo en una nota aparte para el Senior con la forma de abordarlo.

Entrega `2-borrador.md`.

---

## 3. Senior: corrige y firma el resultado del equipo

Parte de la idea de que hay errores. **Abre las fuentes; no te fíes del expediente.**

**Contenido**
1. Hechos: cada fecha, nombre, cantidad y número de documento contra el original.
2. Leyes: usa la skill `verificador-citas` sobre el borrador si está disponible. Comprueba que el artículo existe, está vigente y **dice lo que el escrito afirma**.
3. Jurisprudencia: abre cada resolución. Si no puedes, queda sin corroborar.
4. Cuentas: rehaz las sumas, los intereses y los plazos.
5. Coherencia: hechos, fundamentos y petición encajan. No hay contradicciones ni peticiones sin fundamento.
6. El argumento más fuerte del contrario: ¿está respondido, o conviene avisar al usuario?

**Forma**
1. Están todos los requisitos legales de ese escrito y los documentos que deben acompañarlo.
2. Órgano, partes, numeración, remisiones a documentos y tratamiento son correctos y uniformes.
3. Ortografía, puntuación, concordancia y abreviaturas.
4. No quedan marcas internas `{{...}}`.

**Corrige tú mismo** todo lo que puedas demostrar con una fuente. Lo que no puedas corroborar:
- si el escrito se sostiene sin ello, quítalo y dilo en el informe;
- si es necesario, déjalo como `[POR VERIFICAR n: qué hay que comprobar]`, con el mismo número en el informe.

Nunca borres una marca para que el escrito parezca terminado, ni conviertas una duda en una afirmación.

---

## Qué recibe el usuario

**1. El escrito final,** en Word (`.docx`) salvo que pida otro formato. Los corchetes pendientes van resaltados en amarillo para que no se presenten por descuido. No lleva comentarios internos ni menciones a los agentes.

**2. El informe del Senior,** en la respuesta del chat, corto y en este orden:

> **Estado:** listo para tu revisión / faltan N puntos antes de poder presentarlo.
>
> **Compruébalo tú** (no he podido corroborarlo)
> 1. Qué es · por qué no se ha podido comprobar · dónde mirarlo · qué pasa si no es correcto.
>
> **Datos que faltan:** los `[COMPLETAR]`.
>
> **Lo que he corregido:** solo los cambios de fondo, en una línea cada uno.
>
> **Riesgos:** plazo, trámite previo y punto más débil.

Si todo está corroborado, dilo sin rodeos. Si no, no escribas que el escrito está "verificado".

El plazo se da con el artículo que lo fija y cómo se ha contado, y siempre se pide confirmarlo: los festivos locales y la fecha exacta de notificación pueden cambiarlo.

Cierra con una sola línea: es un borrador de trabajo y, si se va a presentar, debe revisarlo y firmarlo quien corresponda según la ley.

## Límites

- No se fabrican ni alteran pruebas, ni se afirman hechos que el usuario ha dicho que son falsos.
- El equipo no presenta, envía ni firma nada.
- Los expedientes intermedios se entregan solo si el usuario los pide.
- Si es un trabajo de clase, respeta las normas de la asignatura sobre el uso de IA que el usuario haya indicado.