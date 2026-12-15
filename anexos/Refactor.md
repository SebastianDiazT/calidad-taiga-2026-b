# Incidencias · Cómo mantener cinco validaciones con una sola regla

**Resultado del 15 de diciembre de 2026.** En una copia de Taiga, la complejidad ciclomática de `IssueViewSet.pre_conditions_on_save` bajó de **11 a 4**. El método mantuvo la misma decisión y el mismo mensaje para los 243 patrones de relaciones ensayados. Se propone conservar la variante para revisión de código junto con sus pruebas de regresión.

## Qué cambia para quien mantiene el código

Antes de guardar una incidencia, Taiga comprueba cinco relaciones en orden. Si una pertenece a otro proyecto, debe detenerse, señalar la primera discrepancia y evitar delegar el guardado. El [método de referencia](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/issues/api.py#L159-L180) repetía la misma condición para el sprint, el estado, la severidad, la prioridad y el tipo. Mantener cinco copias de una regla aumenta el riesgo de cambiar una y olvidar las demás.

La [variante](../evidencias/refactor/issues.diff) recorre esos cinco campos en el orden original. Cada entrada conserva su mensaje traducible mediante `gettext_noop`. Se traduce el texto de la primera discrepancia al lanzar la misma excepción. Solo después de completar el recorrido se invoca el método padre. La única modificación fuera de la función es la importación de `gettext_noop`. No se extrajeron funciones auxiliares.

## Comparación del mismo método

Las [mediciones](../evidencias/refactor/comparacion.csv) usan Radon 6.0.1 y las [convenciones de la línea base](Metodo_estatico.md). El análisis trata cada versión por separado.

| Medida | Original | Variante |
|---|---:|---:|
| Líneas de la función en `api.py` | 159–180 | 159–172 |
| LOC de la función, sin vacías | 17 | 13 |
| Complejidad ciclomática | 11 | 4 |
| Operadores distintos / totales | 2 / 10 | 2 / 2 |
| Operandos distintos / totales | 11 / 20 | 3 / 4 |
| Volumen de Halstead | 111,013 | 13,932 |
| Dificultad de Halstead | 1,818 | 1,333 |
| Esfuerzo de Halstead | 201,842 | 18,575 |
| LOC del archivo completo | 226 | 222 |

**Cálculo manual.** En el original, el camino inicial, cinco condiciones `if` y cinco operadores `and` dan 1 + 5 + 5 = 11. En la variante quedan el camino inicial, un `for`, un `if` y un `and`. El resultado es 1 + 1 + 1 + 1 = 4. La reducción relativa es 7 / 11 = **63,64 %**. La función pasa por debajo del umbral de revisión de 10. Las otras tres funciones que superaban 10 en incidencias siguen requiriendo atención.

El volumen se obtiene con la longitud por el logaritmo en base dos del vocabulario. Antes es 30 × log₂(13) y después 6 × log₂(5). Radon cuenta las comparaciones y operaciones booleanas. La tabla de campos y las llamadas a funciones apenas se reflejan en ese indicador. El descenso del esfuerzo teórico no permite cuantificar horas ahorradas, tiempo de respuesta ni defectos evitados.

**Costo del cambio.** La lista centralizada facilita revisar el orden, pero `getattr` busca el atributo por nombre en tiempo de ejecución. Un error de escritura en un campo podría pasar inadvertido en una lectura superficial. El nuevo código obtiene cada relación una vez y presupone que permanece estable durante la comprobación. Si una relación requiere una regla diferente, conviene separarla explícitamente.

## Qué comprueban los 243 patrones

El [script](../scripts/refactor_issues.py) extrae con el árbol de sintaxis de Python las dos versiones del método. Sustituye Django, el traductor y la clase padre por objetos de prueba. Se asignan tres valores por relación, en el orden `milestone`, `status`, `severity`, `priority`, `type`.

| Código | Relación simulada | Comportamiento local esperado |
|---|---|---|
| 0 | Ausente | Continuar con el siguiente campo. |
| 1 | Del mismo proyecto | Continuar con el siguiente campo. |
| 2 | De otro proyecto | Detenerse y emitir el mensaje correspondiente. |

Hay 3⁵ = **243 combinaciones**. Una regla independiente define qué debe ocurrir antes de invocar las dos versiones. En los 2⁵ = **32** patrones sin un valor 2, el método debe delegar exactamente una vez y pasar el mismo objeto. Los **211** restantes deben lanzar la excepción prevista sin delegar. El registro contrasta el texto completo de cada rechazo con el resultado esperado.

| Caso del [registro](../evidencias/refactor/equivalencia.csv) | Patrón | Observación en ambas versiones |
|---|---|---|
| EQ-122 | 1, 1, 1, 1, 1 | Las cinco relaciones corresponden al proyecto. Se delega una vez. |
| EQ-009 | 0, 0, 0, 2, 2 | Prioridad y tipo discrepan. Se informa primero la prioridad. |
| EQ-243 | 2, 2, 2, 2, 2 | Las cinco relaciones discrepan. Se informa primero el sprint. |

**Alcance.** Se comprobó la equivalencia de los 243 patrones definidos. Algunos estados sintéticos, como una incidencia sin estado, pueden quedar descartados antes de llegar al método en una solicitud real. La prueba aislada no evalúa la base de datos, las traducciones instaladas ni la respuesta HTTP. Los [casos de integración IS13 a IS20](../scripts/criterios_incidencias.py) cubren las relaciones usando la aplicación y PostgreSQL. Los 243 patrones se informan aparte. Al cambiar las decisiones del código también cambia el número de ramas medibles, por lo que comparar solo los porcentajes de cobertura de las dos versiones puede inducir a error.

## Reproducción para la sustentación

Desde la carpeta que contiene el [README](../README.md), el primer comando comprueba el ZIP, reconstruye el parche en memoria, repite los 243 patrones y contrasta los conteos de la función con los [resultados archivados](../evidencias/refactor/resumen.json). Utiliza Python 3.10 o posterior y su biblioteca estándar.

```powershell
python scripts/refactor_issues.py --verificar
Import-Csv evidencias/refactor/equivalencia.csv |
  Where-Object { $_.id -in @("EQ-009","EQ-122","EQ-243") } |
  Format-List id, esperado, original, variante
```

Para repetir la medición con Radon, preparar el entorno del paso 1 del README en una copia de trabajo. El comando siguiente vuelve a escribir los cuatro archivos de evidencia de esta sección.

```powershell
& "../venv_medicion/Scripts/python.exe" scripts/refactor_issues.py --medir
```

El [ejecutor de integración](../scripts/ejecutar_incidencias.py) aplica la variante en una extracción temporal del ZIP. La [fuente de referencia](../taiga-base.zip) se conserva intacta. Las huellas SHA-256 de `api.py` y del parche corresponden a archivos con saltos de línea LF. El parche experimental conserva los avisos originales de licencia MPL 2.0.
