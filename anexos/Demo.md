# Demostración en vivo de incidencias

**Responsable propuesto para la sustentación** · Diaz Ticona Sebastian

La pregunta es si un cambio válido se refleja en todas las consultas relevantes y si una edición incompleta deja el dato intacto. La [interfaz local](../scripts/demo.html) va guiada por un [controlador de pruebas](../scripts/demo_api.py). Iniciarla mediante el lanzador para que los botones estén conectados al backend.

## Cómo iniciarla

Usar una carpeta local de ruta corta, con permiso de escritura en su directorio superior. Abrir PowerShell en la carpeta que contiene el README. En la computadora de desarrollo, con el entorno ya preparado, ejecutar el siguiente comando.

~~~powershell
& "../._taiga/Scripts/python.exe" scripts/demo.py
~~~

En otra computadora Windows de 64 bits, preparar una sola vez el entorno de la API de la [guía del proyecto](../README.md). Estos comandos instalan las dependencias en una carpeta separada y arrancan la demostración.

~~~powershell
py -3.10 -m venv ../venv_taiga
& "../venv_taiga/Scripts/python.exe" -m pip install -r scripts/requirements-api.txt
& "../venv_taiga/Scripts/python.exe" scripts/demo.py
~~~

Esperar la aplicación de las migraciones. El lanzador comprueba el SHA-256 de taiga-base.zip y extrae temporalmente su versión original. Al terminar el arranque aparece una dirección de 127.0.0.1 con puerto aleatorio. Si el navegador no se abre, copiar esa dirección en el navegador del mismo equipo. La opción --sin-navegador permite abrirlo manualmente. Conservar abierta la consola.

## Recorrido para explicar en clase

| Paso | Acción y verificación | Respuesta de Taiga |
|---|---|---:|
| I-01 | Crear una incidencia con el asunto «Revisión, equipo de calidad». Comprobar que el proyecto y el estado inicial son correctos. | 201 |
| I-02 | Leer la ficha y recuperar el mismo identificador y versión. | 200 |
| I-06 | Omitir el campo de versión. Comprobar el rechazo y volver a leer la incidencia para descartar un cambio parcial. | 400 |
| I-03 | Enviar la versión correcta. Verificar el cierre persistente mediante otra lectura y el aumento de la versión. | 200 |
| I-05 | Comprobar que ya no hay incidencias abiertas y que hay una cerrada. | 200 |
| I-04 | Leer el CSV de Taiga. Contrastar identificador, asunto con coma y tilde y estado de la única fila. | 200 |

El código 400 esperado en I-06 constituye un acierto solo si el error señala el campo omitido y la segunda lectura confirma que los datos se conservaron. La consulta de filtros y la exportación se hacen tras editar la misma incidencia. Este recorrido combina las operaciones de la [matriz](../evidencias/integracion/trazabilidad.csv) con la comprobación posterior de coherencia.

**Guardar evidencia** descarga los resultados disponibles en JSON. **CSV · 3 columnas** descarga las tres columnas verificadas, extraídas del CSV real. **Volver al inicio** permite comenzar otro caso en un proyecto nuevo. Guardar el registro antes de reiniciar. **Cerrar sesión** detiene la interfaz y permite que el lanzador descarte la base y la copia de Taiga. Esperar el aviso de cierre en la consola. Si solo se cierra la pestaña, la sesión permanece disponible hasta 20 minutos sin actividad.

## Autoensayo reproducible

Desde el entorno de desarrollo puede recorrerse el mismo flujo sin abrir el navegador. Usar una ruta de salida nueva cada vez, o retirar la opción --salida para comprobar el funcionamiento sin guardar otro JSON.

~~~powershell
& "../._taiga/Scripts/python.exe" scripts/demo.py --autoensayo --salida ../ensayo-incidencia.json
~~~

El [registro del autoensayo](../evidencias/demo/recorrido.json) muestra seis verificaciones correctas en una ejecución de pytest del 15 de diciembre de 2026. La edición válida pasó de versión 1 a 2. El ensayo también comprobó el reinicio y el cierre de la sesión local. Es una demostración complementaria, fuera del conteo de las 188 pruebas de integración.

El [registro visual del cierre](../evidencias/demo/validaciones.png) procede de una sesión independiente en Edge con el mismo recorrido. Para repetir la prueba en vivo usar el lanzador.

## Límites

El navegador se comunica con el controlador por HTTP local. El controlador usa el cliente de pruebas de Django de Taiga, una cuenta administradora sintética, vistas reales y PostgreSQL temporal dentro de la transacción de pytest. Las columnas HTTP corresponden a las respuestas de esas vistas. Cada paso valida además datos del contenido. El experimento cubre una secuencia de uso del backend original. Quedan fuera la interfaz oficial de Taiga, la autenticación real de usuarios, el rendimiento en red y el manejo de concurrencia.
