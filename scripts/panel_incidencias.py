"""Regenera Incidencias.html con la evidencia local. Python estándar, UTF-8 y LF."""
import csv
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / "evidencias"


def num(n, dec=2):
    return f"{n:.{dec}f}".replace(".", ",")


def resumen(nombre):
    return json.loads((E / nombre / "resumen.json").read_text(encoding="utf-8-sig"))


def generar():
    inc, ref, carga = map(resumen, ("incidencias", "refactor", "carga"))
    with (E / "incidencias/matriz.csv").open(encoding="utf-8-sig", newline="") as f:
        casos = list(csv.DictReader(f))
    if ref["commit"] != inc["commit"] or len(casos) != inc["nuevos"]:
        raise ValueError("Revisar el corte y la matriz de incidencias")
    fases = inc["fases"]
    comparacion = ""
    for nombre, titulo in (("base", "Referencia"), ("ampliada", "Ampliación"), ("variante", "Variante")):
        d = fases[nombre]
        parte, total = d["ramas_cubiertas"], d["ramas"]
        comparacion += f"""<tr><td><a href="evidencias/incidencias/{nombre}.xml">{titulo}</a></td>
<td>{d['aprobadas']}/{d['pruebas']}</td><td>{parte}/{total}</td>
<td>{num(d['cobertura_pct'])} %<meter min="0" max="100" value="{d['cobertura_pct']}"></meter></td><td>{total-parte}</td></tr>"""
    tiempos = ""
    for c in carga:
        tiempos += f"""<tr><td>{c['clientes']}</td><td>{num(c['p95_ms'],3)} ms
<meter min="0" max="{max(1000,max(z['p95_ms'] for z in carga))}" value="{c['p95_ms']}"></meter></td>
<td>{num(c['solicitudes_s'],3)}</td><td>{c['errores']}/{c['medidas']}</td></tr>"""
    filas = ""
    for c in casos:
        claves = ("id", "metodo", "escenario", "http_esperado", "http_original", "http_variante", "poscondicion", "resultado")
        filas += "<tr>" + "".join("<td>" + escape(c[k]) + "</td>" for k in claves) + "</tr>\n"
    a, b = carga[-2:]
    datos = {
        "CAMBIO": ("+" if inc["variacion_pp"] >= 0 else "") + num(inc["variacion_pp"]),
        "COMMIT": inc["commit"][:7], "REGRESIONES": str(inc["regresiones"]),
        "COMPARACION": comparacion, "TIEMPOS": tiempos, "FILAS": filas,
        "ANTES": str(ref["original"]["cc"]), "DESPUES": str(ref["variante"]["cc"]),
        "AISLADOS": str(ref["casos_aislados"]), "NUEVOS": str(len(casos)), "CONTROLES": str(inc["controles"]),
        "TOTAL": str(fases["ampliada"]["pruebas"]), "BASE": str(fases["base"]["pruebas"]),
        "RATIO": num(b["p95_ms"]/a["p95_ms"]), "OK": str(inc["http_correctos"]),
    }
    pagina = PLANTILLA
    for key, valor in datos.items():
        pagina = pagina.replace("@" + key + "@", valor)
    return pagina.encode("utf-8")


