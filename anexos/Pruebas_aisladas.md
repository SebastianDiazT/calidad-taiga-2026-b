# Pruebas aisladas de Taiga

**¿Qué errores puede pasar por alto una suite que ya recorre todas las ramas?** Al quitar las tres consultas por referencia, se conservaron las 58 ramas cubiertas, pero las pruebas dejaron de detectar tres cambios que alteraban la selección del serializador. La decisión técnica es conservar esos casos en la regresión, aunque el porcentaje de cobertura quede igual.

## Alcance y diseño

Se ensayaron nueve funciones de [taiga-back, revisión ac6755f](https://github.com/taigaio/taiga-back/tree/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3). La selección fue intencional. Para cada módulo se tomó una función de lectura, otra de validación al guardar y una regla de cierre. Esas decisiones afectan la representación de los datos, la coherencia entre elementos relacionados y el estado que ve el equipo. La muestra permite comparar operaciones parecidas sin levantar la aplicación.

Se definieron tres ejecuciones sobre las mismas líneas y los mismos mutantes. En cada ejecución se comprobó que los pares de líneas que forman las ramas posibles fueran idénticos por función.

1. **Base propia** (`antes`). Cuatro ejemplos habituales por módulo. Consultar un elemento por identificador, listar sin opciones, validar relaciones coherentes y cerrar un elemento. Este punto de partida se diseñó para el experimento. El porcentaje inicial no describe las pruebas oficiales de Taiga.
2. **Ampliada** (`despues`). Se conservaron los doce casos de base y se añadieron 38. Las decisiones sin recorrer orientaron las pruebas de rechazo y de estados alternativos. Las acciones que comparten una rama motivaron pruebas adicionales por valor de entrada.
3. **Control** (`sin_by_ref`). Se retiró de la ampliada únicamente la consulta por referencia en cada módulo. Este control permite separar el efecto de esos tres casos del resto de cambios.

## Resultados observados

| Módulo | Casos aprobados en la base | Casos aprobados en la ampliada | Ramas en la base | Ramas en la ampliada | Mutantes detectados en la base | Mutantes detectados en la ampliada |
|---|---:|---:|---:|---:|---:|---:|
| Tareas | 4/4 | 15/15 | 9/18 | 18/18 | 2/10 | 10/10 |
| Incidencias | 4/4 | 16/16 | 10/20 | 20/20 | 2/11 | 11/11 |
| Historias de usuario | 4/4 | 19/19 | 10/20 | 20/20 | 2/11 | 11/11 |
| **Total** | **12/12** | **50/50** | **29/58** | **58/58** | **6/32** | **32/32** |

La cobertura pasó de **50 % a 100 %** en la muestra, una ganancia de **50 puntos porcentuales**. La detección de mutaciones dirigidas pasó de **18,75 % a 100 %**. Los totales usan las sumas de los numeradores y denominadores. Los 50 casos finales incluyen los 12 de base.

### Dónde faltaban pruebas

Cada enlace abre el tramo original. CC es la complejidad ciclomática. Para estas nueve unidades se calculó 1 más un punto por cada `if`, `elif`, operador booleano y generador de comprensión. Los nueve resultados coincidieron con una comprobación independiente mediante Radon 6.0.1. La cobertura de ramas contabiliza destinos alternativos de línea, por lo que un `and` dentro de una línea puede aumentar la CC sin añadir un destino medible.

| Módulo | Función y líneas | CC | Ramas de base | Ramas finales |
|---|---|---:|---:|---:|
| Tareas | [get_serializer_class · 75–82](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/tasks/api.py#L75-L82) | 3 | 3/4 | 4/4 |
| Tareas | [pre_conditions_on_save · 98–111](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/tasks/api.py#L98-L111) | 10 | 4/8 | 8/8 |
| Tareas | [set_finished_date_when_edit_task · 94–100](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/tasks/signals.py#L94-L100) | 6 | 2/6 | 6/6 |
| Incidencias | [get_serializer_class · 80–87](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/issues/api.py#L80-L87) | 3 | 3/4 | 4/4 |
| Incidencias | [pre_conditions_on_save · 159–180](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/issues/api.py#L159-L180) | 11 | 5/10 | 10/10 |
| Incidencias | [set_finished_date_when_edit_issue · 28–34](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/issues/signals.py#L28-L34) | 6 | 2/6 | 6/6 |
| Historias | [get_serializer_class · 94–105](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/userstories/api.py#L94-L105) | 5 | 5/8 | 8/8 |
| Historias | [pre_conditions_on_save · 186–199](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/userstories/api.py#L186-L199) | 7 | 3/6 | 6/6 |
| Historias | [calculate_userstory_is_closed · 455–470](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/userstories/services.py#L455-L470) | 7 | 2/6 | 6/6 |

Las validaciones al guardar concentraban 12 de las 29 ramas pendientes. La mayor brecha individual fue la de incidencias, con cinco salidas de rechazo sin recorrer y CC de 11. La complejidad ayuda a ordenar la revisión. Para priorizar también importan la regla de negocio y lo que comprueba cada prueba. El control por referencia lo muestra en dos métodos de CC 3.

## Trazabilidad de las reglas

Los resultados esperados son contratos locales derivados de la lectura de la versión fijada. La utilidad para usuarios y el comportamiento completo de cada flujo requieren validación adicional.

| Regla local | Casos de ejemplo | Resultado esperado | Cambio artificial que detectan |
|---|---|---|---|
| Una consulta por referencia conserva el serializador de detalle con vecinos | `CA-T-by_ref`, `CA-I-by_ref`, `CA-U-by_ref` | El selector devuelve el serializador de vecinos de cada tipo | `MU-T-01`, `MU-I-01`, `MU-U-01` retiran la acción `by_ref` de la primera condición |
| La tarea y su historia deben tener un sprint compatible | `CA-T-sprints` | Se lanza `WrongArguments` si ambos sprints existen y difieren | `MU-T-07` omite esta comprobación |
| Una prioridad ajena al proyecto se rechaza | `CA-I-priority` | Se lanza `PermissionDenied` | `MU-I-07` omite la comprobación de prioridad |
| Un segundo guardado en estado cerrado conserva la fecha anterior | `CA-T-ya_cerrado`, `CA-I-ya_cerrado` | La fecha original permanece intacta | `MU-T-08` y `MU-I-09` permiten sobrescribirla |
| Una historia con una tarea abierta y otra cerrada sigue abierta | `CA-U-mixto` | El cálculo devuelve `False` | `MU-U-11` sustituye `all` por `any` |
| Si se piden solo referencias y vista de panel, prevalecen las referencias | `CA-U-prioridad` | El selector devuelve `UserStoryOnlyRefSerializer` | `MU-U-07` devuelve la lista general |

### Control de sensibilidad

Con **47/47 casos aprobados** y **58/58 ramas** en el control, se detectaron **29/32 mutantes**. Los tres que sobrevivieron fueron exactamente los que retiran `by_ref`. Por ejemplo, en tareas, tanto `retrieve` como `by_ref` llevan de la línea 76 a la 77. Una prueba con `retrieve` ya recorre ese destino. Al omitir la prueba con `by_ref`, el error específico de esa entrada puede quedar oculto. Volver a ejecutar los tres casos recupera la detección sin aumentar la cobertura.

## Protocolo, evidencia y límites

El [programa de pruebas](../scripts/aisladas.py) comprueba las huellas SHA-256 de seis archivos tras normalizar los saltos de línea. Extrae las funciones con el árbol de sintaxis de Python y compila sus cuerpos originales conservando nombres de archivo y líneas. Los métodos de vista se ejecutan con una clase base mínima. Se sustituyen los objetos de Django, los serializadores por nombre, la traducción, las clases de excepción, la consulta de tareas y el reloj. Para comprobar conservación de fecha se distinguen dos instantes fijos separados por un día. Se crean objetos nuevos por caso.

Se usa `coverage.py` con `branch=True` y se suman `covered_branches` y `num_branches` de las nueve funciones. La métrica es 100 × ramas recorridas / ramas posibles. El campo `percent_covered` de la herramienta combina líneas y ramas, por lo que queda excluido de este cálculo. En los pares de líneas, un destino negativo representa la salida de la función.

Se aplicó una sustitución por vez a una copia en memoria del código. El archivo original se conserva. Un mutante queda detectado cuando al menos un caso del módulo da un resultado distinto del esperado. El indicador es 100 × mutantes detectados / mutantes ensayados. Se eligieron 32 cambios dirigidos sobre las reglas anteriores y otras decisiones de la muestra. La cobertura se midió exclusivamente sobre las funciones originales. Se exige que todos los casos aplicados al original pasen antes de puntuar mutaciones.

**Interpretación.** Las pruebas ampliadas satisfacen las expectativas locales para estas entradas. Los 32 cambios son artificiales y se eligieron con conocimiento del código. El resultado no estima la proporción de errores reales detectables en Taiga. Las pruebas aisladas tampoco comprueban persistencia, permisos heredados, registro de señales, serialización efectiva ni respuestas HTTP. Se requiere evidencia de integración para esas afirmaciones. No se deduce una densidad de defectos de estos datos.

### Reproducción

Desde la carpeta del proyecto, con Python 3.12.14 y `coverage==7.10.7` en el entorno, sustituir la ruta del ejemplo por la carpeta descomprimida que contiene `taiga/`. La ejecución no necesita servidor, base de datos ni conexión de red.

```powershell
python scripts/aisladas.py "../taiga-back-ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3"
```

Dos ejecuciones consecutivas produjeron archivos con las mismas huellas SHA-256. Cada repetición reemplaza los cuatro informes siguientes.

- [Resumen de resultados](../evidencias/aisladas/resumen.json) con versiones, huellas de entrada, conteos por módulo y totales.
- [Registro de casos](../evidencias/aisladas/casos.csv) con entrada, resultado esperado, resultado observado y decisión por fase. Las letras T, I y U distinguen tareas, incidencias e historias. En validaciones, el nombre de una relación indica que solo esa relación apunta a otro proyecto. En cierres, el primer valor es el estado de cierre y el segundo es la fecha previa o la lista de estados de las tareas. El valor `null` indica ausencia.
- [Detalle de cobertura](../evidencias/aisladas/cobertura.json) con la sección de cada función del informe de la herramienta, sus líneas y su CC.
- [Registro de mutaciones](../evidencias/aisladas/mutaciones.csv) con la línea, el texto sustituido, su reemplazo y los casos que detectaron cada cambio en cada fase. Una lista vacía significa que el mutante sobrevivió.
