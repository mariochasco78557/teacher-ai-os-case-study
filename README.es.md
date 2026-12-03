<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img alt="Teacher AI OS: agentes, APIs de Google y aprobación humana para el trabajo de un docente fuera del aula" src="docs/assets/banner-light.svg" width="100%">
</picture>

**Un sistema de IA que construí alrededor de mi propio trabajo de docente y que uso cada día. Este repo es el caso de estudio y el índice del código que publico a partir de él.**

[![CI][ci-badge]][ci-url]
[![License: MIT][license-badge]](LICENSE)
[![Python][py-badge]](demo/)
[![Data: fictional only][data-badge]](DATA_PROTECTION.md)
[![Changelog][changelog-badge]](CHANGELOG.md)

[English version](README.md) · [Repositorios](#repositorios-de-esta-serie) · [Arquitectura](#arquitectura) · [Protección de datos](DATA_PROTECTION.md) · [Seguridad](SECURITY.md) · [Demo](demo/)

</div>

## Lo esencial

1. Soy profesor de Tecnología en un instituto público de secundaria en Navarra (España). Desde septiembre de 2026 uso un sistema de IA para el trabajo que rodea a las clases: correo, plazos, datos de evaluación y materiales.
2. La regla de todas las piezas es que el modelo propone, y el código y yo decidimos. Cada escritura externa pasa comprobaciones en código, y las que importan esperan a mi aprobación en Telegram.
3. Las notas son aritmética, así que en ese camino no hay modelo. Donde un modelo sí lee texto, mi objetivo es que nunca sepa quién es nadie, y esa es la capa que estoy implantando ahora.
4. El código real toca datos del centro, así que sigue siendo privado. Lo que publico son reescrituras limpias de cada patrón con datos ficticios, en la tabla de abajo.

## Repositorios de esta serie

| Repositorio | Qué demuestra | Ejemplo clave |
|---|---|---|
| [`llm-pii-pseudonymizer`](https://github.com/mariochasco78557/llm-pii-pseudonymizer) | Una capa local que cambia nombres y otros datos personales por códigos estables antes de cualquier llamada al modelo y los repone solo en mi equipo | Seudonimización antes de cualquier llamada al modelo, con códigos estables y reposición local |
| [`telegram-agent-human-approval`](https://github.com/mariochasco78557/telegram-agent-human-approval) | Un agente de Telegram con un solo dueño, donde el modelo puede leer, pero cada cambio se convierte en una tarjeta que yo apruebo y que se ejecuta una sola vez | Un modelo que lee, mientras cada cambio espera una aprobación humana y se ejecuta una vez |
| [`classroom-grading-pipeline`](https://github.com/mariochasco78557/classroom-grading-pipeline) | Google Classroom leído con un transporte que solo permite GET, reglas de calificación en un fichero de configuración y hojas de cálculo, sin modelo en el camino | Acceso de solo lectura a Classroom, reglas de calificación en configuración y sin modelo en el camino |
| [`demo/`](demo/) | Materiales como código: Markdown con cabecera YAML que se convierte en PDF y DOCX, con sus propios tests | En este repo |

Repos públicos que ya he publicado y que encajan aquí:

| Repositorio | Qué es |
|---|---|
| [`claude-code-toolkit`](https://github.com/mariochasco78557/claude-code-toolkit) | Hooks de Claude Code, subagentes por niveles de modelo, skills que guardan un punto de control de la sesión y un enrutador de conocimiento que se ejecuta en cada prompt |
| [`agent-observability-posthog-template`](https://github.com/mariochasco78557/agent-observability-posthog-template) | Lleva las trazas de pipelines con `claude -p` sin interfaz a la analítica y el registro de errores de PostHog, para que los agentes consulten sus propias ejecuciones |
| [`ai-tutor-secretary-template`](https://github.com/mariochasco78557/ai-tutor-secretary-template) | Plantilla de aplicación de secretaría para docentes (Next.js, Prisma, Zod), con importaciones validadas e informes en borrador detrás de una comprobación de privacidad que falla cerrada, con datos sintéticos |
| [`transcription-stack-template`](https://github.com/mariochasco78557/transcription-stack-template) | Transcripción de reuniones en tu propio servidor con faster-whisper y separación de hablantes, resúmenes hechos por un modelo, y una cola en SQLite que entrega en Drive o Telegram |

## El problema

Alrededor de las clases hay correos de familias y compañeros, plazos de la administración educativa, diarios de clase, notas en Google Classroom y materiales para cada sesión. Tres cosas lo hacían más difícil que un proyecto de automatización normal:

1. Los datos son de menores. Nombres y notas no pueden acabar en un prompt ni en una carpeta compartida por accidente.
2. Mis compañeros dependen del resultado. Quien me sustituye necesita el material la mañana que toca, y una nota mal puesta llega a una familia.
3. Soy el único usuario y el único operador, así que el sistema tiene que avisarme cuando algo se rompe.

## Arquitectura

```mermaid
flowchart LR
  me(["Yo: Telegram y portátil"])
  cc["Mac con FileVault: Claude Code, orquestador y subagentes"]
  subgraph srv["Servidor Linux, unidades systemd de usuario"]
    bot["Bot de Telegram (Node)"]
    asr["Whisper local para audios"]
    timers["Timers: correo a tareas, plazos, parte de la mañana"]
    pii["Seudonimización antes de cada llamada al modelo (en implantación)"]
    agent["claude -p con perfil de herramientas cerrado"]
    mcpr["Servidor MCP propio: solo lectura"]
    mcpa["Servidor MCP propio: acciones, sin credenciales"]
  end
  llm[("Modelos de Anthropic")]
  google["APIs de Google: Classroom, Drive, Docs, Sheets, Gmail, Calendar"]
  clickup["API de ClickUp"]
  cc -- "código, tests y despliegues" --> srv
  me <--> bot
  bot --> asr
  bot --> pii
  timers --> pii
  pii -- "códigos en vez de nombres" --> agent
  agent --> llm
  agent --> mcpr
  agent --> mcpa
  mcpa -- "socket Unix, token válido para un turno" --> bot
  bot -- "tarjeta de aprobación" --> me
  bot -- "escrituras en lista blanca tras aprobar" --> google
  mcpr -- "solo GET" --> google
  timers --> google
  timers --> clickup
```

Construyo en el Mac con Claude Code. Los servicios corren en un servidor Linux como unidades systemd de usuario con límites de CPU y memoria, y cada unidad tiene una alerta `OnFailure` que me manda «Falló X» por Telegram. Los tokens están en ficheros que solo puede leer mi usuario, fuera de Drive. Los datos con nombres de alumnos están en un directorio privado fuera de Drive, y el código comprueba el destino antes de cualquier escritura que lleve un nombre.

## Qué construí

**1. Asistente de Telegram.** En uso diario desde finales de septiembre de 2026.
Escribo o mando un audio, que faster-whisper transcribe en el servidor. El bot llama a `claude -p` con un perfil cerrado: herramientas de lectura y mis dos servidores MCP, sin Bash, Edit ni Write. Si alguien amplía esa lista de herramientas, una comprobación en código para la llamada. El servidor de lectura solo hace peticiones GET. El servidor de acciones no tiene ninguna credencial. Reenvía cada petición por un socket Unix al bot, con un token válido solo para ese turno, y el bot la convierte en una tarjeta:

```
Propuesta: Grupo B, memoria de diseño para el 12 dic.
¿Creo la tarea y el evento del calendario?
[Aprobar] [Editar] [Descartar]   caduca en 24 h
(ejemplo ficticio)
```

Si el mensaje es un correo reenviado o el agente ha leído contenido de fuera, ninguna acción puede ser directa, y esa es mi defensa contra la inyección de prompts. Dos acciones se saltan la tarjeta a propósito: una nota del diario, que tiene botón de deshacer, y un borrador de Gmail, que solo puedo enviar yo. Los fines de semana y fuera del horario lectivo el bot no molesta y deja en cola lo que tenga.

**2. Correo a tareas.** En producción desde mediados de septiembre de 2026, segunda versión tras una auditoría.
Un timer lee el correo nuevo con `gmail.readonly` durante el día. Los nombres se cambian por códigos antes de cualquier llamada al modelo. Los formatos conocidos se resuelven con reglas, sin modelo. El resto va a Haiku por `claude -p`, sin herramientas y con un JSON Schema para la salida, y Sonnet se queda con los remitentes que más importan. El código valida el JSON, crea la tarea en ClickUp y antes comprueba un marcador de duplicados, así que un mismo correo nunca crea dos tareas. El transporte de Gmail puede crear borradores, pero no tiene ninguna ruta para enviarlos.

**3. Evaluación desde Classroom, solo lectura.** Usado para las notas de la primera evaluación, en noviembre de 2026.
Un cliente que solo permite GET sobre una lista corta de rutas saca las notas a un fichero privado, y mis reglas de cálculo las convierten en una hoja de Google. En este camino no hay modelo, porque las notas son aritmética. El sistema marca los casos que tengo que confirmar, y las notas finales las decido yo. Un verificador independiente y un recuento a mano comprobaron el resultado.

**4. Materiales como docs-as-code.** Una situación de aprendizaje completa entregada este trimestre.
Un fichero de diseño maestro es el contrato, y los agentes no pueden editarlo. Los subagentes escriben Markdown con cabecera YAML, y los scripts de construcción generan PDF y DOCX sobre la plantilla oficial. La entrega usa las APIs de Drive y Docs. No pasa nada sin `--real`, y antes se hace una copia de seguridad. Los Google Docs que ya existen se actualizan en el sitio, para que sus enlaces sigan funcionando, y cada fichero se comprueba por MD5 contra la copia local. Las citas legales no salen de la memoria del modelo. Descargué la normativa y los currículos oficiales y comprobé contra ellos las citas del diseño, lo que sacó varias erróneas que corregí.

**5. Material de Classroom programado por API.** Usado dos veces para cubrir mis clases durante una ausencia.
Los materiales se crean como borradores con una hora de publicación programada y después se comprueban listándolos por la API. No he comprobado por separado que Classroom publique un borrador programado exactamente a su hora.

## Cómo trabajo con agentes

La sesión principal de Claude Code solo orquesta. Reparte el trabajo y comprueba el resultado. Haiku hace el descubrimiento, Sonnet la implementación rutinaria y Opus revisa arquitectura y seguridad. Cada subagente es dueño de sus ficheros. Tras cada cambio relevante, un verificador independiente devuelve PASS, PASS WITH WARNINGS o FAIL. Una revisión adversarial con un modelo mayor encontró datos con nombres guardados donde no tocaba, así que los saqué de Drive. Codex audita las preguntas de arquitectura, y Claude Code solo construye lo que yo apruebo.

La continuidad vive en ficheros. Cada sesión termina con un fichero de traspaso que recoge los riesgos abiertos y el prompt de la sesión siguiente. Las decisiones se registran con las alternativas que descarté.

## Guardarraíles

| Riesgo | Control |
|---|---|
| El modelo escribe algo mal | El servidor de acciones no tiene credenciales. El bot escribe tras comprobaciones en código y mi aprobación |
| Sale un correo por error | No hay ruta de envío en el transporte, y un test busca una en todo el código |
| Una publicación de Classroom llega al alumnado | El preparador de clases solo puede crear borradores, y está fijado en el código. Los materiales programados son borradores con hora de publicación, y compruebo por API que salieron |
| Inyección de prompts desde un correo reenviado | Tras leer contenido de fuera, ninguna acción es directa |
| Los nombres de alumnos llegan al modelo | Códigos en vez de nombres antes de cada llamada en correo y reuniones, un escaneo de datos personales en la batería de tests, y una capa común para todas las llamadas en camino |
| Una acción se ejecuta dos veces | Marcadores de duplicados y una aprobación que solo cuenta una vez |
| Una escritura masiva sale mal | Simulación por defecto. El modo real exige un flag y el hash del plan que previsualicé |
| Un trabajo falla y nadie se entera | Una alerta `OnFailure` por unidad, solo con metadatos |

## Protección de datos

No confío en el cifrado para lo que ve el modelo: confío en que el modelo no vea los datos. El cifrado protege los datos en un disco o en una copia, pero no sirve de nada cuando el texto ya está dentro de un prompt, así que el control principal es que los nombres nunca lleguen ahí.

Dos columnas, tal como está hoy:

| Ya funciona | En implantación (desde diciembre de 2026) |
|---|---|
| Mac con FileVault | Capa de seudonimización antes de cualquier llamada al modelo ([`llm-pii-pseudonymizer`](https://github.com/mariochasco78557/llm-pii-pseudonymizer)) |
| Credenciales en ficheros con permisos `0600` | Cifrado en reposo en el servidor Linux: gocryptfs para los datos, `systemd-creds` para los tokens |
| TLS en todas las conexiones | Copias cifradas con `rclone crypt` |
| Los datos del centro se quedan en el Google Workspace del centro | Un token por módulo con scopes mínimos |
| Scopes mínimos en los módulos de lectura | Passkeys o MFA resistente a phishing en Google, GitHub y Anthropic |
| Mi aprobación para cualquier escritura, borradores por defecto | Ajustes de privacidad del proveedor de IA revisados, logs sin datos personales y borrado automático |

Un hueco que reconozco: hoy algunos flujos envían texto al modelo, como la clasificación del correo y los resúmenes de reuniones. Antes cambian los nombres conocidos por códigos, pero cada flujo lo hace a su manera, y por eso estoy poniendo una capa común delante de cada llamada. El detalle completo está en [`DATA_PROTECTION.md`](DATA_PROTECTION.md) (en inglés).

## Seguridad

[`SECURITY.md`](SECURITY.md) (en inglés) tiene el modelo de amenazas. Toma los patrones de ataque de incidentes recientes confirmados (robo de credenciales y sesiones, fatiga de MFA y passkeys añadidas por atacantes, extensiones maliciosas, paquetes de PyPI y npm envenenados, claves de nube robadas, inyección de prompts) y muestra qué control cubre cada uno, con la misma separación entre lo que ya funciona y lo que está en implantación. Este repo ejecuta gitleaks y los tests de la demo en CI, con las acciones fijadas por commit y un token de solo lectura.

## Tests y evaluaciones

La batería privada tiene unos 3.400 casos automáticos, y la última ejecución completa registrada pasó 3.415 con 0 fallos en septiembre de 2026. La mayoría de los tests usa versiones falsas de cada servicio externo, el modelo incluido, así que nunca tocan la red. El bot también tiene tests en los que habla con su servidor MCP por el socket real con un modelo falso. Si el agente recibe una herramienta nueva, un test falla.

En las partes con modelo compruebo primero con código. La salida tiene que cumplir un JSON Schema, y después Node comprueba lo que un esquema no puede, como las fechas en hora local o que no aparezcan nombres completos. Luego comparo con la verdad conocida. Por ejemplo, audité decisiones reales del clasificador de correo sobre mi propia bandeja y convertí cada fallo en una regla y un test.

## Fallos que se volvieron reglas

1. **Un título no es un fichero.** El agente marcó dos materiales como desfasados porque su título nombraba el curso anterior, pero los ficheros estaban al día. Ahora consulta los metadatos de Drive antes de actuar.
2. **Un scope no es una barrera.** Di por hecho que `gmail.modify` no podía enviar correo. Puede. La barrera ahora es que no existe ruta de envío, comprobado con un test y en Google real.
3. **Copiar un fichero rompe los enlaces.** Republicar con `cp` creó ficheros nuevos en Drive con ids nuevos. Ahora escribo en el sitio, y una comprobación falla si cambia un id.
4. **Un código de salida 0 no es un despliegue.** `clasp push` devolvió 0 y no subió nada. Mi script de despliegue ahora simula primero, compara las huellas local y remota y puede volver atrás.
5. **Tests que nunca ejecutaban el código real.** Varios defectos pasaron la batería porque los tests de Node no ejecutaban los ficheros de Apps Script. Construí un entorno falso de Apps Script que ejecuta el código real sin red.
6. **El clasificador perdía avisos con fecha.** Haiku marcaba como solo informativos avisos con una fecha futura. Ahora una fecha futura crea una tarea por regla.

## Qué haría después

1. Terminar la capa de seudonimización y ponerla delante de cada llamada al modelo, también en el bot.
2. Medir el tiempo ahorrado con un registro de antes y después por tipo de tarea, porque hoy es una estimación mía.
3. Construir un golden set para el clasificador de correo: correos reales que etiqueto a mano, para medir precisión y recall por clase y comparar Haiku con Sonnet.
4. Ejecutar la batería privada completa en CI y publicar el resultado, porque la última ejecución registrada es de septiembre.
5. Guardar la latencia y el coste por pregunta del bot. Ya calcula la latencia, pero no la guarda.
6. Activar el preparador de clases, que está probado pero nunca ha funcionado en modo escritura, empezando con un límite de un elemento.

## Demo ejecutable

El código real no es público porque toca datos del centro. [`demo/`](demo/) es una versión pequeña y ejecutable del generador docs-as-code sobre contenido ficticio. Convierte Markdown con cabecera YAML en ficheros PDF y DOCX, y sus 8 tests se ejecutan en CI. Los pasos para ejecutarla están en [`demo/README.md`](demo/README.md) (en inglés).

## Privacidad

No incluye datos de alumnos, del personal ni del centro. Todos los ejemplos son ficticios.

Escrito por Mario Chasco, diciembre de 2026. Licencia: MIT para el código. Textos y diagramas © 2026 Mario Chasco.

[ci-badge]: https://img.shields.io/github/actions/workflow/status/mariochasco78557/teacher-ai-os-case-study/ci.yml?branch=main&style=flat-square&label=CI
[ci-url]: https://github.com/mariochasco78557/teacher-ai-os-case-study/actions/workflows/ci.yml
[license-badge]: https://img.shields.io/badge/license-MIT-blue?style=flat-square
[py-badge]: https://img.shields.io/badge/demo-Python%203.12-3776AB?style=flat-square&logo=python&logoColor=white
[data-badge]: https://img.shields.io/badge/data-fictional%20only-0B5563?style=flat-square
[changelog-badge]: https://img.shields.io/badge/version-0.2.0-555?style=flat-square
