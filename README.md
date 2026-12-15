# Evaluación de la calidad de Taiga

**Universidad Nacional de San Agustín de Arequipa · Ingeniería de Sistemas · Calidad de Software 2026-B**

Ccorimanya Zamata José Luis, Diaz Ticona Sebastian y Soncco Mamani Max Junior.

## Entrega del 15 de diciembre de 2026

La evaluación general comprende tareas, incidencias e historias de usuario. La segunda etapa profundiza en incidencias con veinte validaciones adicionales, dos controles recuperados, una variante refactorizada y una medición HTTP concurrente. El archivo original de Taiga se preserva sin cambios.

| Para qué | Dónde empezar |
|---|---|
| Consultar el trabajo del grupo | [Informe de 12 páginas](Informe_Taiga.pdf) y [tablero general](Tablero.html) |
| Preparar la parte de Diaz Ticona Sebastian | [Guía y preguntas de defensa](anexos/Sebastian.md) · [Panel de incidencias](Incidencias.html) · [Matriz de 20 pruebas](evidencias/incidencias/matriz.csv) |
| Presentar el trabajo | [Presentación](Presentacion_Taiga.pdf) ([PowerPoint](Presentacion_Taiga.pptx)) y [artículo, versión 2](Articulo_v2.pdf) |
| Preparar la parte de Soncco Mamani Max Junior | [Ediciones simultáneas y mutantes por reglas](aportes/max/README.md) · Tema 6 del [tablero](Tablero.html) · [Corrección propuesta](aportes/max/correccion.patch) |
| Demostrar la API en vivo | Abrir `Iniciar_demo.cmd` en Windows con el entorno preparado. [Instrucciones y resultados](anexos/Demo.md) |
| Hacer una revisión propia | Abrir `Revision_personal.cmd`. Los resultados se guardan en una carpeta nueva dentro de `ensayos/`. |
| Revisar la mejora propuesta | [Refactorización](anexos/Refactor.md) · [Parche](evidencias/refactor/issues.diff) · [Prueba de carga](anexos/Carga.md) |

Desde GitHub descarga el proyecto completo con **Code → Download ZIP**, extráelo y abre los HTML con un navegador. En el equipo de desarrollo la demo ya tiene un entorno de ejecución junto a la carpeta del proyecto. El ZIP transporta el código y los resultados. En otro equipo se preparan las dependencias una vez.

### Preparación rápida de la demo en otra computadora

En Windows de 64 bits con Python 3.10 y acceso a PyPI, extrae el proyecto en una ruta corta. Abre PowerShell junto al README y ejecuta estos comandos. La primera instalación necesita internet. No se requiere instalar PostgreSQL por separado.

~~~powershell
py -3.10 -m venv ../venv_taiga
& "../venv_taiga/Scripts/python.exe" -m pip install -r scripts/requirements-api.txt
& ".\Iniciar_demo.cmd"
~~~

El lanzador abre una página local después de aplicar las migraciones. Usa **Cerrar sesión** al terminar para descartar la base. El [registro de los seis pasos](evidencias/demo/recorrido.json) y la [captura](evidencias/demo/validaciones.png) permiten explicar la corrida guardada sin iniciar la aplicación.

### Resultados de incidencias

El 15 de diciembre se repitieron 55 casos sobre el original y se añadieron 22. Pasaron 77/77 en ambas versiones. La cobertura del original pasó de 74/116 a 82/116 ramas. La variante tiene 76/110 ramas cubiertas y redujo la complejidad de un método de 11 a 4. En carga se observaron 300 lecturas correctas y un p95 de 937,08 ms con diez clientes. Mantener separados estos resultados del corte general de 188 pruebas. Los 55 casos de referencia ya aparecían en ese corte.

El [flujo de GitHub Actions](.github/workflows/calidad.yml) comprueba las evidencias con cada cambio de la rama principal o solicitud de incorporación. La ejecución manual con la opción `integrar` repite la API y el autoensayo en Windows. Las salidas de esa ejecución se descargan como artefacto y no se escriben en la rama. La etiqueta `referencia-2026-12-14` conserva la entrega previa. La etiqueta del proyecto es independiente del commit del código de Taiga evaluado.

