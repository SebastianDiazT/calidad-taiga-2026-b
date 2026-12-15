# Lecturas concurrentes de una incidencia

**Pregunta.** Al aumentar de uno a diez clientes simultáneos, ¿cuánto tarda la API en devolver la ficha de una incidencia y cuántas solicitudes atiende por segundo?

**Resultado del 15 de diciembre de 2026.** Las 300 respuestas medidas conservaron los valores esperados. Al pasar de cinco a diez clientes, el percentil 95 de latencia se multiplicó por 2,60 y la tasa de solicitudes atendidas bajó un 5,25 %. Para una instalación que prevé varias consultas simultáneas conviene investigar el tiempo de espera antes de recomendar su despliegue.

## Resultados de la misma ficha

Cada fila reúne 100 solicitudes HTTP GET. Los tiempos se expresan en milisegundos. La tasa usa la duración de la serie completa con las consultas que se solapan.

| Clientes y pico observado | GET por cliente | Mediana | Media | p95 | Máximo | GET/s | Errores |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 178,694 | 184,569 | 233,264 | 291,044 | 5,412 | 0 |
| 5 | 20 | 313,056 | 310,907 | 360,690 | 468,637 | 15,685 | 0 |
| 10 | 10 | 614,440 | 660,011 | 937,079 | 958,154 | 14,862 | 0 |

**Cómo interpretar los 250 ms.** El plan original usa ese umbral para 50 consultas consecutivas por módulo con el cliente interno de Django. Aquí, si se adopta solo como referencia, 3 de 100 solicitudes con un cliente, 92 de 100 con cinco y 100 de 100 con diez lo superaron. El p95 quedó bajo 250 ms únicamente con un cliente. Se necesita definir con los usuarios un objetivo de respuesta para cada nivel de concurrencia. El dictamen del [ensayo interno](Integracion.md) conserva su alcance original.

## Método

1. El ejecutor verificó la huella del archivo de Taiga y extrajo la revisión `ac6755f`. Inició PostgreSQL 16.2 temporal y un servidor de pruebas de Django 3.2.25 que aceptó conexiones solo en `127.0.0.1` por un puerto asignado localmente. El ensayo utilizó Windows, Python 3.10.19 y pytest 9.0.1. Al terminar se cerraron ambos servicios.
2. Se creó un proyecto sintético con una incidencia y un propietario administrador. Los clientes emplearon sesiones independientes de esa misma cuenta de laboratorio. La preparación de las sesiones quedó fuera del cronómetro. Se consultó la misma ruta `GET /api/v1/issues/1` con datos de prueba y sin otro tráfico generado por el ensayo.
3. Las series se ejecutaron en el orden 1, 5 y 10 clientes. Cada hilo envió dos lecturas de calentamiento y esperó a los demás antes de medir. Las 32 lecturas previas quedaron registradas por separado y también pasaron el control de contenido. Cada cliente inició su siguiente lectura en cuanto completó y validó la anterior. No hubo reintentos.
4. Por cada GET se abrió una conexión HTTP local nueva. El reloj monotónico empezó antes del envío y terminó tras leer el cuerpo completo. A continuación se compararon el código HTTP 200 y cinco valores del JSON con los del registro creado. Se exigió coincidencia en identificador, proyecto, estado, versión y asunto. Una diferencia, un error de transporte o un tiempo de espera agotado se cuentan como respuesta incorrecta.
5. El p95 corresponde a la observación 95 de las 100 duraciones ordenadas de menor a mayor. El pico cuenta cuántos intervalos medidos se solaparon como máximo. La tasa divide 100 solicitudes entre los segundos transcurridos desde el primer inicio hasta el último fin de cada serie. Por ejemplo, con cinco clientes se obtuvo 100 / 6,375594 = 15,685 solicitudes por segundo.

## Decisión y límites

Se cumplió el criterio funcional de cero respuestas incorrectas en los tres niveles. Cinco clientes consiguieron la mayor tasa de la muestra. Duplicar la concurrencia aumentó las esperas sin elevar la tasa de servicio. Esta observación justifica explorar en qué punto se producen las esperas y repetir con varias cuentas, distintos registros y más rondas en orden alternado.

Se utilizó un servidor de pruebas y el mismo equipo para generar la carga, atenderla y consultar PostgreSQL. Solo se midió una ronda por nivel en un entorno de recursos compartidos. La forma de la curva sugiere revisar la posible saturación, pero la muestra no identifica una causa ni determina cuántos usuarios admite una instalación real. La medición incluye transporte HTTP local, a diferencia de las 150 lecturas internas del estudio principal. No se deben fusionar sus percentiles ni atribuir la diferencia únicamente al transporte.

## Evidencia y reproducción

- [Entorno y valores esperados](../evidencias/carga/entorno.json), [332 lecturas individuales](../evidencias/carga/muestras.csv) y [resumen por concurrencia](../evidencias/carga/resumen.json).
- [Resultado JUnit](../evidencias/carga/pytest_carga.xml). Una prueba coordina las 332 lecturas. Este ensayo está separado de las 188 pruebas de integración.
- [Ejecutor y comprobador](../scripts/carga.py) y [escenario HTTP](../scripts/carga_escenario.py).

Desde la carpeta que contiene `README.md`, ejecutar con Python 3.10 o posterior para recalcular los indicadores desde las filas, contrastar el entorno y comprobar el resultado JUnit. Este comando funciona sin instalar Taiga y sin abrir conexiones.

```powershell
python scripts/carga.py
```

Para repetir el ensayo, preparar el entorno de la API según el [paso 2 de la guía](../README.md). Conservar la entrega original. Elegir una carpeta de resultados nueva y una ruta corta de trabajo.

```powershell
$api = "../venv_taiga/Scripts/python.exe"
& $api scripts/carga.py --ejecutar --salida ../carga_nueva
& $api scripts/carga.py --salida ../carga_nueva
```

El programa extrae su propia copia de `taiga-base.zip` en un directorio temporal, aplica las migraciones y usa sesiones sintéticas. No requiere una cuenta de Taiga. La verificación comprueba los datos de la nueva corrida con sus propios tiempos. Las duraciones varían entre máquinas y ejecuciones.
