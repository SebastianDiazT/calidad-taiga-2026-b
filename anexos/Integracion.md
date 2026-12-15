# Pruebas de integración y resolución de hallazgos

## Ejecuciones que se pueden distinguir en los XML

| Conjunto | Ejecución y fecha | Resultado | Interpretación |
|---|---|---|---|
| Referencia | [JUnit de referencia](../evidencias/integracion/pytest_antes.xml) · 13/12 | 170 de 170 | Selección original de tres archivos de integración. |
| Ampliación | [JUnit ampliado](../evidencias/integracion/pytest_despues.xml) · 13/12 | 188 de 188 | Mismos 170 más 18 contratos del estudio. Se verificó la identidad de las pruebas originales. |
| Latencias | [JUnit de tiempos](../evidencias/integracion/pytest_rendimiento.xml) · 13/12 | 3 de 3 | Cada caso ejecuta cinco calentamientos y cincuenta consultas medidas. |
| Propietarios | [JUnit de control](../evidencias/integracion/pytest_control.xml) · 14/12 | 2 de 2 | Tareas e incidencias. Se ejercitan dos destinos que no reaparecieron en la ampliación. |
| Coherencia | [JUnit de coherencia](../evidencias/integracion/pytest_coherencia.xml) · 14/12 | 3 de 3 | Un flujo completo por recurso tras editar el estado. |

Las fechas corresponden a diciembre de 2026, hora de Lima. Estas cantidades se solapan o sirven a preguntas distintas. No se suman como pruebas independientes. Para identificar el origen de los resultados, revisar [pruebas.csv](../evidencias/integracion/pruebas.csv) y [trazabilidad.csv](../evidencias/integracion/trazabilidad.csv).

## Evidencias por módulo

| Módulo | Pruebas aprobadas antes y después | Sentencias ejecutadas | Ramas recorridas | p95 por GET |
|---|---|---|---|---|
| Tareas | 51 y 57 | 678 y 684 de 741 | 111 y 114 de 154 | 53,89 ms |
| Incidencias | 49 y 55 | 540 y 541 de 628 | 73 y 73 de 116 | 44,62 ms |
| Historias de usuario | 70 y 76 | 1 031 y 1 031 de 1 344 | 171 y 171 de 326 | 63,69 ms |
| Conjunto | 170 y 188 | 2 249 y 2 256 de 2 713 | 355 y 358 de 596 | 60,84 ms |

Se empleó el cliente de pruebas de Django con el mecanismo de sesión de las pruebas de Taiga, datos sintéticos, un administrador y PostgreSQL 16.2. El cliente realiza llamadas a las vistas con persistencia real sin medir tráfico externo, un navegador o un inicio de sesión de producción. Se desactivó la telemetría y se configuraron en memoria los servicios de pruebas de correo y mensajería. No se habilitó un servicio de Taiga público.

### Qué explica el cambio de cobertura

La [diferencia de ramas](../evidencias/integracion/cambios_ramas.csv) compara los pares de líneas de origen y destino de ambos JSON. Se mantuvo el mismo conjunto de 34 archivos. La cobertura varió en 100 × (358 − 355) / 596 = **0,5034 puntos porcentuales**. Se usan los conteos para evitar el error que produciría restar cifras ya redondeadas. Al sumar por módulo se obtienen las mismas 596 ramas medibles.

- Tareas añadió cuatro destinos y dejó de recorrer uno. Entre los nuevos se encuentran la selección del serializador de detalle y el manejo del cambio de orden.
- Incidencias añadió un destino de selección del serializador y dejó de recorrer otro del cálculo de propietarios. El valor global de este módulo se mantuvo en 73. El caso muestra por qué un conteo agregado puede ocultar cambios en los caminos recorridos.
- Historias de usuario mantuvo el conjunto de ramas en ambas ejecuciones. La prueba adicional comprueba valores y decisiones de negocio aunque no añada destinos de línea.

No se aisló la causa exacta de la variación entre las dos ejecuciones. No se atribuye cada rama nueva exclusivamente a los casos añadidos. La evolución de las pruebas de referencia se comprueba por la identidad de los casos, no por el número bruto de ramas.

### Control posterior de propietarios

En [tareas, líneas 485 a 486](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/tasks/services.py#L485-L486) y [en incidencias, líneas 516 a 517](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/issues/services.py#L516-L517) el filtro descarta miembros con un contador igual a cero. Para ejercitar esa condición se añadió al proyecto un segundo miembro sin elementos propios. Se comprobó que el propietario real figurase con uno y que el otro miembro no apareciera entre los propietarios.

Los destinos 486 a 485 de tareas y 517 a 516 de incidencias aparecen en [la cobertura de control](../evidencias/integracion/cobertura_control.json). La revisión automática comprueba la intersección de estas ramas con las dos ausentes. El resultado no altera la tasa principal de 358/596. Es recomendable incorporar ambos casos a la siguiente regresión.

### Control posterior de coherencia

El [ensayo de coherencia](../scripts/test_coherencia.py) usa la misma ficha en las tres comprobaciones de cada recurso. Crea con el estado inicial, edita el estado con la versión vigente y comprueba que la nueva lectura devuelve el estado final. Verifica que el contador inicial sea cero y el final sea uno. Abre el CSV y comprueba el identificador, el asunto con tilde y coma y el nombre del estado final. Las tres ejecuciones pasaron.

## Clasificación de hallazgos

Se conserva el [registro de hallazgos](../evidencias/hallazgos.csv). Las incidencias de instalación y procesamiento se resolvieron sin cambiar el producto. Un ensayo sin migraciones omitió la función SQL creada por la [migración 0046](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/migrations/0046_triggers_to_update_tags_colors.py). Las tres verificaciones de filtros se aprobaron al usar el esquema correcto. Los XML registraron cero rechazos inesperados, errores u omisiones en las ejecuciones finales. Las advertencias de la herramienta no se clasificaron automáticamente como defectos del producto.

No se confirmó una causa defectuosa única en el código de los tres módulos dentro de este alcance. La densidad observada es 0 defectos confirmados por 5,247 KLOC. No se hizo un censo histórico de incidencias de producción y no se ha estimado la tasa de defectos latentes. El desempeño observado se limita al laboratorio. No se pueden derivar del ensayo un MTBF, un MTTR ni porcentajes de disponibilidad en producción.
