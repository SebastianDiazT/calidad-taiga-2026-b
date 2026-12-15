# Tamaño funcional de nueve operaciones de Taiga

**Resultado.** Crear, consultar y cambiar de estado tareas, incidencias e historias de usuario representa **53 puntos sin ajustar**. Aplicando los 14 factores técnicos del curso, la estimación es **51,94 puntos de función (PF)**. El alcance comprende tres fichas y la configuración compartida que necesitan esas operaciones. Quedan fuera otras funciones del backend.

**Pregunta.** ¿Qué tamaño tiene el conjunto de operaciones que un equipo necesita para registrar trabajo, recuperar su ficha y actualizar su avance? Se eligieron los mismos tres objetivos en cada recurso para facilitar la comparación.

El análisis se basa en la versión `ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3` de `taigaio/taiga-back`. Se empleó la presentación del curso `cs4_1_metr.pptx`, diapositivas 17 a 20. La tabla de pesos, la escala y las ecuaciones provienen de clase. La frontera, la selección de datos, los umbrales de complejidad y la valoración de factores son decisiones explícitas de esta estimación académica. El cálculo no constituye una certificación ni una medición formal bajo otra convención.

## 1. Necesidad y evidencia disponible

| Hecho documentado en el repositorio | Interpretación y decisión para el estudio |
|---|---|
| Las pruebas de alta envían proyecto y asunto. Esperan que Taiga asigne el estado predeterminado y, para incidencias, también tipo, prioridad y severidad. | Incluir el alta con datos mínimos y el caso en que se selecciona un estado. Son variantes de la misma necesidad. |
| El historial registra una consulta por referencia para los tres recursos, una mejora del rendimiento de las consultas al tablero y el cambio de estado mediante integraciones. | El producto ofrece vías distintas para localizar y actualizar el mismo trabajo. Medir una consulta individual y un cambio por recurso evita sumar cada canal. |
| El control de versiones compara campos modificados cuando otra edición se adelanta. Las tres vistas comprueban si el estado pertenece al proyecto. | Una edición de estado debe mantener la coherencia del proyecto. Conviene comprobar el estado guardado al volver a consultar el recurso. |

**Cómo contrastarlo.** En [fuentes.csv](../evidencias/funcional/fuentes.csv), TT, IT y HT apuntan a las pruebas de altas. LOG1, LOG2 y LOG3 identifican las líneas 892, 966–968 y 144 del historial de cambios. VER, TV, IV y HV remiten a las comprobaciones del backend. Son evidencias de comportamiento previsto y evolución histórica. La lectura de una prueba no demuestra que haya pasado. Una corrección histórica tampoco implica que el defecto persista en esta versión.

**Usuarios y oportunidad por validar.** Un responsable de proyecto que actualiza su instalación de Taiga podría contratar a un equipo de calidad para repetir estas operaciones antes de migrar, contrastar estados y recibir un informe de aceptación por versión. Los usuarios previstos son quienes registran tareas, clasifican incidencias y siguen historias. El responsable de la instalación sería el comprador potencial. El repositorio documenta utilidad funcional, pero no acredita demanda, ahorro ni disposición a pagar.

**Prueba de viabilidad propuesta.** En un piloto autorizado, registrar tiempo de preparación reutilizable, tiempo de ejecución y revisión por actualización, costo horario y costo de infraestructura. Comparar los mismos casos con el proceso habitual. Si el ingreso por actualización supera su costo variable, el mínimo de actualizaciones para recuperar la preparación sería el costo inicial dividido por ese margen, redondeado hacia arriba. Contrastar el precio con un posible comprador y documentar la respuesta. Sin esos datos, la viabilidad comercial queda abierta.

## 2. Frontera y reglas de conteo

El cliente de la API está fuera de la frontera y Taiga gestiona los datos dentro de ella. Se cuenta el objetivo de negocio solicitado, independientemente de cuántas funciones de Python, rutas o consultas SQL intervengan. Se parte de un proyecto configurado y de una persona con permiso para operar. La unidad es una ficha individual en el mismo proyecto.