PLANTILLA = """<!doctype html>
<html lang="es"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Taiga · Calidad de la API de incidencias</title>
<style>
:root{--ink:#102e43;--green:#006b61;--line:#d6e3e7;--dim:#476075;--haze:#f2f7f8}
*{box-sizing:border-box}body{margin:0;background:var(--haze);font:16px/1.45 'Segoe UI',sans-serif;color:var(--ink)}
main,nav,footer{width:min(1200px,94%);margin:auto}nav,footer,.row,.filters{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
nav,footer{padding:17px 0;font-size:14px}.brand{font-weight:750;letter-spacing:.06em;border-left:6px solid var(--green);padding-left:10px}
a{color:var(--green);font-weight:600;text-underline-offset:3px}a:hover{color:#0855ac}
h1,h2,p{margin:0}h1{font-size:clamp(25px,3.4vw,40px);letter-spacing:-.035em;line-height:1.13;margin:9px 0}
h2{font-size:20px;line-height:1.22;letter-spacing:-.015em}p{font-size:14px;color:var(--dim);margin:10px 0}
header{padding:23px 29px;background:#102e43;color:white;border-radius:10px;display:flex;justify-content:space-between;align-items:center;gap:22px}
header p{color:#e4eef4;font-size:15px;margin-bottom:0}header small,.key{font-size:12px;letter-spacing:.1em;font-weight:bold;text-transform:uppercase}
header small{color:#97e8d5}.big{min-width:max-content;border-left:1px solid #65808e;padding:0 7px 0 28px}
.big strong{display:block;font-size:35px;line-height:1.2;color:#98eedc}.big span{font-size:14px}
.grid{display:grid;grid-template-columns:1.2fr 1fr;gap:15px;margin:15px 0}section,aside{border:1px solid var(--line);background:white;border-radius:10px;padding:20px 23px;min-width:0}
.key{display:block;color:var(--green);margin-bottom:6px}
table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:8px 4px;border-bottom:1px solid var(--line)}
th{font-size:12px;color:var(--dim);font-weight:650;background:var(--haze)}th:first-child,td:first-child{text-align:left}
meter{display:block;appearance:none;margin:3px 0 0 auto;width:100%;height:6px;background:#e5eff1;border:none}
meter::-webkit-meter-bar{background:#e5eff1;border:none}meter::-webkit-meter-optimum-value{background:#008675}
meter::-moz-meter-bar{background:#008675}section a,aside a{font-size:14px}
aside{background:#ddf3ec;border-color:#bfded6;display:flex;align-items:center;gap:27px;margin-bottom:15px}
aside strong{font-size:30px;white-space:nowrap;color:var(--green)}aside p{margin:6px 0 0;color:#1f4843}
code{overflow-wrap:anywhere;font-size:14px}label{font-size:12px;font-weight:600;color:var(--dim)}
input,select,button{display:block;font:inherit;font-size:14px;border:1px solid #9fb8c2;background:white;color:var(--ink);padding:8px 10px;border-radius:6px;margin-top:4px;min-height:39px}
button{cursor:pointer;border-color:var(--green);color:var(--green);font-weight:650}button:hover{background:var(--green);color:white}
:focus-visible{outline:3px solid #be6e00;outline-offset:3px}.filters{justify-content:flex-start;align-items:flex-end;margin:12px 0}
#n{color:var(--green);font-weight:650;margin-left:auto;align-self:center}.matrix td,.matrix th{text-align:left;padding:10px 6px}
.matrix td:nth-child(3){width:23%}.matrix td:nth-child(7){width:31%}.matrix td:last-child{color:var(--green);font-weight:700}
.matrix tr:hover{background:var(--haze)}.matrix td:nth-child(2){font:13px Consolas,monospace}
#demo{margin-top:15px}footer{color:var(--dim)}[hidden]{display:none!important}
@media(max-width:960px){.grid{grid-template-columns:1fr}.matrix thead{display:none}.matrix tr{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid #b8ced3;padding:10px 0;gap:7px}
.matrix td,.matrix td:nth-child(3),.matrix td:nth-child(7){width:auto;padding:0;border:0}.matrix td:nth-child(3),.matrix td:nth-child(7){grid-column:1/-1}
.matrix td:last-child{grid-area:1/3}.matrix td:nth-child(3){font-weight:bold}.matrix td:nth-child(4)::before{content:'Esperado '}
.matrix td:nth-child(5)::before{content:'Original '}.matrix td:nth-child(6)::before{content:'Variante '}.matrix td::before{font-size:12px;color:var(--dim)}}
@media(max-width:690px){header,aside{align-items:stretch;flex-direction:column;gap:12px}header,section,aside{padding:16px}
.big{padding:10px 0 0;border-left:none;border-top:1px solid #65808e}.big strong{font-size:28px}
table{font-size:13px}th,td{padding:8px 2px}th{font-size:11px}.filters label:first-child,input{width:100%}#n{margin:0}
nav,footer{font-size:13px}nav{gap:7px}.grid section:first-child{padding:14px 9px}.grid section:first-child th:last-child{max-width:45px}
.matrix td::before{display:block}.matrix td:nth-child(7){font-size:13px;color:var(--dim)}}
@media print{body{background:white}main,footer{width:100%}nav,.filters,#demo{display:none}section,aside,tr{break-inside:avoid}.matrix{break-inside:auto}section:has(.matrix){break-inside:auto}header,.big strong,header small,header p{color:#102e43}.grid{display:block}.matrix thead{display:table-header-group}.matrix tr{display:table-row}.matrix td::before{display:none}td{font-size:11px}}
</style></head>
<body>
<nav><span class="brand">TAIGA · INCIDENCIAS</span><a href="Tablero.html">← Tablero general</a><a href="#matriz">Explorar casos</a><a href="#demo">Demostración local</a></nav>
<main>
<header><div><small>Calidad de software · UNSA · 2026-B</small>
<h1>Validación de la API de incidencias</h1>
<p>Exposición de Diaz Ticona Sebastian · Resultados guardados · Revisión @COMMIT@</p></div>
<div class="big"><strong>@CAMBIO@ pp</strong><span>Cobertura de ramas en el original</span></div></header>
<div class="grid">
<section><span class="key">01 · Integración</span><h2>Tres ejecuciones independientes</h2>
<p>La ampliación reúne @BASE@ pruebas de referencia, @NUEVOS@ casos y @CONTROLES@ controles. Se repitieron las @TOTAL@ pruebas en la variante.</p>
<table><thead><tr><th>Fase</th><th>Pasaron</th><th>Ramas</th><th>Cobertura</th><th>Sin cubrir</th></tr></thead>
<tbody>@COMPARACION@</tbody></table>
<p>La referencia y la ampliación usan el mismo código. La variante tiene menos ramas medibles. Se observan @REGRESIONES@ regresiones entre los casos originales.</p>
<a href="evidencias/incidencias/resumen.json">Resultados</a> · <a href="evidencias/incidencias/caminos.csv">Cambios de ramas</a></section>
<section><span class="key">02 · Carga local</span><h2>Latencia al consultar una ficha</h2>
<p>Cada serie mide 100 solicitudes HTTP GET. El p95 indica el tiempo que cubre al menos el 95 % de las lecturas.</p>
<table><thead><tr><th>Clientes</th><th>p95</th><th>GET/s</th><th>Errores</th></tr></thead>
<tbody>@TIEMPOS@</tbody></table>
<p>De cinco a diez clientes, el p95 se multiplicó por @RATIO@. El ensayo concurrente y la medición interna de Django usan entornos distintos.</p>
<a href="evidencias/carga/muestras.csv">Muestras</a> · <a href="anexos/Carga.md">Método y alcance</a></section></div>
<aside><div><span class="key">Complejidad ciclomática</span><strong>@ANTES@ → @DESPUES@</strong></div>
<div><h2>Cinco validaciones siguen la misma regla</h2>
<p>En <code>IssueViewSet.pre_conditions_on_save</code> se sustituyeron cinco condiciones repetidas por un recorrido en orden. En <a href="evidencias/refactor/equivalencia.csv">@AISLADOS@ escenarios aislados</a> se preservaron la decisión y el mensaje. Este contraste se cuenta aparte de la integración. <a href="anexos/Refactor.md">Ver análisis</a></p></div></aside>
<section id="matriz"><div class="row"><h2>¿Qué se verificó en cada caso?</h2><a href="evidencias/incidencias/matriz.csv">Abrir matriz CSV</a></div>
<p>En @OK@ de @NUEVOS@ casos coincidió la respuesta HTTP con la esperada. Un rechazo puede ser correcto. Compara IS06 e IS07 para ver cómo influye el campo editado cuando se reutiliza una versión.</p>
<div class="filters">
<label>Buscar caso o condición<input type="search" id="q" placeholder="Ej. versión, IS06 o prioridad"></label>
<label>Método<select id="metodo"><option value="">Todos</option><option>GET</option><option>PATCH</option><option>POST</option></select></label>
<label>HTTP esperado<select id="http"><option value="">Todos</option><option>200</option><option>400</option><option>403</option></select></label>
<button id="limpiar">Restablecer</button><span id="n" aria-live="polite"></span></div>
<table class="matrix"><thead><tr><th>Caso</th><th>Método</th><th>Escenario</th><th>Esperado</th><th>Original</th><th>Variante</th><th>Comprobación posterior</th><th>Resultado</th></tr></thead>
<tbody id="casos">@FILAS@</tbody></table><p id="nada" hidden>Sin coincidencias. Prueba otro filtro.</p></section>
<section id="demo"><span class="key">Demostración en vivo</span><h2>Validar la misma incidencia en la ficha, el filtro y el CSV</h2>
<p>Esta página muestra evidencias guardadas. En el equipo preparado, haz doble clic en <b>Iniciar_demo.cmd</b> y espera a que se abra el navegador. El lanzador inicia Django y PostgreSQL temporales. Usa «Cerrar sesión» al finalizar.</p>
<a href="anexos/Demo.md">Guía de la demostración</a> · <a href="evidencias/demo/recorrido.json">Registro de seis pasos</a> · <a href="scripts/test_incidencias.py">Código de las pruebas</a></section>
</main><footer><span>Escuela Profesional de Ingeniería de Sistemas · UNSA</span><a href="Tablero.html">Volver al tablero general</a></footer>
<script>
const $=id=>document.getElementById(id), lista=Array.from($('casos').rows);
const limpia=x=>x.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().trim();
function filtrar(){
 const q=limpia($('q').value), m=$('metodo').value,h=$('http').value;
 let n=0;
 for(const f of lista){
 const c=Array.from(f.cells,x=>x.textContent);
 f.hidden=!!((m&&m!==c[1])||(h&&h!==c[3])||!limpia(c.join(' ')).includes(q));
 if(!f.hidden)n++;
 }
 $('n').textContent=n+' de '+lista.length+' casos';$('nada').hidden=!!n;
}
for(const i of ['q','metodo','http'])$(i).oninput=filtrar;
$('limpiar').onclick=()=>{for(const i of ['q','metodo','http'])$(i).value='';filtrar()};
filtrar();
</script></body></html>
"""


if __name__ == "__main__":
    (ROOT / "Incidencias.html").write_bytes(generar())
