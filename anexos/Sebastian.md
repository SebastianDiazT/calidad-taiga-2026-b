# Incidencias · Guía para Diaz Ticona Sebastian

**Pregunta de la sustentación.** Dos personas abren la misma incidencia. Si ambas guardan una edición, ¿se pierde el primer cambio? En el entorno de prueba se simularon dos ediciones sucesivas que partieron de la misma versión. Se comprobó que el resultado dependía del campo que modificaba la segunda edición.

[Abrir el panel de incidencias](../Incidencias.html) · [Informe, páginas 11 y 12](../Informe_Taiga.pdf) · [Matriz de 20 casos](../evidencias/incidencias/matriz.csv) · [Código de las pruebas](../scripts/test_incidencias.py)

## Qué se verificó

| Objetivo de calidad | Decisión | Evidencia |
|---|---|---|
| Adecuación funcional | Las respuestas HTTP deben coincidir con el contrato y los cambios aceptados deben persistir. Un rechazo debe dejar intactos los campos comprobados. | Los 20 casos pasaron en [el original](../evidencias/incidencias/ampliada.xml) y en [la variante](../evidencias/incidencias/variante.xml). |
| Capacidad de prueba | Aumentar el recorrido de ramas manteniendo todos los casos de referencia aprobados. | Se ejecutaron ocho ramas adicionales del original y se conservaron las 74 iniciales. [Diferencias por archivo](../evidencias/incidencias/caminos.csv). |
| Analizabilidad | Reducir la complejidad de la validación sin cambiar los resultados observados. | La función pasó de 11 a 4. Pasaron 77 casos por versión y se contrastaron aparte [243 escenarios aislados](Refactor.md). |
| Eficiencia | Comparar p95 y consultas por segundo con una, cinco y diez sesiones. | Las 300 consultas fueron correctas. Con diez sesiones el p95 alcanzó 937,08 ms. [Ensayo de carga](Carga.md). |

La ejecución de integración empleó la configuración de pruebas de Taiga, un usuario administrador sintético y PostgreSQL local con migraciones. Las peticiones recorren vistas Django y usan datos persistidos durante cada prueba. La identidad de la sesión se prepara con la utilidad de pruebas del repositorio. Quedaron fuera la autenticación de producción, las pruebas con usuarios finales y el resto de los módulos.

## Cómo explicar una regla de negocio

**IS06, conflicto de asunto.** Se guarda un asunto con la versión inicial y se verifica que la versión subió una unidad. La segunda solicitud intenta cambiar ese mismo campo con la versión anterior. Se espera HTTP 400 y una indicación sobre la versión. La prueba vuelve a leer la fila desde el modelo y comprueba que se conservó la primera edición.

**IS07, campos diferentes.** Se repite la edición del asunto y se usa la versión inicial para cambiar solo el estado. Taiga permite la operación en este escenario. Se exige HTTP 200, asunto de la primera edición, estado nuevo y dos incrementos de versión. La lógica de referencia está en [OCCResourceMixin](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/occ/mixins.py). Los casos simulan ediciones desactualizadas en secuencia. Las pruebas de carga solo realizaron lecturas.

**IS13 a IS20, catálogos del proyecto.** Se validan las cinco relaciones de una incidencia y el mensaje de la primera inconsistencia. Se verifica que el rechazo conserve los datos y que pueda retirarse un sprint asignado. En el [parche experimental](../evidencias/refactor/issues.diff) se recorren las reglas en un orden definido. La prueba IS19 fallaría si el primer mensaje ya no correspondiera al sprint.

## Cómo defender las cifras

| Ejecución del 15 de diciembre | Casos | Sentencias | Ramas | Cobertura de ramas |
|---|---:|---:|---:|---:|
| Original de referencia | 55/55 | 541/628 | 74/116 | 63,79 % |
| Original con ampliación | 77/77 | 549/628 | 82/116 | 70,69 % |
| Variante con ampliación | 77/77 | 544/623 | 76/110 | 69,09 % |

