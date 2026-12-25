# Control de confidencialidad para Claude Code

> **Aviso importante: la lista de términos es confidencial en sí misma.** Contiene justo lo que no puede salir.
> No se comparte, no se manda por correo, no se sube a un repositorio y no se pega en un chat. Este paquete
> trae solo una lista de ejemplo con datos inventados.

## Qué es

Un programa pequeño que **vigila lo que Claude Code escribe** en las carpetas que tú elijas (por defecto, `entregables/`,
donde se dejan los documentos que se van a enseñar o enviar a otros). Compara el texto con **tu lista de términos
reservados**: un proyecto que no se puede nombrar, un cliente que no ha dado permiso, un importe.

- Si aparece algo de lo que **no puede salir nunca**, **bloquea**: el fichero no se escribe y Claude te dice qué quitar.
- Si aparece algo que **depende del destinatario** (por ejemplo, un importe), **avisa**: el fichero se escribe, pero
  queda señalado.
- Lo que una lista no puede ver (un tema reservado contado sin nombrarlo) lo mira un **agente revisor** de Claude,
  que solo avisa y nunca escribe.

## Qué no es

- **No es una garantía.** Una lista solo detecta lo que le has escrito. Si algo se cuenta con otras palabras, no lo ve.
- **No protege el correo, ni lo que escribes tú a mano en Word o Outlook.** Solo ve lo que se hace con Claude Code.
  En una empresa, para eso están las herramientas de protección de datos del correo y de los documentos *(por ejemplo, Microsoft Purview)*.
- **No sustituye el criterio de una persona.** Antes de enviar algo importante, lo lee quien responde de ello.

## Qué contiene este paquete

| Fichero | Para qué |
|---|---|
| `confidencialidad.py` | El programa |
| `confidencialidad.ejemplo.json` | Ejemplo de lista, con una explicación de cada apartado |
| `agents/revisor-confidencialidad.md` | El agente revisor |
| `agents/confidencialidad-temas.plantilla.md` | Plantilla de los temas reservados que lee el agente |
| `settings.ejemplo.json` | La configuración de los avisos automáticos |
| `pruebas/probar.py` | Comprueba que todo funciona, con datos inventados |
| `.gitignore` | Impide subir tu lista y tu estado |

## Cómo se instala (paso a paso)

Necesitas **Python 3** (en Windows, instalado desde python.org con la opción «Add to PATH» y el lanzador `py`).
Para revisar también Word, Excel, PowerPoint y PDF: `py -m pip install python-docx python-pptx openpyxl pypdf`.

1. **Copia el programa:** `confidencialidad.py` va a una carpeta `_herramientas/` en la raíz de tu proyecto.
2. **Crea tu lista:** copia `confidencialidad.ejemplo.json` a `.claude/confidencialidad.json` (dentro de tu proyecto) y
   edítala (siguiente apartado). Puedes cambiar el sitio con la variable de entorno `CONFIDENCIALIDAD_LISTA`.
3. **Copia el agente:** `agents/revisor-confidencialidad.md` va a `.claude/agents/`.
4. **Escribe tus temas reservados:** copia `agents/confidencialidad-temas.plantilla.md` a
   `.claude/confidencialidad-temas.md` y rellénala. Es tan confidencial como la lista.
5. **Activa los avisos automáticos:** abre `settings.ejemplo.json`, copia el apartado `hooks` a
   `.claude/settings.json` (se comparte con el equipo) o a `.claude/settings.local.json` (solo tu equipo).
   En Mac, cambia `py` por `python3`. Un *hook* es una orden que Claude Code ejecuta solo antes o después de escribir un fichero.
6. **Añade el `.gitignore`:** junta su contenido con el de tu proyecto si usas git.
7. **Prueba que funciona:** `py pruebas/probar.py` (desde la carpeta del paquete) debe terminar con «todas las pruebas pasan».
   Después, en tu proyecto, `py _herramientas/confidencialidad.py barrer` revisa lo que ya hay en las carpetas vigiladas.

Claude Code lee los hooks al arrancar: **cierra y abre la sesión** después de cambiar la configuración.

## Cómo escribir tu lista y quién debería mantenerla

- **La mantiene una sola persona** que sepa qué es reservado y por qué *(quien lleva el negocio o el área; en una empresa,
  con apoyo de tecnología, pero no se decide en solitario desde tecnología)*. Los demás le piden cambios; nadie la copia ni la edita por su cuenta.
- Cada **grupo** es un tema reservado: un nombre corto (`id`), `bloquear` o `avisar`, un **motivo** que se enseña a quien
  escribe, y los **patrones** que lo detectan. Para un nombre basta escribirlo; `\s` significa «un espacio» y `\b`, «límite de palabra».
- Pon en **bloquear** lo que no puede salir nunca; en **avisar**, lo que depende del destinatario.
- Incluye **todas las formas** de nombrar lo mismo: siglas, nombre largo, código interno.
- **Cada cambio se prueba:** `py _herramientas/confidencialidad.py revisar <fichero>`.
- Las excepciones van en `permitidos`, **con motivo y fecha**, y solo las decide quien mantiene la lista.
- Revísala cada cierto tiempo: lo que deja de ser reservado se quita, lo nuevo se añade.

## Qué hacer cuando bloquea

1. Lee el mensaje: dice qué término, en qué frase y por qué.
2. **Quítalo o cuéntalo sin nombrarlo** y pide a Claude que vuelva a escribir el fichero.
3. Si crees que en ese fichero **sí puede ir** (por ejemplo, el documento es para el propio cliente), **no lo saltes**:
   pídele a quien mantiene la lista que lo anote en `permitidos`, con motivo y fecha.
4. Antes de **enviar algo importante**, pide a Claude que lo pase por el agente: `@revisor-confidencialidad`, diciéndole
   la ruta del fichero y **a quién va**.

## Límites

- **Solo protege lo que se hace con Claude Code**, y solo en las carpetas vigiladas.
- Para **correo, Word y archivos fuera de Claude Code**, la protección es otra *(en una empresa, por ejemplo, Microsoft Purview)*. Este control
  es un complemento, no su sustituto.
- No detecta lo reservado contado con otras palabras (para eso está el agente, que tampoco es infalible).
- Si la lista falta o está mal escrita, el programa falla: **mejor que falle a que deje pasar en silencio**. Avisa a quien mantiene la lista.

**Última vez, porque importa: la lista y el fichero de temas reservados no se comparten, no se suben y no se citan en ningún chat.**
