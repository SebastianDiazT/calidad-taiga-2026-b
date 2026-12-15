# Cómo se midió el código de Taiga

**Pregunta de evaluación.** ¿Qué funciones conviene revisar primero para facilitar el mantenimiento de tareas, incidencias e historias de usuario? La decisión combina tamaño, complejidad por función y dependencias entre archivos. El análisis estático permite priorizar pruebas. Para confirmar fallos se necesita ejecutar pruebas con resultados esperados.

## 1. Población y reproducción

Se analizó el paquete Python `taiga/` del [commit ac6755f](https://github.com/taigaio/taiga-back/tree/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga). De los 797 archivos Python del paquete se excluyeron [270 archivos de migraciones](../evidencias/estaticas/excluidos.csv). Quedaron 527, incluidos los inicializadores, los comandos administrativos y el código de la API compartida. La carpeta de pruebas, la configuración y las utilidades de la raíz del repositorio quedan fuera del paquete. El término «backend» designa este conjunto de 527 archivos.

Los tres paquetes estudiados en detalle son las carpetas `tasks/`, `issues/` y `userstories/` de `taiga/projects/`. Sus 34 archivos ya forman parte de los 527. Sumarlos otra vez produciría un doble conteo. Se conservó una sola copia de cada archivo. El código compartido cuenta en el total del backend y queda fuera de las cifras de cada paquete.

En un entorno de Python con Radon 6.0.1, desde la raíz del proyecto de evaluación, ejecutar lo siguiente. Sustituir la ruta por la carpeta descomprimida que contiene `taiga/`.

```text
python scripts/estaticas.py RUTA_RAIZ_TAIGA
```

La ejecución documentada usó Python 3.12.14. El [script](../scripts/estaticas.py) lee texto y árboles sintácticos, sin importar ni ejecutar la aplicación. Antes de calcular, valida una huella SHA-256 del inventario ordenado. Cada entrada contiene la ruta relativa, un tabulador, el SHA-256 del archivo tras normalizar CRLF a LF y un salto de línea. La comprobación protege la identidad de los archivos medidos. Se detiene si cambia el corte. Los CSV usan coma como separador, punto decimal y codificación UTF-8.

## 2. Resultados y prioridades de revisión

| Alcance | Archivos | NCLOC | CLOC | LOC | Comentarios | Clases | Funciones | CC mediana | CC máxima | CC > 10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Backend | 527 | 40 768 | 5 958 | 46 726 | 12,75 % | 1 223 | 2 580 | 2 | 66 | 84 (3,26 %) |
| Tres módulos | 34 | 4 846 | 401 | 5 247 | 7,64 % | 74 | 236 | 2 | 25 | 10 (4,24 %) |
| Tareas | 11 | 1 260 | 100 | 1 360 | 7,35 % | 20 | 69 | 2 | 17 | 3 (4,35 %) |
| Incidencias | 11 | 1 172 | 94 | 1 266 | 7,42 % | 18 | 50 | 2 | 17 | 4 (8,00 %) |
| Historias de usuario | 12 | 2 414 | 207 | 2 621 | 7,90 % | 36 | 117 | 2 | 25 | 3 (2,56 %) |

Fuente de las dos tablas de resultados y de los cálculos de este anexo, con mayor precisión en los decimales, en [resumen.csv](../evidencias/estaticas/resumen.csv) y [resumen.json](../evidencias/estaticas/resumen.json). En incidencias, 94/1266 equivale a 7,42496 % antes del redondeo.

**Decisión.** Historias contiene la función más compleja de los tres paquetes. Incidencias concentra la mayor proporción de funciones por encima del umbral. Las medianas coinciden y por sí solas ocultan ambas diferencias. Las siguientes familias de funciones reúnen 9 de los 10 valores superiores a 10. En la tabla se indica la complejidad de cada función.

| Familia | Tareas | Incidencias | Historias de usuario | Casos que conviene contrastar |
|---|---:|---:|---:|---|
| Exportación CSV, `services.py` | 17 | 15 | 25 | Registros con y sin responsable, sprint y atributos adicionales. |
| `filters_data`, `api.py` | 11 | 17 | 15 | Filtros individuales y combinados. Comprobar que cada dimensión excluya su propio filtro al calcular opciones. |
| `update`, `api.py` | 11 | 15 | 11 | Edición sin cambio de proyecto y cambio de proyecto con datos coherentes. |

La décima función es `IssueViewSet.pre_conditions_on_save` (CC 11). La mayor CC del backend completo, 66, corresponde al importador de Jira, fuera de estos tres paquetes. El [inventario de funciones](../evidencias/estaticas/funciones.csv) registra ruta y líneas, ordenado por complejidad descendente. Los casos anteriores son propuestas de revisión. Los informes de ejecución determinan cuáles se ensayaron realmente.

### Tamaño, clases y complejidad

- **Líneas.** Según la clase de Métricas, diapositiva 15, `LOC = NCLOC + CLOC` y el porcentaje de comentarios es `100 × CLOC / LOC`. Se excluyen líneas en blanco. La herramienta de análisis léxico de Python reconoce como CLOC las líneas que contienen únicamente un comentario, incluidos cabeceras y marcadores vacíos. Las demás líneas no vacías, incluidas las cadenas de documentación y sentencias con comentarios al final, son NCLOC. Una misma línea cuenta una sola vez. El porcentaje queda vacío si LOC es cero.
- **Clases y funciones.** Se cuentan las definiciones presentes en el árbol sintáctico, incluidas clases auxiliares como `Meta`, métodos y funciones anidadas. Las funciones anónimas no constituyen filas adicionales. Cada definición de función recibe su propia CC. La cifra de clase que puede mostrar el CLI de Radon se excluye de la distribución para evitar agregar otra vez las decisiones de sus métodos.
- **Complejidad ciclomática (CC).** Radon parte de 1 y añade decisiones, entre ellas las condiciones, los bucles, las comprensiones y las alternativas lógicas. El criterio de revisión CC > 10 selecciona los [rangos C a F de Radon](https://radon.readthedocs.io/en/latest/commandline.html#the-cc-command). Es una regla del estudio para priorizar inspecciones. Superarla no prueba un defecto ni determina por sí sola la aceptación del software.

### Halstead y acoplamiento

| Alcance | Suma de volúmenes | Dificultad mediana | Suma de esfuerzos | Archivos de Taiga importados fuera del alcance | Archivos externos al alcance que lo importan |
|---|---:|---:|---:|---:|---:|
| Backend | 57 465,33 | 0,50 | 351 077,26 | — | — |
| Tres módulos | 5 341,02 | 1,12 | 20 650,61 | 57 | 29 |
| Tareas | 1 490,82 | 1,09 | 5 749,78 | 54 | 23 |
| Incidencias | 1 192,67 | 1,00 | 4 254,71 | 48 | 15 |
| Historias de usuario | 2 657,53 | 2,00 | 10 646,13 | 58 | 29 |

**Halstead.** Cada archivo tiene su propio vocabulario de operadores y operandos. Se suman los volúmenes y los esfuerzos por archivo, y se toma la mediana de las dificultades por archivo incluyendo ceros. Así se conserva la granularidad del [registro por archivo](../evidencias/estaticas/archivos.csv). Concatenar los archivos y medirlos como un solo programa cambiaría el vocabulario. Las mediciones por función sirven para el diagnóstico y no se suman con las de archivo. Los valores de esfuerzo son unidades del modelo, sin equivalencia validada a horas de trabajo, costo o defectos.

**Acoplamiento.** Se resuelven los `import` y `from ... import` absolutos y relativos que apuntan al inventario de 527 archivos. Se conserva la ruta del archivo destino comprobada, o la del módulo base si el símbolo importado carece de archivo propio. Para cada conjunto se cuentan destinos distintos fuera del conjunto y orígenes distintos que lo importan desde fuera. Un archivo común puede contar para cada paquete y una sola vez en la unión. Por eso los 54, 48 y 58 destinos de los paquetes se reducen a 57 al unirlos. Por construcción, el backend completo no tiene vecinos dentro del inventario que queden fuera de su frontera. No se incluyen bibliotecas externas, importaciones dinámicas ni relaciones resueltas en tiempo de ejecución. El [registro de dependencias](../evidencias/estaticas/dependencias.csv) permite revisar cada vínculo por línea.

## 3. Dos comprobaciones manuales

**Tareas, [`TaskViewSet.get_serializer_class`, líneas 75 a 82](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/tasks/api.py#L75-L82).** Las dos decisiones `if` dan CC = 1 + 2 = 3. Los recorridos seleccionan un serializador para consulta por detalle o referencia, otro para listado y otro para las acciones restantes. El bloque ocupa seis líneas no vacías y dos vacías, sin comentarios.

Para [Halstead](https://radon.readthedocs.io/en/latest/intro.html#halstead-metrics), la convención de Radon 6.0.1 reconoce en este método los operadores de comparación `in` y `==`. Cuenta dos veces el atributo `action`, una vez la lista de opciones de la primera comparación y una vez el literal de la segunda. En este cálculo la lista es un solo operando. Los retornos y las palabras `if` no suman operadores de Halstead en esta herramienta.

| Magnitud | Cálculo manual | Resultado |
|---|---|---:|
| Operadores y operandos distintos | η₁ = 2, η₂ = 3 | Vocabulario 5 |
| Operadores y operandos totales | N₁ = 2, N₂ = 4 | Longitud 6 |
| Volumen | V = (N₁ + N₂) × log₂(η₁ + η₂) | 13,9316 |
| Dificultad | D = (η₁ / 2) × (N₂ / η₂) | 1,3333 |
| Esfuerzo | E = V × D, sin redondeos intermedios | 18,5754 |

**Incidencias, [`IssueViewSet.filters_data`, líneas 183 a 209](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/issues/api.py#L183-L209).** Las ocho expresiones generadoras aportan un recorrido y una condición cada una. Por tanto, CC = 1 + 8 × 2 = 17. Este ejemplo muestra cómo una función de solo 27 líneas físicas puede acumular decisiones repetidas.

El script verifica la muestra de tareas, contrasta los cálculos de Halstead con los conteos base y comprueba los totales aditivos de los tres módulos antes de escribir los resultados.