## Abrir la entrega

Descomprimir el ZIP completo en una carpeta de ruta corta, por ejemplo `C:\CaS`. Abrir [Tablero.html](Tablero.html) en Edge, Chrome o Firefox. Los datos están incorporados en el HTML. No se necesita servidor, internet ni instalar dependencias para exponer. Conservar los subdirectorios para que funcionen los enlaces a las evidencias.

- [Informe técnico de doce páginas](Informe_Taiga.pdf). Caso, método, resultados, análisis de fallos, decisión de aceptación y estudio de incidencias.
- [Propuesta de artículo](Articulo.pdf). Comparación de dos conjuntos con cobertura total de las mismas 58 ramas y distinta sensibilidad a mutaciones.
- [Plan de calidad](anexos/Plan_de_calidad.md) y [trazabilidad](evidencias/integracion/trazabilidad.csv). Criterios de aceptación y 18 casos con su resultado.
- [Método estático](anexos/Metodo_estatico.md), [tamaño funcional](anexos/Tamano_funcional.md) y [ensayo aislado](anexos/Pruebas_aisladas.md). Definiciones, fórmulas, selección y límites.
- [Hallazgos](evidencias/hallazgos.csv) y [lectura de la integración](anexos/Integracion.md). Diferencias entre ejecuciones y controles independientes.
- [Aporte de ediciones simultáneas y mutantes automáticos](aportes/max/README.md). Estudio posterior al informe, con su corrección propuesta. Se presenta aparte de las cifras originales.
- [Guion de sustentación](anexos/Sustentacion.md) y [revisión del equipo](anexos/Revision_equipo.md). Preparación individual y validaciones que requieren personas.

**Demostración de dos minutos.** En el tablero, activar «Modo sustentación». Usar las flechas para pasar por los seis temas, 0 para el total y 1, 2 o 3 para los módulos. En el experimento de mutaciones pulsar «Ver sin by_ref». La cobertura permanece en 58/58 y la detección baja de 32/32 a 29/32. Restablecer las pruebas. Pasar a la integración para contrastar ese experimento con las 358/596 ramas cubiertas en los paquetes completos. Esc sale de la presentación.

## Qué se evaluó

