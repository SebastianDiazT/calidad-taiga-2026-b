# Verificación de aportes y validación de uso

El código, los resultados y los informes iniciales se prepararon con asistencia de IA. Esta hoja permite distinguir esos materiales de las comprobaciones, decisiones y cambios personales que haga el equipo. Conservar el archivo ZIP como línea base. Registrar aportes únicamente después de ejecutarlos.

## Rúbrica y ubicación de la evidencia

| Criterio | Valor de la tabla | Evidencia que se puede mostrar | Qué falta acreditar personalmente |
|---|---:|---|---|
| C1 · Caso e impacto | 2 | Informe, p. 2, [análisis funcional](Tamano_funcional.md) y escenarios de este anexo. Necesidad documentada, usuarios, utilidad y escenario económico. | Contrastar la necesidad, el costo y la disposición a pagar si se quiere afirmar viabilidad comercial. |
| C2 · Modelo y proceso | 2 | Informe, pp. 3 a 5, [plan de calidad](Plan_de_calidad.md), [matriz](../evidencias/integracion/trazabilidad.csv). | Justificar la selección de características, pesos y umbrales. |
| C3 · Pruebas y mejora | 1 | Informe, pp. 6 a 9 y 11 a 12, resultados JUnit, [hallazgos](../evidencias/hallazgos.csv), [refactorización](Refactor.md) y [carga](Carga.md). | Reproducir el control del módulo y revisar los resultados con otro integrante. |
| C4 · Propuesta de artículo | 2 | [Estudio de mutaciones](../Articulo.pdf), pp. 1 y 2. | Verificar las referencias y adaptar el formato si el profesor entregó una plantilla. |
| C5 · Aplicación y documentación | 1 | [Tablero](../Tablero.html), código fijado, scripts y [guía de ejecución](../README.md). | Ensayar la reproducción en el equipo que se usará en la defensa. |
| C6 · Contribución | 4 | Evidencia nueva y trazable de cada integrante. | Registrar los archivos modificados, la medición y la revisión con fecha real. |
| C7 · Dominio | 4 | [Guion de defensa](Sustentacion.md) y fórmulas de los anexos. | Explicar una decisión propia, su fundamento y su límite. |
| C8 · Exposición | 4 | Modo sustentación del tablero y respuestas preparadas. | Exponer y responder en persona. |

La suma de la tabla de criterios y la página 1 dan 8 puntos grupales y 12 individuales. El encabezado de la página 2 invierte esas cifras. Esta guía usa los pesos de cada fila. La decisión de calificación corresponde al docente.

## Registro individual

Se propone una responsabilidad por módulo para organizar la revisión. Los nombres siguen el orden alfabético de los apellidos. Cambiar la distribución si los integrantes acuerdan otra. La columna de evidencia se completa con una acción propia, fecha, referencia del cambio y resultado verificable.

| Integrante | Módulo sugerido | Comprobación posible | Evidencia personal |
|---|---|---|---|
| Ccorimanya Zamata José Luis | Tareas | Recalcular CC y Halstead del selector. Documentar el cambio de 111 a 114 ramas y demostrar la consulta por referencia. | Sin registrar |
| Diaz Ticona Sebastian | Incidencias | [Contrastar las ediciones IS06 e IS07](Sebastian.md), demostrar la persistencia tras un rechazo y explicar las ocho ramas que se añadieron el 15 de diciembre. | Pruebas disponibles. Pendiente el análisis personal en Revision_personal.cmd. |
| Soncco Mamani Max Junior | Historias | Reconstruir el p95 con las 50 observaciones, revisar el caso de cierre con tareas mixtas y contrastar el CSV tras el cambio de estado. | Sin registrar |

Para dejar una contribución técnica propia, el [guion](Sustentacion.md) propone una entrada adicional distinta para cada módulo. Hacer la modificación en una copia, guardar su diferencia y salida, y explicar qué comportamiento quedó verificado. Los resultados publicados en el informe deben conservar su identificación original.