| Tipo | Decisión de conteo |
|---|---|
| Entrada externa (EE) | Tres altas y tres cambios de estado. Crear un registro y modificar uno existente tienen efectos distintos. Las respuestas de confirmación se incluyen en la misma operación. |
| Consulta externa (CE) | Tres recuperaciones por identificador. Se proyectan los datos de la ficha y el nombre del estado. Se excluyen totales calculados, informes y agregaciones. |
| Salida externa (SE) | Ningún informe derivado independiente dentro del alcance. Se excluyen las exportaciones CSV y las notificaciones. |
| Fichero interno (FI) | Tres grupos de datos propios y una configuración común administrada en Taiga. Los catálogos dependen del proyecto y se agrupan una sola vez. |
| Fichero externo (FE) | Ningún grupo mantenido por otra aplicación en los flujos elegidos. Los catálogos se administran en el mismo producto. |

Las rutas `taiga/routers.py` (194–210) y `taiga/base/routers.py` (78–103) enlazan los recursos y las acciones. La base de la API aporta creación, lectura individual y actualización parcial en `taiga/base/api/mixins.py` (77–96, 135–148, 151–193). Los identificadores RUT, MAP, API, ALT, CON y CAM facilitan la revisión.

Se excluyen la administración de los catálogos como transacción, autenticación, adjuntos, comentarios, relaciones opcionales, trabajo en lote, importación, exportación y traslado de proyecto. Estos límites permiten contar de forma comparable los tres recursos. El volumen obtenido no sirve para dividir las líneas o los defectos de todo el backend.

### Datos considerados

- En el alta se consideran proyecto, asunto, descripción y estado. Para incidencias se añaden tipo, prioridad y severidad. Los valores opcionales se cuentan una sola vez porque el usuario puede elegirlos. Las pruebas de alta mínima documentan el comportamiento cuando se omiten.
- Para cambiar el estado se cuentan el identificador de la ruta, el estado solicitado y la versión que el cliente debe enviar. La versión permite comprobar ediciones concurrentes. Una versión anterior puede ser compatible cuando los campos modificados son disjuntos.
- Para consultar se cuentan los campos del alta, el identificador, la referencia visible, la versión y el nombre del estado. El identificador que entra y vuelve en la respuesta se cuenta una sola vez. El nombre procede de la configuración. En la ficha interna se almacena la referencia al estado.
- La configuración P-D agrupa 16 datos en siete subgrupos. Incluye el proyecto, los estados de los tres recursos y tres catálogos para clasificar incidencias. Seis valores predeterminados identifican las selecciones iniciales. El [inventario](../evidencias/funcional/inventario.csv) enumera cada campo y sus referencias.

### Criterio operativo para asignar complejidad

Un **DET** es un tipo de dato distinto de la proyección elegida. Un **FTR** es un grupo lógico de datos leído o mantenido por la transacción. Un **RET** es un subgrupo de registros reconocible dentro de un fichero. En cada transacción se consideran la ficha y la configuración compartida, lo que da dos FTR. Las llamadas técnicas internas no generan FTR adicionales.

La diapositiva 17 da los pesos de cada clase. Para hacer repetible la clasificación se fijan las siguientes bandas de trabajo. Se documentan únicamente los tipos con casos en la muestra.

| Tipo | DET bajo, intermedio y alto | FTR o RET bajo, intermedio y alto |
|---|---|---|
| EE | 1–4, 5–15, 16 o más | 1, 2, 3 o más FTR |
| CE | 1–5, 6–19, 20 o más | 1, 2–3, 4 o más FTR |
| FI | 1–19, 20–50, 51 o más | 1, 2–5, 6 o más RET |

| Banda de grupos | DET bajo | DET intermedio | DET alto |
|---|---|---|---|
| Baja | Simple | Simple | Medio |
| Intermedia | Simple | Medio | Complejo |
| Alta | Medio | Complejo | Complejo |

Por ejemplo, el alta de incidencia I-A reúne siete DET y dos FTR. Ambas bandas son intermedias, por lo que recibe cuatro puntos. La tarea T-A dispone de cuatro DET y dos FTR. La combinación baja e intermedia le otorga tres. Esa diferencia explica el punto adicional de incidencias.

## 3. Conteo sin ajustar

| Componente | Alta | Consulta | Cambio de estado | Fichero interno | UFC |
|---|---:|---:|---:|---:|---:|
| Tareas | 3 | 4 | 3 | 5 | 15 |
| Incidencias | 4 | 4 | 3 | 5 | 16 |
| Historias de usuario | 3 | 4 | 3 | 5 | 15 |
| Configuración compartida | 0 | 0 | 0 | 7 | 7 |
| **Total** | **10** | **12** | **9** | **22** | **53** |

