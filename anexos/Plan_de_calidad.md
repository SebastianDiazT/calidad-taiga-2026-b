# Plan de calidad para la evaluación de Taiga

**Decisión que debe respaldar el estudio.** Determinar si las operaciones de tareas, incidencias e historias de usuario cumplen los criterios del laboratorio y si ampliar las pruebas mejora la detección de problemas. La decisión se limita a la versión y los escenarios analizados. Autorizar un despliegue real exigiría evidencias adicionales.

**Alcance.** El [registro de procedencia](../evidencias/repositorio.json) fija el commit `ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3`. El análisis estático contextualiza los tres módulos dentro del backend. El conteo funcional considera nueve operaciones. La integración añade controles de exportación, filtros y versión. Las pruebas aisladas examinan decisiones concretas del código. Cada medición conserva su propia población.

Los criterios de este plan son propuestas del estudio. Los resultados proceden de los archivos de ejecución. El plan no acredita por sí mismo que se hayan realizado revisiones humanas, entrevistas o aprobaciones.

## 1. Objetivos, preguntas y medidas

Se adapta el método GQM de la clase de métricas. Cada objetivo de calidad se vincula con una pregunta, su medida y una regla de decisión. El modelo de producto de ISO/IEC 25010 orienta la selección de atributos.

| Objetivo y pregunta | Medida reproducible | Criterio del estudio |
|---|---|---|
| **G1. Adecuación funcional.** ¿Cada recurso cumple el comportamiento acordado? | Por módulo, requisitos aprobados / 6. Se asigna una prueba de contrato por requisito. | 6/6 en cada módulo y 18/18 en conjunto. Una omisión deja el requisito sin comprobar. |
| **G2. Eficiencia de desempeño.** ¿La lectura devuelve la ficha correcta dentro del límite local? | Por módulo, p95 de 50 lecturas GET en serie y número de respuestas incorrectas. | p95 ≤ 250 ms y 0/50 respuestas incorrectas en cada módulo. |
| **G3. Mantenibilidad y facilidad de prueba.** ¿Los 18 casos nuevos recorren ramas adicionales sin regresiones? | Diferencia entre las ramas cubiertas después y antes, en los mismos archivos y con igual denominador. Regresiones identificadas por módulo y nombre de prueba. | Ganancia neta global de al menos una rama, cero regresiones y los mismos casos originales en ambas ejecuciones. Desglosar también por módulo. |
| **G4. Capacidad de detección.** ¿Las pruebas aisladas distinguen cambios deliberados de comportamiento? | Mutantes detectados / mutantes preparados, con idénticos cambios antes y después. Contrastar la cobertura de ramas. | Aumentar la detección manteniendo aprobados los casos sobre el código original. Examinar cada mutante que sobreviva. |
| **G5. Analizabilidad.** ¿Qué funciones requieren revisión dirigida? | Número y proporción de funciones con complejidad ciclomática mayor que 10 en cada módulo. | Priorizar cada función que supere 10. El umbral orienta la revisión y por sí solo no rechaza el producto. |

**Regla conjunta.** Comunicar por separado la conformidad funcional, el desempeño y la mejora del conjunto de pruebas. Una ganancia de cobertura no compensa una función incorrecta. Si faltan muestras, hay una ejecución interrumpida o los denominadores cambian, registrar «no evaluable» y repetir antes de decidir. Si un valor incumple su criterio, comunicar el incumplimiento aunque las demás mediciones sean favorables.

## 2. Protocolo de verificación

**Ampliación para incidencias del 15 de diciembre.** Conservar en la nueva referencia los 49 casos originales y los seis contratos. Ejecutar los dos controles complementarios y los [20 criterios IS01–IS20](../scripts/criterios_incidencias.py) en el módulo original y después en la variante. Se exige que pasen los mismos 77 casos y que los códigos HTTP y las poscondiciones de los veinte coincidan con lo esperado. Comparar cobertura de ramas entre las corridas de 55 y 77 casos del mismo código. El cambio de complejidad solo se acepta como candidato a revisión si pasan también los 243 escenarios aislados y se conserva el orden de validación. El [ensayo HTTP concurrente](Carga.md) verifica cero errores de contenido por nivel y registra la variación de los tiempos. No se fijó un umbral temporal para uso concurrente.

**Contrato de la API.** El [código de los casos adicionales](../scripts/test_flujos.py) crea datos sintéticos con una persona administradora, un proyecto y dos estados. La letra identifica tareas (T), incidencias (I) o historias de usuario (U). El número identifica la comprobación. Por ejemplo, I-03 corresponde al cambio de estado de una incidencia.

| Terminación | Operación | Resultado esperado |
|---|---|---|
| 01 | Alta | HTTP 201, identificador positivo, proyecto correcto, asunto conservado y estado inicial. |
| 02 | Detalle | HTTP 200 y coincidencia de identificador, asunto y estado inicial. |
| 03 | Cambio de estado | HTTP 200. Una lectura posterior recupera el estado final y una versión superior a la inicial. |
| 04 | Exportación CSV | HTTP 200 y una fila con el identificador y el asunto original, incluida la coma y la tilde. |
| 05 | Conteo de filtros | HTTP 200. El estado inicial tiene un elemento y el final tiene cero. |
| 06 | Edición sin versión | HTTP 400 con indicación de versión. El registro conserva el estado inicial. El rechazo esperado cuenta como acierto. |