- **¿De dónde salen 77?** Los 49 casos originales de incidencias y los seis contratos previos dan 55. Se incorporan dos controles previos y 20 casos nuevos. Las 188 pruebas conjuntas del primer estudio incluyen los 55 de referencia. Sumarlos otra vez duplicaría casos.
- **¿Por qué antes figuraban 73 ramas?** En la ejecución conjunta del 13 de diciembre se cubrieron 73. Al repetir los mismos 55 casos de incidencias de forma independiente el día 15 se cubrieron 74. No se aisló la causa. Para medir la mejora se compararon las dos ejecuciones del día 15 sobre el mismo código. El resultado es 100 × (82 − 74) / 116 = 6,90 puntos porcentuales.
- **¿Qué ocho ramas se añadieron?** Cinco caminos de rechazo en la validación, uno al quitar la fecha de cierre y dos asociados al cambio de sprint. El [registro de caminos](../evidencias/incidencias/caminos.csv) indica las líneas de origen y destino.
- **¿Por qué baja el porcentaje en la variante?** Cambió la estructura de decisiones. En las dos pruebas ampliadas quedan 34 ramas sin recorrer. La comparación de comportamiento se basa en la identidad y el resultado de los 77 casos, los 20 contratos adicionales y los escenarios aislados. No demuestra equivalencia universal.
- **¿Qué se corrigió realmente?** Durante el ensayo inicial se esperaba por error que los mensajes de IS10 e IS11 estuvieran dentro de un objeto. La implementación [ByRefMixin](https://github.com/taigaio/taiga-back/blob/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3/taiga/projects/mixins/by_ref.py) entrega texto. Se ajustó la prueba para exigir el mensaje exacto en inglés y el mismo HTTP 400. Fue una corrección del ensayo. No se contó como defecto de Taiga.

## Guion de dos minutos

1. **0–25 s.** Presentar el riesgo de perder una edición. Abrir el panel, buscar IS06 y explicar por qué un HTTP 400 puede ser un acierto. Contrastar con IS07.
2. **25–65 s.** Tener la [demostración](Demo.md) ya iniciada. Crear la incidencia, consultarla y omitir la versión. Señalar que se mantiene la versión 1. Enviar el cambio correcto y comprobar la versión 2, los filtros y el CSV. Es otro caso de versión, I-06, distinto de IS06.
3. **65–95 s.** Explicar los 55 y 77 casos, las ocho ramas y el cambio de complejidad. Mostrar la [matriz](../evidencias/incidencias/matriz.csv) y una entrada del [JUnit](../evidencias/incidencias/ampliada.xml).
4. **95–120 s.** Recomendar conservar la ampliación y revisar el parche antes de integrarlo. Advertir que las lecturas bajo carga fueron correctas, aunque más lentas con diez clientes. Una sola serie local no demuestra capacidad de producción.

## Cómo registrar tu propio aporte

En el equipo preparado abre [Revision_personal.cmd](../Revision_personal.cmd). Escribe tu nombre, elige un caso, adelanta el resultado esperado y espera la ejecución de las 20 pruebas sobre una extracción nueva. Explica con tus palabras la decisión y una mejora posible. La sesión crea una carpeta con fecha dentro de `ensayos/`, con `Revision.md`, el XML, la cobertura y la huella del XML. No reemplaza los resultados publicados.

Para documentar un cambio propio, trabaja en una copia o rama, añade una comprobación que puedas justificar y conserva la diferencia y los resultados. Un compañero puede contrastar la predicción con el XML y registrar su revisión. Los archivos personales se excluyen de Git por defecto. Revisa su contenido antes de compartirlos. La evidencia preparada con IA sirve para practicar y reproducir el análisis. Acreditar la contribución personal requiere que tú realices y expliques la revisión.

## Repetir la comparación completa

Desde la raíz del proyecto con el entorno preparado de Windows, usa un destino nuevo. Las tres fases tardaron cerca de seis minutos en el equipo de referencia. Los comandos dejan la entrega intacta.

~~~powershell
$api = "../venv_taiga/Scripts/python.exe"
if (Test-Path -LiteralPath "../._taiga/Scripts/python.exe") { $api = "../._taiga/Scripts/python.exe" }
& $api scripts/ejecutar_incidencias.py --salida ensayos/repeticion
& $api scripts/verificar_incidencias.py --datos ensayos/repeticion
~~~

Para un ensayo rápido solo con los 20 casos nuevos, ejecuta `& $api scripts/ejecutar_incidencias.py --rapido --salida ensayos/rapido`. Los XML y JSON están dentro del destino elegido. La verificación del corte publicado se ejecuta con `python scripts/auditar.py`.