La revisión [ac6755f](https://github.com/taigaio/taiga-back/tree/ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3) se incluye sin cambios en [taiga-base.zip](taiga-base.zip), junto con la licencia y los avisos de su proyecto de origen. El [registro de procedencia](evidencias/repositorio.json) conserva la URL, el identificador de la revisión, la huella de la descarga y el conteo de estrellas consultado. El trabajo incorpora pruebas y herramientas externas a Taiga. No cambia el código del producto.

| Estudio | Alcance y resultado |
|---|---|
| Estático | 527 archivos Python de producción en el paquete taiga. La selección de 34 archivos tiene 5 247 LOC, 236 funciones y 10 con complejidad superior a 10. |
| Tamaño funcional | Estimación académica de 51,94 PF ajustados para nueve operaciones. |
| Integración | 170/170 casos originales y 188/188 en el conjunto ampliado. Las 18 incorporaciones se incluyen en las 188. Cobertura de ramas de 355/596 a 358/596. |
| Controles posteriores | Dos pruebas de propietarios sin elementos y tres pruebas de coherencia entre ficha, filtros y exportación. Se registran por separado. |
| Rendimiento | 150 lecturas locales correctas. Cada recurso cumplió el criterio de p95 de hasta 250 ms. No es una prueba de carga de producción. |
| Caja blanca | Nueve funciones, tres conjuntos de casos y 32 mutaciones artificiales dirigidas. |

## Verificar los resultados sin instalar bibliotecas

Desde la carpeta que contiene este archivo, con Python 3.10 o posterior, ejecutar el siguiente comando. Calcula las huellas de los 527 archivos, contrasta métricas, JUnit, tiempos y paneles, y vuelve a probar en memoria las 243 combinaciones aisladas de la refactorización. La auditoría no inicia un servidor.

```powershell
python scripts/auditar.py
```

## Reproducir en Windows

Los comandos siguientes son para una **copia de trabajo** del paquete. Los scripts vuelven a generar resultados en sus propias carpetas. Guardar por separado la entrega inicial. El laboratorio original usó Windows 11 de 64 bits, Python 3.12.14 para el análisis y Python 3.10.19 para Taiga. No hace falta un servidor de bases de datos preinstalado.

### 1. Código y mediciones estáticas

Se necesita acceso a PyPI para instalar las dependencias en entornos nuevos. Si se cuenta con el lanzador de Python en Windows, usar los comandos de PowerShell. Se puede sustituir `py -3.12` o `py -3.10` por la ruta de la versión correspondiente. El directorio `../fuente_cas` debe ser nuevo para que el script no escriba sobre un repositorio ya existente.

```powershell
py -3.12 scripts/verificar.py --extraer ../fuente_cas
$raiz = "../fuente_cas/taiga-back-ac6755fa83cbeab3e713d4bccaa2530d3fe7e4f3"
py -3.12 -m venv ../venv_medicion
$medir = "../venv_medicion/Scripts/python.exe"
& $medir -m pip install -r scripts/requirements-analisis.txt
& $medir scripts/estaticas.py $raiz
& $medir scripts/funcional.py $raiz
& $medir scripts/aisladas.py $raiz
```

Estos tres comandos ejecutan el análisis estático, comprueban el inventario y los supuestos del cálculo funcional y repiten las pruebas aisladas. El conteo funcional parte de decisiones de clasificación que deben justificarse con el anexo. No se infiere automáticamente del número de rutas.

### 2. Aplicación y pruebas con PostgreSQL

En la misma ventana, usar otro entorno para conservar las versiones de Taiga y su herramienta de cobertura. Los comandos de instalación se basan en los archivos requirements del proyecto y sus pruebas. El ejecutor emplea los binarios de [pgserver 0.1.4](https://pypi.org/project/pgserver/0.1.4/), una contraseña aleatoria y un puerto de 127.0.0.1. Inicia un clúster privado en una carpeta temporal y lo cierra al finalizar. Nunca utiliza la base de una instalación existente.

```powershell
py -3.10 -m venv ../venv_taiga
$api = "../venv_taiga/Scripts/python.exe"
& $api -m pip install -r scripts/requirements-api.txt
& $api scripts/integracion.py $raiz --comprobar
& $api scripts/integracion.py $raiz
& $api scripts/integracion.py $raiz --control
& $api scripts/integracion.py $raiz --coherencia
```

La primera opción ejecuta una prueba de arranque. La ejecución principal incluye las migraciones, las dos baterías con medición de cobertura y la fase de tiempos. En el equipo de referencia necesitó alrededor de 21 minutos. Los dos últimos comandos son controles independientes. Las lecturas temporales, el orden de las pruebas y algunas ramas pueden variar entre ejecuciones. Conservar los datos de cada ejecución sin mezclar entornos. El cliente Django prueba vistas y persistencia sin abrir un servicio web al exterior.

### 3. Generar y comprobar los resultados

```powershell
& $medir scripts/resumir_api.py
& $medir scripts/tablero.py
& $medir scripts/panel_incidencias.py
& $medir scripts/auditar.py
& $medir scripts/publicar.py
```

Para recalcular los paneles y el resumen desde las evidencias guardadas bastan los cuatro primeros comandos con Python estándar. El generador PDF usa ReportLab, las fuentes de Windows y los resultados de este estudio. La narrativa y las decisiones de los documentos corresponden a los cortes publicados. Revisarlas antes de publicar otro corte. Los archivos XML de pytest conservan el identificador del caso, su estado, su fecha de ejecución y su duración. Se sustituyó el nombre del equipo por «laboratorio» en las copias distribuidas.

## Alcance académico

Las reglas provienen de la rúbrica del trabajo final, el sílabo y los ejemplos del curso. Los umbrales de laboratorio, la frontera funcional y el escenario de costos son decisiones explícitas del estudio. El material técnico se preparó con asistencia de IA. Para la evaluación individual se necesitan aportes propios verificables, dominio del método y exposición de cada persona. Las revisiones entre compañeros, las entrevistas y la viabilidad comercial no se dan por realizadas.
