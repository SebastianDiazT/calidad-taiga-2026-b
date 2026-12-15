# Evaluación de la calidad de Taiga

**Universidad Nacional de San Agustín de Arequipa · Ingeniería de Sistemas · Calidad de Software 2026-B**

Ccorimanya Zamata José Luis, Diaz Ticona Sebastian y Soncco Mamani Max Junior.

## Abrir la entrega

Descomprimir el ZIP completo en una carpeta de ruta corta, por ejemplo `C:\CaS`. Abrir [Tablero.html](Tablero.html) en Edge, Chrome o Firefox. Los datos están incorporados en el HTML. No se necesita servidor, internet ni instalar dependencias para exponer. Conservar los subdirectorios para que funcionen los enlaces a las evidencias.

- [Informe técnico de diez páginas](Informe_Taiga.pdf). Caso, método, resultados, análisis de fallos y decisión de aceptación.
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

Desde la carpeta que contiene este archivo, con Python 3.10 o posterior, ejecutar el siguiente comando. Solo lee el ZIP y los informes. Calcula las huellas de los 527 archivos, contrasta las métricas y verifica JUnit, los tiempos y el tablero.

```powershell
python scripts/verificar.py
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
& $medir scripts/verificar.py
& $medir scripts/publicar.py
```

Para recalcular el resumen o el tablero exclusivamente desde las evidencias guardadas bastan los tres primeros comandos con Python estándar. El generador PDF usa ReportLab, las fuentes de Windows y los resultados de este estudio. La narrativa y las decisiones de los documentos corresponden al corte original. Revisarlas antes de publicar otro corte. Los archivos XML de pytest conservan el identificador del caso, su estado, su fecha de ejecución y su duración. Se sustituyó el nombre del equipo por «laboratorio» en las copias distribuidas.

## Alcance académico

Las reglas provienen de la rúbrica del trabajo final, el sílabo y los ejemplos del curso. Los umbrales de laboratorio, la frontera funcional y el escenario de costos son decisiones explícitas del estudio. El material técnico se preparó con asistencia de IA. Para la evaluación individual se necesitan aportes propios verificables, dominio del método y exposición de cada persona. Las revisiones entre compañeros, las entrevistas y la viabilidad comercial no se dan por realizadas.