| Tipo | Pesos simple, medio y complejo de clase | Simples | Medios | Complejos | Subtotal |
|---|---|---:|---:|---:|---:|
| EE | 3, 4, 6 | 5 | 1 | 0 | 19 |
| SE | 4, 5, 7 | 0 | 0 | 0 | 0 |
| CE | 3, 4, 6 | 0 | 3 | 0 | 12 |
| FE | 7, 10, 15 | 0 | 0 | 0 | 0 |
| FI | 5, 7, 10 | 3 | 1 | 0 | 22 |

Se conserva el orden y la asignación de pesos a ficheros **externos e internos** tal como aparecen en la diapositiva 17. El conteo sin ajustar suma cantidad por peso en las [15 combinaciones](../evidencias/funcional/matriz.csv).

**UFC = (5 × 3 + 1 × 4) + (3 × 4) + (3 × 5 + 1 × 7) = 53.**

## 4. Ajuste técnico y sensibilidad

Los factores de las diapositivas 18–19 se puntúan de 0 a 5. La escala va de ninguna influencia a esencial, con los niveles intermedios incidental, moderado, medio y significativo. Un cero indica que la condición no interviene en este escenario. La [justificación por factor](../evidencias/funcional/factores.csv) vincula las valoraciones a la fuente o al supuesto de trabajo.

| Factor | Valor | Factor | Valor |
|---|---:|---|---:|
| F1 Copias y recuperación | 0 | F8 Actualización interactiva | 5 |
| F2 Comunicación de datos | 5 | F9 Interfaces complejas | 2 |
| F3 Funciones distribuidas | 1 | F10 Procesamiento complejo | 3 |
| F4 Rendimiento | 2 | F11 Reusabilidad | 4 |
| F5 Configuración muy usada | 0 | F12 Facilidad de instalación | 2 |
| F6 Entrada interactiva | 4 | F13 Múltiples sitios | 0 |
| F7 Facilidad operativa | 2 | F14 Facilidad de cambios | 3 |

**ΣFi = 33. TCF = 0,65 + 0,01 × 33 = 0,98. PF = 53 × 0,98 = 51,94.**

El ajuste resta 1,06 puntos al conteo inicial. No es una nota de calidad. Dos flujos de tamaño semejante pueden exigir esfuerzos de prueba muy diferentes.

| Escenario alternativo | UFC | ΣFi | TCF | PF |
|---|---:|---:|---:|---:|
| Reducir cada valoración en uno, con mínimo 0 | 53 | 22 | 0,87 | 46,11 |
| Aumentar cada valoración en uno, con máximo 5 | 53 | 45 | 1,10 | 58,30 |
| Tratar P-D como un único subgrupo simple | 51 | 33 | 0,98 | 49,98 |
| Limitar el conteo de datos a las tres fichas propias y conservar las referencias a P-D | 46 | 33 | 0,98 | 45,08 |

Son escenarios separados de [sensibilidad](../evidencias/funcional/sensibilidad.csv), sin interpretación probabilística. Mantener 53 UFC como referencia ayuda a comparar revisiones sin ocultar el ajuste subjetivo. El equipo puede revisar por separado los datos de cada ficha y las puntuaciones, especialmente la frontera de P-D. Cualquier cambio requiere registrar su motivo y recalcular.

## 5. Reproducción

Desde el directorio del proyecto de evaluación, con Python 3.10 o posterior y sin instalar dependencias, ejecutar lo siguiente. Sustituir el argumento por la ruta del repositorio descomprimido.

```text
python scripts/funcional.py RUTA_RAIZ_TAIGA
```

El [script](../scripts/funcional.py) conserva la selección manual de datos y factores. Comprueba las referencias y la huella SHA-256 de 24 archivos con saltos de línea normalizados, recalcula las clases y contrasta dos sumas independientes del UFC. El argumento opcional `--destino CARPETA` permite conservar los resultados originales al repetir la medición. El [resumen para el tablero](../evidencias/funcional/resumen.json) contiene los totales. Esta reproducción verifica las operaciones aritméticas y la identidad del material analizado. El juicio sobre la frontera y la importancia de cada factor requiere revisión humana.
