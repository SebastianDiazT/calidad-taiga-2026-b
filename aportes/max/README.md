# Ediciones simultáneas y calidad de las pruebas

Responsable propuesto: Soncco Mamani Max Junior. Área: rendimiento y calidad de las pruebas.

**Resultado.** Cuando dos personas editan a la vez campos distintos del mismo elemento, Taiga responde «200 OK» a las dos y pierde el cambio de una. Ocurrió en 90 de 90 repeticiones. Con la corrección propuesta ocurrió en 0 de 90, y las 265 pruebas originales seleccionadas siguieron pasando.

El estudio es posterior al informe. Usa la misma revisión de Taiga (`ac6755f`) y no modifica las cifras publicadas (188 pruebas, 58 ramas y 32 mutantes).

## 1. Ediciones simultáneas

**Pregunta.** ¿Se conservan los dos cambios si dos personas guardan al mismo tiempo?

Taiga guarda un número de versión por elemento. Si dos personas parten de la versión 1 y cambian campos distintos, acepta ambas ediciones. Si cambian el mismo campo, debe rechazar la segunda con HTTP 400. Las pruebas originales (`tests/integration/test_occ.py`) comprueban esta regla con ediciones enviadas una después de otra. Este ensayo las envía a la vez.

**Método.** Dos administradores, dos hilos que empiezan juntos y PostgreSQL 16.2 temporal. Se hicieron 30 repeticiones por módulo en tareas, incidencias e historias. Un cambio se cuenta como perdido si la API respondió 200 y el dato ya no aparece al volver a leer la ficha.

| Situación | Taiga original | Con la corrección |
|---|---:|---:|
| Una edición tras otra, campos distintos | 0 / 90 | 0 / 90 |
| Una edición tras otra, mismo campo | 0 / 90 | 0 / 90 |
| **A la vez, campos distintos** | **90 / 90** | **0 / 90** |
| A la vez, mismo campo | 3 / 90 | 0 / 90 |
| A la vez con lectura previa forzada, campos distintos | 90 / 90 | 0 / 90 |
| A la vez con lectura previa forzada, mismo campo | 1 / 90 | 0 / 90 |

En las dos últimas filas, la prueba obliga a que ambas peticiones lean el elemento antes de que alguna lo guarde. En las demás no se interviene.

### Causa

1. `TaskViewSet.update` lee la tarea (`taiga/projects/tasks/api.py`, línea 178). Incidencias e historias hacen lo mismo en las líneas 90 y 311 de sus `api.py`.
2. Después entra en `UpdateModelMixin.update` (`taiga/base/api/mixins.py`), que sí tiene un bloqueo, pero **reutiliza la copia leída antes**.
3. La segunda petición espera el bloqueo con una copia vieja. Al entrar, la revisión de versión la acepta porque los campos son distintos.
4. Guarda **todos** los campos de su copia y repone el valor antiguo del campo que cambió la otra persona.

La pérdida con el mismo campo es compatible con otro detalle: el bloqueo se libera antes de confirmar la transacción, y la otra petición todavía puede leer la versión anterior. Esta segunda causa se deduce del código. No se aisló con un ensayo propio.

### Corrección propuesta

El archivo [correccion.patch](correccion.patch) hace dos cambios en un solo método: vuelve a leer el elemento dentro del bloqueo y mantiene el bloqueo hasta confirmar la transacción. Se aplicó a una copia. El código incluido en `taiga-base.zip` no cambió.

**Regresión.** Ocho archivos de pruebas de Taiga (tareas, incidencias, historias, control de versión, historial y permisos de los tres recursos) suman 265 pruebas. Pasan 265 antes y 265 después.

## 2. Mutantes generados por reglas

**Pregunta.** El estudio original detectó 32 de 32 mutantes, pero se eligieron a mano. ¿Qué ocurre si los genera un programa?

El generador aplica reglas fijas a las mismas nueve funciones: quitar una parte de un `and`, invertir una comparación o una condición, cambiar `True` por `False`, `all` por `any`, y quitar elementos, asignaciones o excepciones. Produjo 118 mutantes.

| Conjunto | Casos | Mutantes detectados |
|---|---:|---:|
| Base | 12 | 66 / 118 (55,93 %) |
| Sin consultas por referencia | 47 | 102 / 118 (86,44 %) |
| Ampliado del estudio | 50 | 105 / 118 (88,98 %) |
| **Ampliado con casos nuevos** | **59** | **115 / 118 (97,46 %)** |

- Las 50 pruebas recorren el 100 % de las ramas y aun así dejaron pasar 13 mutantes.
- Las tres consultas `by_ref` vuelven a sumar tres detecciones. La conclusión del artículo se mantiene con mutantes no elegidos a mano.
- Diez supervivientes mostraron un hueco: no se probaba guardar sin estado, historia, prioridad, severidad, tipo o carril. Se añadieron nueve casos.
- Los tres restantes son equivalentes, según la lectura del código. `MA-T-37` y `MA-I-41` asignan `None` a una fecha que ya es `None`. `MA-U-34` quita una comprobación que la función ya hizo unas líneas antes.

## Límites

- Dos hilos locales que empiezan juntos son un caso desfavorable. El 90 de 90 no indica con qué frecuencia ocurre en uso real.
- El ensayo usa el cliente de pruebas de Django, no la interfaz web.
- La corrección es una propuesta académica. Taiga no la ha revisado y no se ejecutó su suite completa.
- Los nueve casos nuevos se diseñaron después de ver los supervivientes. Por eso la mejora de 105 a 115 no es una evaluación independiente.

## Reproducción

Requiere el entorno de Python 3.10 descrito en el [README principal](../../README.md). `RAIZ` es la carpeta de Taiga extraída y `COPIA`, otra carpeta igual con `correccion.patch` aplicado.

```text
python aportes/max/simultaneas.py RAIZ --variante original --rapido
python aportes/max/simultaneas.py COPIA --variante corregida --rapido
python aportes/max/simultaneas.py RAIZ --variante original --salida MI_CARPETA
python aportes/max/simultaneas.py RAIZ --variante original --regresion --salida MI_CARPETA
```

Sobre el código original, **la prueba debe fallar**: ese fallo es el hallazgo. Los mutantes necesitan `coverage==7.10.7` y no usan base de datos:

```text
python aportes/max/mutantes_automaticos.py RAIZ --salida MI_CARPETA
```

Evidencias en [evidencia/](evidencia/): cada edición en `ediciones_*.csv`, cada mutante en `mutantes_automaticos.csv`, resultados de pytest en los XML y totales en `resumen.json`. Ejecución del 15 de diciembre de 2026 con Python 3.10.22.

El material se preparó con asistencia de IA.
