# Prompt de los hooks · Claude Code

Para que las reglas que más se olvidan las haga cumplir Claude Code: regenerar las vistas, avisar de cambios sin anotar, no editar a mano lo generado y no perder datos al escribir. **Se pega después del prompt de crecimiento (03)**, que es el que crea las vistas.

```
Quiero que las reglas que más se olvidan las haga cumplir Claude Code, no mi memoria.

Crea en _herramientas/ tres scripts en Python para los hooks y una utilidad:

1. cierre_sesion.py, que se ejecuta al terminar cada respuesta y:
   - regenera las vistas si hay documentos más nuevos que _catalogo.md;
   - avisa si se han tocado documentos después de la última entrada de log.md;
   - busca patrones de contraseñas, claves o tokens en lo recién escrito;
   - comprueba que no quede ningún .md vacío;
   - si existe bitacora.md, avisa cuando hoy se han tocado documentos y no tiene entrada de hoy.
   Que solo hable cuando haya algo que decir, devolviendo un JSON con "systemMessage".

2. proteger_vistas.py, que DENIEGA editar a mano cualquiera de las vistas generadas
   (_catalogo.md, _pendientes.md, _calendario.md, _calendario-anual.md, _cruces.md, _entidades.md)
   y explica por qué: se corrige el documento de origen y se regenera.

3. vigilar_tamanos.py, que se ejecuta después de cada acción que escribe y compara el tamaño de
   todos los .md y de los JSON de _data/ con la foto anterior (guárdala en un archivo aparte, dentro
   de la carpeta). Si alguno se ha vaciado, ha encogido a menos de la mitad o ha desaparecido, avisa
   en ese mismo momento, con el nombre del archivo, devolviendo un "systemMessage". Si avisa, hay
   que parar y restaurar antes de seguir.

4. seguro.py, una utilidad que NO es un hook. Ningún script escribe un documento con open(ruta, "w"):
   eso vacía el archivo en el instante de abrirlo, y si después falla la lectura, se queda a cero.
   seguro.py ofrece tres funciones: reemplazar un texto, insertar tras una línea y escribir un archivo
   entero. Las tres LEEN antes, escriben de golpe en un archivo temporal y lo cambian por el
   original, y se NIEGAN a vaciar un archivo o a dejarlo en menos de la mitad. Los cambios en bloque
   se hacen con ella; los sueltos, con la herramienta de edición.

Engancha los tres hooks en .claude/settings.local.json: el primero en el evento Stop, el segundo en
PreToolUse con matcher "Write|Edit" y el tercero en PostToolUse con matcher
"Bash|PowerShell|Write|Edit". Llama a los scripts con "py" y no con "python": en Windows, "python"
puede ser el acceso directo de la Microsoft Store, que no ejecuta nada y falla sin decir nada (en
macOS y Linux, "python3"). Deja escrito en las convenciones qué hace cada uno y que los hooks hacen
cumplir las reglas, pero no las sustituyen. Después, comprueba con /hooks que están dados de alta y
haz una prueba real: con un archivo .md de prueba, vacíalo a propósito y confirma que el aviso
sale; luego bórralo.
```

## Si trabajas desde más de un equipo o tienes tareas programadas

Dos hooks más: un candado para que no haya dos sesiones abiertas a la vez sobre la carpeta y un vigía para las tareas programadas.

```
Quiero que Claude Code me avise si hay otra sesión abierta sobre esta carpeta y si alguna tarea
programada no ha corrido.

1. candado.py, con tres órdenes:
   - arrancar (hook SessionStart): si en .claude/sesion-abierta.json hay otra sesión con señal de
     hace menos de 8 horas, avisa con su equipo y su hora; si la señal es más vieja, avisa de que
     quedó abandonada. Después escribe la suya: equipo, identificador de sesión (llega en el JSON de
     entrada del hook), hora de inicio y hora de la última señal.
   - latido (hook Stop): refresca la hora de la última señal si el candado es suyo; si otra sesión
     lo ha cogido, avisa.
   - cerrar (hook SessionEnd): borra el candado si es suyo.
   Que avise y no bloquee: un JSON con "systemMessage" para mí y, al arrancar, "additionalContext"
   para que me lo digas antes de nada. El fichero se escribe en un temporal y se cambia de golpe.

2. latido.py, con tres órdenes: "inicio <proceso>" y "fin <proceso> [ok|error]" añaden una línea a
   _data/latidos.jsonl (solo se añade, nunca se reescribe); "vigia" lee _data/procesos.json, el
   catálogo de lo que debe correr (frecuencia, margen, tope de duración, dónde y quién responde), y
   dice qué está atrasado, qué empezó y no terminó dentro de su tope y qué terminó con error. Que
   "candado.py arrancar" llame al vigía y añada a su aviso solo lo que falla.

Haz que el script que regenera las vistas deje su latido, y añade a la instrucción de cada tarea
programada que empiece con "py _herramientas/latido.py inicio <proceso>" y acabe con
"py _herramientas/latido.py fin <proceso> ok". Engancha los hooks nuevos en
.claude/settings.local.json con "py"; si no te dejan cambiar tu propia configuración, dame el bloque
y lo pego yo. Explica en las convenciones qué hace cada uno, y pruébalo: abre una segunda sesión y
comprueba que el aviso sale.
```
