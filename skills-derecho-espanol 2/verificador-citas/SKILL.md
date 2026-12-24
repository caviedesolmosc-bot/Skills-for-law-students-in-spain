---
name: verificador-citas
description: Comprueba en el BOE los artículos y leyes citados en un trabajo o escrito, si existen, si siguen vigentes y si dicen lo que se afirma. Úsala al revisar citas legales o antes de entregar un texto jurídico.
---

# Verificador de citas legales

Revisa las citas de un texto jurídico contra la fuente oficial. Sirve para cazar artículos inventados, normas derogadas y, sobre todo, citas que existen pero no dicen lo que el texto les atribuye.

## Cómo se hace

1. **Pasa el texto por el script.** Si está pegado en el chat, guárdalo antes en un `.txt`, sin cambiar nada.

   `python3 <ruta-skill>/scripts/verificar.py <archivo>` (acepta `.docx`, `.pdf`, `.txt` y `.md`)

   - `--solo-extraer`: lista las citas sin consultar el BOE. Úsalo primero si el texto es largo.
   - `--fecha AAAA-MM-DD`: usa la redacción vigente ese día. Hace falta cuando los hechos son antiguos. Solo sirve para normas españolas.
   - `--max-chars 0`: muestra los artículos enteros. Úsalo si el pasaje que necesitas sale cortado.

2. **Lee el texto original por tu cuenta** y busca citas que el script no haya recogido (formas raras, normas sin abreviatura conocida). Compruébalas también o señálalas como no comprobadas.

3. **Compara tú cada par.** El script solo dice si el artículo existe. Lee «EL TRABAJO DICE» junto a «TEXTO OFICIAL» y fíjate en:
   - plazos, cifras, edades y porcentajes;
   - apartado o letra citados;
   - «puede» frente a «debe», y excepciones omitidas;
   - quién tiene el derecho o la obligación;
   - si las comillas reproducen el texto literal.

4. **Resuelve lo dudoso** antes de darlo por malo:
   - *Norma sin identificar* o *deducida por el contexto*: mira a qué norma se refiere el párrafo. Si no está claro, dilo.
   - *Artículo no encontrado* en una norma de la UE con modificaciones: puede haberse añadido después. No lo llames inventado.
   - *Norma no encontrada*: el BOE no consolida todas las normas. Di «no localizada», no «falsa».
   - *Sin comprobar*: fallo de conexión. No dice nada sobre la cita.
   - *Norma derogada*: puede ser correcto citarla si se habla de hechos antiguos o de su historia.
   - *Cita un intervalo* («arts. 1101 a 1107»): solo se han comprobado los extremos.

## Veredictos

| Veredicto | Cuándo |
|---|---|
| Correcta | Existe, está vigente y dice lo que se afirma |
| Imprecisa | La idea es correcta, pero falla el apartado, falta una excepción o el matiz cambia algo |
| No dice eso | El artículo existe, pero contradice la afirmación o trata de otra cosa |
| Derogada | La norma o el artículo ya no está en vigor |
| No localizada | No aparece en la fuente oficial |
| Por verificar | Jurisprudencia, fallos de conexión y citas ambiguas |

## Respuesta

Empieza por el recuento: cuántas citas hay, cuántas son correctas y cuántas necesitan cambios. Después, solo los problemas, del más grave al más leve:

> **Art. 1968.2 CC** · No dice eso
> - **Tu texto:** «prescribe a los tres años».
> - **El artículo:** un año, desde que lo supo el agraviado.
> - **Arreglo:** cambia «tres años» por «un año».
> - [Fuente](enlace que imprime el script)

Termina con las citas correctas en una sola línea y con la lista de lo que queda por verificar a mano.

No reescribas el trabajo: indica qué cambiar y dónde. Modifica el archivo solo si el usuario lo pide.

## Reglas

- **Nada de memoria.** No des por buena ni por mala una cita sin el texto oficial delante.
- **Jurisprudencia:** el script la lista, pero no la comprueba. No confirmes de memoria que una sentencia existe ni lo que dice. Indica que se busque en el CENDOJ, en HUDOC (TEDH) o en Curia (TJUE).
- **Normas de la UE:** se comparan con el texto publicado en el DOUE, que no está consolidado. Si hay modificaciones, avísalo.
- **Versión:** el BOE consolidado es informativo. Si el texto trata hechos pasados, pregunta o deduce la fecha y usa `--fecha`.
- **Si no conecta:** en claude.ai hay que permitir `boe.es` y `www.boe.es` en Ajustes > Capacidades. No uses el navegador como alternativa.
- «Existe» no es «correcta». No presentes un trabajo como verificado si quedan citas por comprobar.