**Comparación de integración.** La primera ejecución incluye `tests/integration/test_tasks.py`, `test_issues.py` y `test_userstories.py`. La segunda repite los tres archivos y añade los 18 casos de contrato. Se mantiene el código de Taiga. El [ejecutor](../scripts/integracion.py) usa PostgreSQL temporal y mide las ramas de los tres paquetes, excluidas las migraciones. Conservar los informes JUnit y los JSON de cobertura de ambas fases.

Una regresión es una prueba original aprobada en la primera ejecución que falla o produce un error en la segunda. Comparar las identidades, revisar aparte las omisiones y registrar los fallos previos. Si un caso antes aprobado se omite o desaparece, no se puede acreditar ausencia de regresiones para ese caso. Calcular la variación en puntos porcentuales como `100 × (ramas finales cubiertas − ramas iniciales cubiertas) / ramas medibles`. En el total se suman los conteos antes de dividir.

**Desempeño.** El cliente interno de Django ejecuta cinco lecturas de calentamiento por módulo. Las siguientes 50 entran en la medición, incluidas las incorrectas. Ordenar de menor a mayor y tomar la posición 48, que corresponde al entero superior de 0,95 × 50. Una lectura correcta exige HTTP 200, identificador y asunto esperados. Contrastar el valor sin redondear con el límite. Las 150 lecturas permiten describir el conjunto, pero la decisión se toma por módulo. El ensayo no mide tránsito por Internet, uso concurrente ni tiempos del navegador.

**Contraste con evidencias disponibles.** El [resumen estático](../evidencias/estaticas/resumen.json) identifica 10 de 236 funciones con complejidad superior a 10 en los tres módulos. El [ensayo aislado](../evidencias/aisladas/resumen.json) pasó de 29/58 a 58/58 ramas y de 6/32 a 32/32 mutantes detectados. Al retirar tres casos de consulta por referencia, se mantuvieron las 58 ramas y se detectaron 29 mutantes. Esto justifica conservar los tres casos. Los resultados de integración se evalúan por separado en `evidencias/integracion/`, mediante [el cálculo de indicadores](../scripts/resumir_api.py).

## 3. Control del proceso y responsabilidades

El equipo adapta los procesos de ISO/IEC/IEEE 12207 que respaldan la decisión. La siguiente distribución es una propuesta para tres integrantes. Cada responsable debe poder reproducir sus resultados, señalar una limitación y explicar la decisión que tomó.

| Responsable propuesto | Evidencia a su cargo | Revisión cruzada |
|---|---|---|
| Tareas | Casos T-01 a T-06, integridad del inventario y versiones. | Repite una comprobación de incidencias. |
| Incidencias | Casos I-01 a I-06, contraste de fallos y revisión de defectos únicos. | Recalcula el p95 de historias desde las muestras. |
| Historias de usuario | Casos U-01 a U-06, comparación de ramas y rendimiento. | Comprueba la trazabilidad de una prueba de tareas. |

### Secuencia de control

1. **Definición de requisitos.** Acordar la necesidad con usuarios representativos, identificar riesgos y documentar los resultados esperados. La verificación técnica se contrasta con el contrato. La validación del uso previsto requiere una evaluación real con usuarios.
2. **Gestión de configuración.** Contrastar el commit y la huella del archivo comprimido con el registro de procedencia. Guardar versión de herramientas, configuración, revisión de los scripts y datos sintéticos. Archivar las salidas previas antes de ejecutar de nuevo.
3. **Verificación y medición.** Ejecutar las dos fases y la medición de tiempos por separado. Vincular cada requisito con el nombre de prueba, versión, resultado, archivo y decisión. Contrastar `trazabilidad.csv` con `pytest_despues.xml` y `cobertura_por_archivo.csv` con los JSON de cada fase.
4. **Aseguramiento y mejora.** Ante un fallo, registrar datos de reproducción, resultado esperado y observado, impacto, responsable y evidencia. Separar problemas del entorno y duplicados. Cerrar un defecto solo al comprobar la corrección y repetir la regresión. Enlazar el registro revisado con la versión correspondiente.

| Riesgo | Control y respuesta |
|---|---|
| Una media global oculta un módulo lento. | Revisar las tres distribuciones y conservar todas las muestras. Repetir bajo condiciones documentadas si aparece interferencia. |
| Aumenta la cobertura sin detectar errores. | Mantener el contraste con mutaciones y revisar las aserciones. Separar mutantes artificiales de defectos del producto. |
| Cambian muestras o versiones entre ejecuciones. | Detener la comparación, restablecer la referencia y repetir las dos fases. |
| Se atribuye al equipo una revisión que no ocurrió. | Registrar revisor, fecha efectiva, evidencia consultada y decisión únicamente tras la revisión. |

**Relación con otros modelos.** McCall ayuda a interpretar corrección y eficiencia durante la operación, y mantenibilidad y facilidad de prueba durante la revisión. CMMI aporta prácticas de medición, gestión de configuración y aseguramiento del proceso. Una revisión inspirada en SCAMPI C puede localizar brechas preguntando quién verificó cada evidencia, cómo y cuándo. No se atribuye un nivel de madurez a Taiga ni se declara conformidad o certificación.

**Base docente.** Métricas, diapositivas 10 y 12–14. Calidad de producto, 8–13 y 17–18. ISO 12207, 8 y 19–28, según posición en el archivo. CMMI, 33–35. SCAMPI, 11 y 23–24. Los umbrales del laboratorio son decisiones del estudio y no provienen de los ejemplos simulados de clase.