## Viabilidad de una revisión antes de actualizar

La [guía de informes de Taiga](https://community.taiga.io/t/making-csv-reports/163) explica cómo aprovechar en una hoja de cálculo los datos exportados de los tres módulos. El [reporte público sobre las historias sin épica](https://community.taiga.io/t/bug-backlog-not-displaying-user-stories-after-applying-no-epic-filter/8840) documenta una discrepancia percibida entre vistas y la respuesta del equipo. El [control de coherencia](../scripts/test_coherencia.py) ilustra qué se podría ofrecer a un administrador que evalúa una actualización. Se cambió el estado de un registro en cada módulo y se contrastó su lectura, el recuento y la exportación. Los [tres casos pasaron](../evidencias/integracion/pytest_coherencia.xml). Verificar el filtro por épica requeriría otro caso.

El posible comprador sería el responsable de una instalación gestionada internamente que necesita evidencia para decidir si actualiza. La [oferta oficial para instalaciones propias](https://taiga.io/deployment-pricing-options/) ya incluye mantenimiento y soporte. Si un contrato vigente cubre los mismos controles, se pierde parte del valor de una revisión adicional. La propuesta cobra sentido cuando el equipo requiere verificar reglas propias y conservar pruebas reutilizables.

### ¿Cuándo se recupera la preparación inicial?

Se supone un costo inicial de S/ 600, S/ 30 por hora de trabajo y S/ 40 de infraestructura por revisión. La contribución por servicio es el precio menos las horas multiplicadas por S/ 30 y menos S/ 40. Con una contribución positiva, se divide S/ 600 entre esa contribución y se redondea hacia arriba. Se varía una entrada por escenario.

| Escenario | Horas | Precio | Costo por revisión | Contribución | Revisiones para cubrir S/ 600 |
|---|---:|---:|---:|---:|---:|
| Referencia | 12 | S/ 500 | S/ 400 | S/ 100 | 6 |
| Descuento del 10 % | 12 | S/ 450 | S/ 400 | S/ 50 | 12 |
| Más trabajo de adaptación | 15 | S/ 500 | S/ 490 | S/ 10 | 60 |
| Adaptación de dos jornadas de ocho horas | 16 | S/ 500 | S/ 520 | −S/ 20 | No se recupera |
| Reutilización que ahorra dos horas | 10 | S/ 500 | S/ 340 | S/ 160 | 4 |

A S/ 500, el margen por servicio se agota con 15 horas y 20 minutos de trabajo. Conviene medir primero las horas reales de adaptación en una instalación de prueba y acordar qué flujos cubrirá la revisión. Estas cifras son supuestos académicos. Faltan presupuestos reales, costos de adquisición de clientes, impuestos y evidencia de demanda para decidir si se emprende.

## Comprobación con usuarios, si se realiza

Elegir a una persona que coordine un proyecto y otra que actualice trabajo. Explicar el objetivo, obtener su conformidad y evitar datos personales innecesarios. Usar un entorno de demostración y datos sintéticos.

1. Pedir que localicen una tarea, cambien el estado y comprueben el cambio en una exportación. Registrar el éxito sin ayuda, el tiempo y cualquier discrepancia.
2. Preguntar qué decisión toman con el recuento de estados, cómo revisan actualmente una actualización y cuánto trabajo les supone. Registrar qué resultado cambiaría su decisión de adoptar la herramienta.
3. Comparar el costo de su práctica actual con el escenario de evaluación del informe. Informar el tamaño de la muestra y separar lo dicho por participantes de las estimaciones del equipo.

| Fecha y rol anónimo | Tarea | Éxito y tiempo | Dificultad observada | Decisión y evidencia autorizada |
|---|---|---|---|---|
| Sin sesión registrada | | | | |

Esta validación queda fuera de la medición automatizada. La evidencia de laboratorio demuestra comportamiento técnico bajo condiciones controladas.
