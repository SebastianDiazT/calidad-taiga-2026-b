# Sustentación de Taiga para tres integrantes

**Pregunta de apertura.** Si dos conjuntos de pruebas recorren las mismas 58 ramas, ¿pueden detectar errores distintos? En nueve funciones de Taiga, uno detectó 29 de 32 cambios artificiales y el otro detectó los 32. La diferencia se explica con tres consultas por referencia.

## Ensayo de seis minutos

**Actualización del 15 de diciembre.** Para el segundo turno se recomienda la [defensa de integración de incidencias](Sebastian.md), con el [panel de IS01 a IS20](../Incidencias.html) y la [demostración](Demo.md). La explicación de puntos de función de la tabla sirve como alternativa si el docente pregunta por el tamaño funcional.

El tiempo es una propuesta de práctica. Ajusten los turnos a la duración que indique el docente. Cada persona debe mostrar un aporte propio verificable (C6), justificar el método y sus límites (C7) y explicar una decisión con evidencia a la vista (C8). Los tres criterios valen 4 puntos cada uno.

| Turno | Qué mostrar | Qué explicar en voz alta |
|---|---|---|
| 1 · Tareas · 2 min | Abrir el [resumen estático](../evidencias/estaticas/resumen.csv) y la fila de tareas. Localizar `TaskViewSet.get_serializer_class` en [funciones](../evidencias/estaticas/funciones.csv). | De 527 archivos del backend, 34 pertenecen a los tres paquetes. Tareas aporta 1 360 líneas y 69 funciones. El selector tiene dos decisiones, por lo que su complejidad ciclomática (CC) es 1 + 2 = 3. ¿Qué pasa cuando dos acciones comparten una decisión? |
| 2 · Incidencias · 2 min | Comparar `I-A` y `T-A` del [inventario funcional](../evidencias/funcional/inventario.csv). Buscar `CA-I-priority` en [casos](../evidencias/aisladas/casos.csv). | En el alta, incidencias incluye tipo, prioridad y severidad. Con dos ficheros referenciados, pasar de 4 a 7 campos cambia el peso de 3 a 4 puntos sin ajustar. La validación del guardado tiene CC 11. Las cinco salidas de rechazo pendientes se recorrieron al probar relaciones de otro proyecto, entre ellas la prioridad. |
| 3 · Historias · 2 min | Mostrar `CA-U-mixto` y `MU-U-11` en [mutaciones](../evidencias/aisladas/mutaciones.csv). Cerrar con la demostración inferior. | Una historia con una tarea abierta y otra cerrada debe seguir abierta. Sustituir `all` por `any` cambia el resultado. El paquete contiene la función de mayor CC de los tres, `userstories_to_csv` con 25. Esa exportación queda fuera de las nueve funciones aisladas. |

## Demostración reproducible

Trabajen en una copia de `Proyecto_Taiga`. Antes de exponer, completen el paso 1 de la [guía de reproducción](../README.md) para extraer Taiga en `../fuente_cas`, preparar `../venv_medicion` y ejecutar las tres mediciones. El entorno de referencia usa Python 3.12.14, Radon 6.0.1 y coverage.py 7.10.7. Durante la demostración, desde la carpeta que contiene el README, repitan las pruebas aisladas y filtren las mutaciones.

```powershell
$raiz = "../fuente_cas/taiga-back-ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3"
$medir = "../venv_medicion/Scripts/python.exe"
& $medir scripts/aisladas.py $raiz
Import-Csv evidencias/aisladas/mutaciones.csv |
  Where-Object { $_.sin_by_ref -eq "[]" } |
  Format-Table id, modulo, linea, despues, sin_by_ref
```

Deberían aparecer `MU-T-01`, `MU-I-01` y `MU-U-01`. Cada cambio retira `by_ref` de una condición que también acepta `retrieve`. Sin los tres casos por referencia, las 47 pruebas restantes pasan y recorren 58/58 ramas. Con ellos, pasan las 50 y se detectan tres cambios más. **Decisión defendible.** Mantener los tres casos de regresión aunque el indicador de cobertura permanezca en 100 %. Si falla el entorno, utilicen el [resumen ya generado](../evidencias/aisladas/resumen.json) e identifiquen la ejecución como previa.

## Verificación individual antes de exponer

Los resultados disponibles sirven como punto de partida. Para acreditar trabajo personal, cada integrante debe reproducir su medición, justificar un caso adicional y conservar evidencia de su propia ejecución. En una copia del [script](../scripts/aisladas.py), añadir el caso a `casos(modulo)` antes de `return lista`, dentro de una condición que limite el cambio a su módulo. Usar `agregar(codigo, False, funcion, entrada, esperado)`. El valor `False` conserva la base original.

| Verificación | C6 · Cambio propuesto para ensayar | C7 · Comprobación | C8 · Evidencia que debe poder explicar |
|---|---|---|---|
| ☐ Tareas | En `SELECTOR`, probar `["update", {}]`. Esperar `"TaskSerializer"`. | Reproducir 15/15 y comprobar el nuevo caso por separado. | Mostrar las dos condiciones falsas y explicar por qué otra entrada puede compartir ese resultado. |
| ☐ Incidencias | En `CIERRE[modulo]`, probar `[None, None]`. Esperar `None`. | Reproducir 16/16. Contrastar con `CA-I-sin_estado`, que trae fecha previa. | Mostrar qué dato se conserva cuando falta el estado y qué queda pendiente de verificar en la base de datos. |
| ☐ Historias | En `SELECTOR`, probar `["list", {"only_ref":"", "dashboard":"1"}]`. Esperar `"UserStoryLightSerializer"`. | Reproducir 19/19. Comparar con `CA-U-prioridad`. | Explicar qué ocurre cuando el valor de `only_ref` está vacío y luego cuando vale `"1"`. |

Cada persona debe archivar el resultado anterior, registrar el cambio con identificador propio, repetir el script y guardar el nuevo CSV. Anotar nombre, fecha, versión, fila del caso, valor esperado, valor observado y decisión. Intercambiar las copias para revisión en el orden tareas → incidencias → historias → tareas. Marcar cada fila solo después de que otra persona reproduzca el resultado. Las ampliaciones personales se informan por separado de la comparación original.

## Preguntas difíciles

**¿Las 58 ramas representan todo Taiga?** Corresponden a nueve funciones aisladas con dependencias simuladas. La base propia recorre 29/58 y detecta 6/32 mutantes. La ampliación añade 38 casos. El experimento no mide la suite oficial ni acredita por sí solo persistencia o permisos.

**¿Dónde concentrar la revisión?** Incidencias tiene 4/50 funciones con CC superior a 10, el 8 %. Tareas tiene 3/69 y las historias 3/117. La mayor concentración y el máximo individual de CC señalan prioridades distintas.

**¿De dónde salen los 51,94 puntos de función?** Para altas, consultas y cambios de estado se estimaron 9 transacciones y 4 ficheros lógicos. Los puntos sin ajustar suman 15 + 16 + 15 + 7 = 53. La configuración compartida cuenta una vez. Los 14 factores suman 33, así que 53 × (0,65 + 0,33) = 51,94. Agrupar la configuración en un único subgrupo reduce la [estimación](../evidencias/funcional/sensibilidad.csv) a 49,98.

**¿Se encontraron 32 defectos?** Los 32 cambios fueron introducidos deliberadamente en memoria. Su detección mide la sensibilidad de las pruebas. Para calcular densidad de defectos se necesitan causas reales confirmadas y el tamaño del mismo código evaluado.
