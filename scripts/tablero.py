"""Compila el tablero local desde las evidencias verificadas. Uso: python scripts/tablero.py"""
import csv
import json
from xml.etree import ElementTree
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / "evidencias"


def datos():
    salida = {}
    for nombre in ("estaticas", "aisladas", "integracion", "funcional"):
        archivo = BASE / nombre / "resumen.json"
        if not archivo.is_file():
            print(f"Pendiente: {archivo.relative_to(RAIZ)}")
            continue
        salida[nombre] = json.loads(archivo.read_text(encoding="utf-8-sig"))
    versiones = {r.get("commit") for r in salida.values() if r.get("commit")}
    if len(versiones) > 1:
        raise ValueError("Hay resúmenes de versiones diferentes de Taiga.")
    registro = BASE / "integracion" / "cambios_ramas.csv"
    if registro.is_file() and "integracion" in salida:
        cambios = {m: {"ganada": 0, "perdida": 0}
                   for m in ("tasks", "issues", "userstories", "total")}
        with registro.open(encoding="utf-8-sig", newline="") as fichero:
            for fila in csv.DictReader(fichero):
                modulo = fila["archivo"].split("/")[2]
                cambios[modulo][fila["cambio"]] += 1
                cambios["total"][fila["cambio"]] += 1
        for modulo, c in cambios.items():
            medidas = salida["integracion"][modulo]
            if c["ganada"] - c["perdida"] != medidas["cubiertas_despues"] - medidas["cubiertas_antes"]:
                raise ValueError(f"Incompatibilidad de ramas para {modulo}.")
        salida["cambios"] = cambios
        cobertura = registro.with_name("cobertura_control.json")
        resultados = registro.with_name("pytest_control.xml")
        if cobertura.is_file() and resultados.is_file():
            datos_control = json.loads(cobertura.read_text(encoding="utf-8-sig"))
            ramas = {ruta.replace("\\", "/"): info["executed_branches"]
                     for ruta, info in datos_control["files"].items()}
            casos_ok = {caso.get("name") for caso in ElementTree.parse(resultados).iter("testcase")
                        if not any(hijo.tag in ("failure", "error", "skipped") for hijo in caso)}
            recuperadas = []
            with registro.open(encoding="utf-8-sig", newline="") as fichero:
                for fila in csv.DictReader(fichero):
                    modulo = fila["archivo"].split("/")[2]
                    par = [int(fila["origen"]), int(fila["destino"])]
                    if (fila["cambio"] == "perdida" and par in ramas.get(fila["archivo"], [])
                            and f"test_propietario_sin_elementos[{modulo}]" in casos_ok):
                        recuperadas.append(modulo)
            if sorted(recuperadas) == ["issues", "tasks"]:
                salida["control"] = recuperadas
    aporte = RAIZ / "aportes" / "max" / "evidencia" / "resumen.json"
    if aporte.is_file():
        salida["simultaneas"] = json.loads(aporte.read_text(encoding="utf-8"))
    return json.dumps(salida, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")


PAGINA = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:">
<title>Calidad del software de Taiga · Evidencias del estudio</title>
<style>
:root{--ink:#102e3a;--sub:#455f69;--rule:#cfdbdd;--bg:#f1f5f4;--paper:#fff;--sea:#006c64;--foam:#dff4ec;--base:#657f9a;--sun:#9c4d1a}
*{box-sizing:border-box}
html{background:var(--bg);color:var(--ink);font:16px/1.48 "Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums}
body,p,h1,h2,h3{margin:0}
.wrap{width:min(1140px,92%);margin:auto}
header{background:var(--ink);color:white;padding:28px 0 25px;border-top:5px solid #50ceb0}
.brand,.heading,nav,.legend,.controls,.links,.row,.subhead,.scope{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.brand,.subhead,.kicker,.tag{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1.5px}
.brand,.tag,header a{color:#99dccf}
header a{text-underline-offset:4px}
@media print{header a{display:none}}
nav{justify-content:flex-start;gap:7px}
h1{font:normal clamp(32px,4.3vw,54px)/1.13 Georgia,serif;letter-spacing:-1.3px;margin:15px 0 10px}
header p{color:#dbeae8;max-width:800px}
button{border:1px solid var(--rule);border-radius:6px;background:var(--paper);cursor:pointer;font:inherit;font-size:14px;font-weight:600;color:var(--ink);padding:9px 14px}
button:hover{border-color:var(--sea);color:var(--sea)}
button[aria-pressed=true]{background:var(--ink);color:white;border-color:var(--ink)}
button:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid #df873a;outline-offset:3px}
.controls{margin:22px auto}
.controls>span{font-size:14px;color:var(--sub)}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;background:var(--rule);border:1px solid var(--rule);border-radius:10px;overflow:hidden}
.kpi{background:white;padding:18px 20px;display:flex;flex-direction:column;gap:3px}
.kpi b{font-size:clamp(29px,3vw,39px);font-weight:650;line-height:1.2;letter-spacing:-1px}
.kpi small,.note,.hint,footer,figcaption{font-size:13px;color:var(--sub)}
.kicker{color:var(--sea)}
.section{padding:24px 26px 20px;background:white;border:1px solid var(--rule);border-radius:10px;margin-top:18px}
.subhead{color:var(--sea);margin-bottom:7px}
h2{font-size:clamp(20px,2.1vw,26px);line-height:1.23;letter-spacing:-.5px}
h3{font-size:16px;line-height:1.25}
.heading{margin-bottom:17px}
.legend{justify-content:flex-start;gap:16px;font-size:13px;color:var(--sub)}
.legend i{display:inline-block;width:15px;height:9px;border-radius:2px;background:var(--base);margin-right:5px}
.legend .new{background:var(--sea)}
.charts{display:grid;grid-template-columns:1fr 1fr;gap:32px}
figure{margin:0;min-width:0}
figure h3{margin-bottom:9px}
.bar{display:grid;grid-template-columns:56px 1fr 74px 94px;align-items:center;gap:8px;font-size:14px;margin:7px 0}
.bar span,.bar b{text-align:right}
.bar span:first-child{text-align:left}
.bar b{font-size:15px}
.track{border-radius:3px;height:14px;background:#e4ebec;overflow:hidden}
.fill{height:100%;background:var(--base)}
.after .fill{background:var(--sea)}
figcaption{margin-top:8px}
.insight{display:flex;align-items:center;justify-content:space-between;gap:18px;background:var(--foam);color:#124b47;padding:15px 18px;border-left:4px solid var(--sea);margin:18px 0 12px}
.insight p{font-size:14px}
.insight button{flex-shrink:0;border-color:#77b5ab}
code,.mono{font: .92em Consolas,monospace;overflow-wrap:anywhere}
.source{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:baseline;color:var(--sub);font-size:13px;margin-top:14px}
a{color:var(--sea);text-decoration:underline;text-underline-offset:3px}
a:hover{color:var(--sun)}
.table{overflow:auto;margin:14px 0 8px}
table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px}
th,td{text-align:right;padding:10px 9px;border-bottom:1px solid #e0e8e8}
th:first-child,td:first-child{text-align:left}
th{font-size:13px;color:var(--sub);font-weight:600}
td b{font-weight:650}
.selected{font-weight:600;background:#eaf7f2}
tfoot tr{font-weight:650;background:#f2f5f6}
tbody tr:hover{background:#edf4f5}
span.metric{display:inline-flex;justify-content:flex-end;align-items:center;gap:9px}
.meter{width:80px;height:8px;background:#dfe9e8;border-radius:1px;overflow:hidden}
.meter i{display:block;background:var(--sea);height:100%}
.scope{margin-top:16px;border-top:1px solid var(--rule);padding-top:12px}
.scope p{max-width:720px}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);margin:15px 0;border-block:1px solid var(--rule)}
.metrics>div{padding:12px 8px}
.metrics b{display:block;font-size:22px}
.metrics.api{grid-template-columns:repeat(5,1fr)}
footer{padding:17px 0 28px}
.pending{padding:12px 14px;background:#f8f2e6;color:#744715}
details{margin-top:15px}
summary{cursor:pointer;font-weight:600;color:var(--sea)}
details p{margin:9px 0}
.copy{font-size:14px;color:var(--sub)}
.talk{display:none}
.talk small{color:var(--sub)}
.mode{align-items:center;display:flex;gap:8px}
@media screen{
 body.show .talk{display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap;padding:10px 0}
 body.show header{padding:10px 0 12px}
 body.show h1,body.show #contexto,body.show #imprimir,body.show footer,body.show .kpis,body.show .section:not(.active){display:none}
 body.show .controls{margin:13px auto}
 body.show .section{margin-top:0;padding:20px 24px}
 body.show .wrap{width:min(1320px,94%)}
 body.show #pagina2{display:contents}
 body.show h2{font-size:clamp(26px,2.7vw,42px)}
 body.show .stage{font-weight:600;color:var(--sea)}
}
@media screen and (min-width:1000px) and (min-height:750px){
 body.show .section{padding:2.8vh 3vw}
 body.show h3,body.show .section table,body.show .bar,body.show .bar b{font-size:clamp(16px,1.4vw,20px)}
 body.show .section p,body.show figcaption,body.show .section th,body.show .section .note{font-size:clamp(15px,1.2vw,19px)}
 body.show .bar{grid-template-columns:68px 1fr 102px 128px}
 body.show .track{height:21px}
 body.show .kpi,body.show .metrics>div{padding:14px 12px}
 body.show .metrics b{font-size:28px}
 body.show .table{margin:18px 0}
}
@media screen and (min-width:950px) and (max-height:950px){
 body.show .subhead,body.show #pagina2 .scope{display:none}
 body.show #pagina2 .section{padding:13px 20px}
 body.show #pagina2 .section h2{font-size:26px}
 body.show #pagina2 .section p,body.show #pagina2 figcaption,body.show #pagina2 .section th,body.show #pagina2 .section .note{font-size:14px;line-height:1.32}
 body.show #pagina2 .section table{font-size:15px}
 body.show #pagina2 .section td,body.show #pagina2 .section th{padding:6px}
 body.show #pagina2 .table,body.show #pagina2 .metrics{margin:9px 0}
 body.show #pagina2 .metrics>div{padding:5px}
 body.show #pagina2 .metrics b{font-size:21px}
 body.show #pagina2 .heading,body.show #pagina2 details,body.show #pagina2 .source{margin:6px 0}
}
@media(max-width:900px){.charts,.kpis,.metrics,.metrics.api{grid-template-columns:1fr 1fr}.charts{grid-template-columns:1fr;gap:20px}.scope p{max-width:100%}.section{padding:20px}.insight{flex-wrap:wrap}}
@media(max-width:550px){html{font-size:15px}.wrap{width:94%}.bar{grid-template-columns:51px 1fr 65px 58px;gap:3px;font-size:13px}.section,.kpi{padding:14px 12px}.kicker,.tag,.subhead,.brand{font-size:11px;letter-spacing:.8px}.kpi b{font-size:25px}.kpi small,.source{font-size:12px}.bar b{font-size:14px}button{font-size:13px;padding:9px 11px}.controls,nav{align-items:stretch}nav{display:grid;grid-template-columns:1fr 1fr;width:100%}.insight{padding:13px}.metrics b{font-size:18px}header{padding:16px 0}.note{line-height:1.45}.scope{display:block}}
@page{size:A4 portrait;margin:13mm}
@media print{
 *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
 html{background:white;font-size:10pt}.wrap{width:100%}header{padding:12px 16px}.controls,button,details,.links{display:none!important}
 h1{font-size:27pt;margin:8px 0}h2{font-size:16pt}h3{font-size:11pt}
 .section{padding:14px;margin-top:12px;break-inside:avoid}.kpis,.metrics{grid-template-columns:repeat(4,1fr)}.kpis{margin-top:12px}
 .kpi{padding:11px}.kpi b{font-size:19pt}.kicker,.subhead,.brand,.tag{font-size:8pt}
 .note,.kpi small,.hint,.source,.legend,figcaption,footer{font-size:8.5pt}
 .charts{grid-template-columns:1fr 1fr;gap:14px}.bar{grid-template-columns:45px 1fr 60px 82px;gap:5px}
 .bar,.bar b,.insight p,table,th,td{font-size:9pt}.table{overflow:visible}.meter{display:none}
 .heading{margin-bottom:10px}th,td{padding:6px 5px}.insight{padding:10px 12px;margin:10px 0}.metrics{margin:9px 0}.metrics b{font-size:14pt}
 #pagina2{break-before:page}#pagina2>.section:first-child{margin-top:0}footer{padding:6px 0}
 .copy{font-size:9pt}.section{padding:10px 12px;margin-top:9px}.subhead{margin-bottom:4px}.source,.scope{margin-top:7px}
 .scope{padding-top:5px}.metrics{margin:7px 0}.metrics>div{padding:4px}.table{margin:5px 0}
 .source{font-size:8pt}.section p,.section .note{line-height:1.32}th,td{padding:5px}.heading{margin-bottom:5px}
 body{zoom:.88}header{padding:8px 12px}.kpis{margin-top:8px}
 .source{margin-top:4px}h1{font-size:24pt;margin:4px 0}
 .metrics.api{grid-template-columns:repeat(5,1fr)}
}
</style>
</head>
<body>
<header><div class="wrap">
<div class="brand"><span>Calidad de Software &nbsp; / &nbsp; Evaluación de producto</span><a href="Incidencias.html">Pruebas de incidencias &nbsp; →</a><span class="tag" id="revision"></span></div>
<h1>Calidad del backend de Taiga</h1>
<p id="contexto"></p></div></header>
<div class="wrap controls">
<nav aria-label="Alcance de la evaluación" id="filtros"></nav>
<div class="mode"><button id="presentar" type="button" aria-pressed="false">Modo sustentación</button>
<button id="imprimir" type="button">Imprimir o guardar en PDF</button></div>
</div>
<div class="talk wrap">
 <div><div id="posicion" class="stage" aria-live="polite"></div><small>← → para cambiar de tema · 0 a 3 para filtrar · Esc para salir</small></div>
 <div class="mode"><button type="button" id="prev">← Anterior</button><button type="button" id="next">Siguiente →</button></div>
</div>
<main class="wrap" id="resultados" aria-live="polite"></main>
<noscript>Activa JavaScript para consultar los datos incorporados o abre los resúmenes de la carpeta de evidencias.</noscript>
<footer class="wrap">Los valores provienen de los archivos locales de evidencias. La vista funciona sin conexión. Para abrir las fuentes, mantén el tablero junto a las carpetas de evidencias y anexos.</footer>
<script type="application/json" id="datos">__DATOS__</script>
<script>
'use strict';
const raw=JSON.parse(document.getElementById('datos').textContent);
const stat=raw.estaticas?.alcances||{}, iso=raw.aisladas||{}, api=raw.integracion||{};
const names={total:"Tres módulos",tasks:"Tareas",issues:"Incidencias",userstories:"Historias de usuario"};
const keys=Object.keys(names), groups=keys.slice(1);
const $=id=>document.getElementById(id);
const fmt=(v,d=0)=>Number.isFinite(v)?v.toLocaleString('es-PE',{minimumFractionDigits:0,maximumFractionDigits:d,useGrouping:true}).replaceAll(',','\u202f').replace('.',','):"—";
const pct=v=>Number.isFinite(v)?fmt(v,2)+" %":"—";
const div=(x,t)=>Number.isFinite(x)&&t>0?100*x/t:null;
const diff=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)?(b>a?"+":"")+fmt(b-a,2)+" pp":"—";
const counts=(n,d)=>fmt(n)+" / "+fmt(d);
const txt=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const getS=k=>stat[k==='total'?'seleccion':k];
const getA=k=>iso.modulos?.[k]||iso[k];
const getI=k=>api[k]||api.modulos?.[k];
const missing='<p class="pending">La medición no está disponible en este corte. No se ha asignado un cero.</p>';
let scope="total",sinRef=false,slide=0,presentando=false;
function evidence(nombre,enlaces){
 return `<div class="source"><span>Fuente &nbsp; · &nbsp; ${nombre}</span><span class="links">${enlaces.map(([link,t])=>`<a href="${link}" target="_blank" rel="noopener">${t}</a>`).join('')}</span></div>`;
}
function metric(label,value,detail){return `<div class="kpi"><span class="kicker">${label}</span><b>${value}</b><small>${detail}</small></div>`}
function statrow(label,value){return `<div><span class="note">${label}</span><b>${value}</b></div>`}
function table(cols,fn,all=true){
 const row=k=>`<tr class="${scope===k?'selected':''}"><td>${names[k]}</td>${fn(k).map(v=>`<td>${v}</td>`).join('')}</tr>`;
 return `<div class="table" tabindex="0"><table><thead><tr><th>Módulo</th>${cols.map(t=>`<th scope="col">${t}</th>`).join('')}</tr></thead><tbody>${groups.map(row).join('')}</tbody>${all?'<tfoot>'+row("total")+'</tfoot>':''}</table></div>`;
}
function scale(x,max){return Number.isFinite(x)&&max>0?Math.min(100,Math.max(0,100*x/max)):0}
function meter(x,max=100,label=pct(x)){
 return `<span class="metric"><span class="meter" aria-hidden="true"><i style="width:${scale(x,max)}%"></i></span>${label}</span>`;
}
function pair(title,x,y,u,v,note){
 function bar(c,d,j){
  let ratio=div(c,d);
  return `<div class="bar ${j?'after':''}"><span>${j?'Final':'Inicial'}</span><div class="track"><div class="fill" style="width:${scale(ratio,100)}%"></div></div><b>${pct(ratio)}</b><span>${counts(c,d)}</span></div>`;
 }
 return `<figure><h3>${title}</h3>${bar(x,y,0)}${bar(u,v,1)}<figcaption>${diff(div(x,y),div(u,v))} · ${note}</figcaption></figure>`;
}
function lab(a){
 if(!a) return missing;
 const x=a.antes,z=a.despues,y=sinRef&&a.sin_by_ref?a.sin_by_ref:z;
 let demo='';
 if(a.sin_by_ref){
  const w=a.sin_by_ref;
  demo=`<div class="insight"><div><strong>${sinRef?'Escenario sin pruebas de by_ref':'La cobertura no explica todo'}</strong>
  <p>Al retirar ${fmt(z.casos-w.casos)} ${z.casos-w.casos===1?'prueba':'pruebas'} de consulta por referencia, la cobertura de ramas queda en ${pct(w.cobertura_pct)} y se detectan ${fmt(w.detectados)} de ${fmt(w.mutantes)} mutantes. Con esos casos incluidos se detectan ${fmt(z.detectados)}.</p></div>
  <button type="button" id="ref" aria-pressed="${sinRef}">${sinRef?'Restaurar pruebas':'Ver sin by_ref'}</button></div>`;
 }
 return `<div class="charts">${pair("Cobertura de ramas",x.cubiertas,x.ramas,y.cubiertas,y.ramas,"ramas recorridas / medibles")}
 ${pair("Detección de mutantes",x.detectados,x.mutantes,y.detectados,y.mutantes,"mutantes detectados / generados")}</div>
 ${demo}<p class="note">${counts(x.aprobados,x.casos)} casos iniciales y ${counts(y.aprobados,y.casos)} casos finales aprobados. La base es propia. Se aislaron ${scope==='total'?'nueve':'tres'} funciones con dobles de prueba. Los mutantes son cambios deliberados para evaluar las pruebas. El porcentaje describe únicamente esa selección.</p>
 ${evidence('Pruebas aisladas',[['evidencias/aisladas/resumen.json','Resumen'],['evidencias/aisladas/casos.csv','Casos'],['evidencias/aisladas/mutaciones.csv','Mutaciones'],['anexos/Pruebas_aisladas.md','Método']])}`;
}
function contrast(){
 if(!getA("total"))return missing;
 return table(["Casos aprobados","Ramas iniciales","Ramas finales","Mutantes detectados"],k=>{
  const a=getA(k),x=a?.antes,y=sinRef&&a?.sin_by_ref?a.sin_by_ref:a?.despues;
  return [counts(y?.aprobados,y?.casos),counts(x?.cubiertas,x?.ramas),meter(y?.cobertura_pct,100,counts(y?.cubiertas,y?.ramas)),meter(y?.mutacion_pct,100,counts(y?.detectados,y?.mutantes))];
 })+`<p class="note">Las barras representan porcentajes de 0 a 100 %. Los totales se calculan a partir de conteos. ${sinRef?'Vista sin los casos by_ref.':'Vista de todas las pruebas aisladas.'} Las diferencias se expresan en puntos porcentuales (pp).</p>`;
}
function functional(){
 const f=raw.funcional;
 if(!f)return missing;
 const p=f.ufc_por_modulo;
 const part=scope==='total'?'El fichero común se contabilizó una sola vez.':`${names[scope]} aporta ${fmt(p[scope])} puntos sin ajustar. El ajuste técnico es global.`;
 return `<p class="copy">${txt(f.alcance)}. La estimación abarca ${fmt(f.transacciones)} transacciones y ${fmt(f.ficheros)} ficheros lógicos. ${part}</p>
 <div class="metrics">${groups.map(k=>statrow(names[k],fmt(p[k])+' UFC')).join('')}${statrow('Datos compartidos',fmt(p.compartido)+' UFC')}</div>
 <p><strong>${fmt(f.ufc)} UFC × ${fmt(f.tcf,2)} = ${fmt(f.pf,2)} puntos de función</strong> en el conjunto de los tres módulos.</p>
 <p class="note">UFC son puntos sin ajustar. El factor de ajuste es 0,65 + 0,01 × ${fmt(f.suma_fi)}. Al variar un nivel los 14 factores dentro de la escala, el resultado va de ${fmt(f.sensibilidad_fi_menos_uno,2)} a ${fmt(f.sensibilidad_fi_mas_uno,2)} puntos. Es un análisis de sensibilidad de la estimación manual.</p>
 ${evidence('Puntos de función',[['evidencias/funcional/inventario.csv','Inventario'],['evidencias/funcional/factores.csv','Factores'],['evidencias/funcional/sensibilidad.csv','Sensibilidad'],['anexos/Tamano_funcional.md','Método']])}`;
}
function integration(i){
 if(!i)return missing;
 const ms=x=>Number.isFinite(x)?fmt(x,2)+' ms':'—';
 const cambio=raw.cambios?.[scope];
 const delta=i.cubiertas_despues-i.cubiertas_antes;
 const neto=(delta>0?'+':'')+fmt(delta);
 const detalle=cambio?`<p class="copy"><strong>Variación neta de ramas cubiertas (${neto}).</strong> ${fmt(cambio.ganada)} con cobertura nueva y ${fmt(cambio.perdida)} cubiertas solo al inicio. La suite final conserva las ${fmt(i.pruebas_antes)} pruebas originales y añade ${fmt(i.pruebas-i.pruebas_antes)} casos.</p>`:'';
 const control=raw.control && (scope==='total'||raw.control.includes(scope));
 const seguimiento=control?`<p class="copy"><strong>Control posterior por separado.</strong> ${scope==='total'?'Dos pruebas de propietarios sin elementos recuperaron las dos ramas ausentes.':'La prueba de propietarios sin elementos recuperó la rama ausente.'} El control se excluye de las ${fmt(i.pruebas)} pruebas finales.</p>`:'';
 return `<div class="charts">
 ${pair('Ramas de los paquetes',i.cubiertas_antes,i.ramas,i.cubiertas_despues,i.ramas,'ramas recorridas / medibles')}
 ${pair('Líneas ejecutables',i.lineas_antes,i.lineas,i.lineas_despues,i.lineas,'líneas recorridas / ejecutables')}
 </div><div class="metrics api">
 ${statrow('Aprobadas al inicio',counts(i.aprobadas_antes,i.pruebas_antes))}
 ${statrow('Aprobadas al final',counts(i.aprobadas,i.pruebas))}
 ${statrow('Requisitos cumplidos',counts(i.cumplidos,i.requisitos))}
 ${statrow('Tiempo medio',ms(i.latencia_media_ms))}
 ${statrow('Percentil 95',ms(i.p95_ms))}
 </div>
 ${detalle}${seguimiento}
 ${table(['Pruebas iniciales','Pruebas finales','Ramas iniciales','Ramas finales','Cambio','p95'],k=>{
 const v=getI(k)||{},a=div(v.cubiertas_antes,v.ramas),b=div(v.cubiertas_despues,v.ramas);
 return [counts(v.aprobadas_antes,v.pruebas_antes),counts(v.aprobadas,v.pruebas),pct(a),pct(b),diff(a,b),ms(v.p95_ms)];
 },false)}
 <p class="note">${fmt(i.peticiones)} consultas locales y ${fmt(i.errores)} respuestas incorrectas. El p95 indica el tiempo que no superó el 95 % de las consultas. Meta por módulo de hasta 250 ms. CPU media del proceso por consulta de ${ms(i.cpu_media_ms)} y memoria residente máxima de ${fmt(i.rss_max_mib,2)} MiB. Cobertura sobre ${fmt(i.archivos)} archivos, independiente del experimento aislado.</p>
 ${evidence('Django y PostgreSQL en local',[['evidencias/integracion/resumen.json','Resumen'],['evidencias/integracion/trazabilidad.csv','Requisitos'],['evidencias/integracion/cobertura_por_archivo.csv','Cobertura'],...(cambio?[['evidencias/integracion/cambios_ramas.csv','Ramas']]:[]),['evidencias/integracion/pruebas.csv','Pruebas'],...(control?[['evidencias/integracion/pytest_control.xml','Control'],['evidencias/integracion/cobertura_control.json','Ramas del control']]:[])])}`;
}
function structure(s){
 if(!s)return missing;
 const global=stat.backend;
 const peak=Math.max(...groups.map(k=>getS(k).cc_max));
 const largest=groups.reduce((a,b)=>getS(a).cc_max>=getS(b).cc_max?a:b);
 const often=groups.reduce((a,b)=>getS(a).cc_mayor_10_pct>=getS(b).cc_mayor_10_pct?a:b);
 return `<p><strong>${names[largest]}</strong> presenta el máximo de complejidad ciclomática (CC) de los tres módulos. <strong>${names[often]}</strong> tiene la mayor proporción de funciones con CC superior a 10.</p>
 ${table(['Archivos','LOC','Funciones','Mediana CC','Máximo CC','CC > 10','Proporción'],k=>{
 const v=getS(k);
 return [fmt(v.archivos),fmt(v.loc),fmt(v.funciones),fmt(v.cc_mediana,1),meter(v.cc_max,peak,fmt(v.cc_max)),fmt(v.cc_mayor_10),pct(v.cc_mayor_10_pct)];
 })}
 <p class="note">Barras de 0 a ${fmt(peak)}. Se priorizan para revisión las funciones con CC &gt; 10. Este criterio no confirma defectos.</p>
 <div class="metrics">
 ${statrow('Líneas con código',fmt(s.ncloc))}
 ${statrow('Solo comentarios',fmt(s.cloc))}
 ${statrow('Clases',fmt(s.clases))}
 ${statrow('Dependencias salientes',fmt(s.dependencias_externas))}
 </div>
 <p><b>Máximo en la selección actual</b> &nbsp; <code>${txt(s.cc_top)}</code> (CC ${fmt(s.cc_max)}).</p>
 <p class="hint mono">${txt(s.cc_archivo)} · línea ${fmt(s.cc_linea)}</p>
 <div class="scope"><p class="note">El backend contiene ${fmt(global.archivos)} archivos y ${fmt(global.loc)} líneas no vacías. Los tres paquetes son un subconjunto. El análisis excluye migraciones y pruebas. Las dependencias cuentan archivos de Taiga distintos que el alcance seleccionado importa desde fuera de sus carpetas.</p></div>
 <details id="metodo"><summary>Medidas de Halstead y criterios de cálculo</summary>
 ${table(["Volumen acumulado","Dificultad mediana","Esfuerzo acumulado","Comentarios"],k=>{
 const v=getS(k);
 return [fmt(v.volumen,2),fmt(v.dificultad_mediana,2),fmt(v.esfuerzo,2),pct(div(v.cloc,v.loc))];
 })}
 <p>Radon ${txt(raw.estaticas.radon)} mide los operadores y operandos de cada archivo. El volumen y el esfuerzo se suman por archivo. El esfuerzo es una magnitud del modelo sin equivalencia comprobada en horas de trabajo.</p>
 <p>LOC cuenta líneas con código más líneas exclusivamente de comentario. Las líneas en blanco se excluyen y las cadenas de documentación se cuentan como código. La complejidad considera las decisiones por función o método, sin duplicar las clases.</p></details>
 ${evidence("Radon y análisis sintáctico",[["evidencias/estaticas/funciones.csv","Funciones"],["evidencias/estaticas/archivos.csv","Archivos"],["evidencias/estaticas/resumen.json","Resumen"],["anexos/Metodo_estatico.md","Método"]])}`;
}
function simultaneas(d){
 const e=d.ediciones,m=d.mutantes,g=d.regresion;
 const k=(v,modo,campos,mod=scope)=>e[v]?.[modo]?.[campos]?.[mod]||{};
 const o=k('original','simultaneo','distintos'),c=k('corregida','simultaneo','distintos');
 const q=scope==='total'?m.total:m.modulos[scope];
 const fila=(nombre,modo,campos)=>{
  const a=k('original',modo,campos),b=k('corregida',modo,campos);
  return `<tr><td>${nombre}</td><td>${counts(a.con_perdida,a.repeticiones)}</td><td>${counts(b.con_perdida,b.repeticiones)}</td></tr>`;
 };
 return `<p class="copy">Una persona cambia el asunto y otra la descripción del mismo elemento. Taiga acepta ambas ediciones, por lo que deberían conservarse las dos.</p>
 <div class="table"><table><thead><tr><th>Repeticiones en las que se perdió un cambio aceptado</th><th scope="col">Taiga original</th><th scope="col">Con la corrección</th></tr></thead><tbody>
 ${fila('Una edición tras otra, campos distintos','secuencial','distintos')}
 ${fila('A la vez, campos distintos','simultaneo','distintos')}
 ${fila('A la vez, mismo campo','simultaneo','mismo')}
 </tbody></table></div>
 <div class="insight"><p><strong>A la vez y en campos distintos, se perdió un cambio en ${counts(o.con_perdida,o.repeticiones)} repeticiones.</strong> Con la corrección propuesta, en ${counts(c.con_perdida,c.repeticiones)}. La vista lee el elemento antes de entrar al bloqueo y después guarda todos los campos de esa copia.</p></div>
 ${pair('Detección de mutantes generados por reglas',q.detectados.ampliada,q.mutantes,q.detectados.ampliada_mas_nuevos,q.mutantes,'inicial con los casos del estudio, final con los casos nuevos')}
 <p class="note">La regresión usa ${fmt(g.pruebas)} pruebas originales de Taiga. Pasan ${fmt(g.aprobadas_original)} sobre el código original y ${fmt(g.aprobadas_corregida)} sobre la copia corregida. Ensayo local con dos hilos que empiezan juntos. No estima la frecuencia en uso real. Estos resultados son posteriores al informe y no modifican sus cifras.</p>
 ${evidence('Aporte de ediciones simultáneas',[['aportes/max/README.md','Método'],['aportes/max/evidencia/ediciones_original.csv','Original'],['aportes/max/evidencia/ediciones_corregida.csv','Corregida'],['aportes/max/correccion.patch','Corrección'],['aportes/max/evidencia/mutantes_automaticos.csv','Mutantes']])}`;
}
function section(n,title,body,subtitle){
 return `<section class="section"><div class="subhead">${n} &nbsp; / &nbsp; ${names[scope]}</div>
 <div class="heading"><h2>${title}</h2>${subtitle||''}</div>${body}</section>`;
}
function render(){
 const a=getA(scope),s=getS(scope),i=getI(scope),test=sinRef&&a?.sin_by_ref?a.sin_by_ref:a?.despues;
 const before=div(i?.cubiertas_antes,i?.ramas),after=div(i?.cubiertas_despues,i?.ramas);
 const open=$('metodo')?.open;
 $('contexto').textContent=names[scope]+" · Comparación de las pruebas iniciales y ampliadas sobre el mismo código de producción.";
 document.querySelectorAll('#filtros button').forEach(n=>n.setAttribute("aria-pressed",String(n.dataset.pick===scope)));
 const legend='<div class="legend"><span><i></i>Inicial</span><span><i class="new"></i>Final</span></div>';
 $('resultados').innerHTML=`<div class="kpis">
 ${metric("Tamaño",fmt(s?.loc),fmt(s?.archivos)+" archivos · líneas no vacías")}
 ${metric("Prioridad de revisión",s?counts(s.cc_mayor_10,s.funciones):'—',"funciones con CC superior a 10")}
 ${metric("Ramas en integración",pct(after),i?diff(before,after)+" frente al inicio":"Medición pendiente")}
 ${metric("Mutantes detectados",test?counts(test.detectados,test.mutantes):'—',sinRef?"Pruebas aisladas sin by_ref":"Pruebas aisladas ampliadas")}
 </div>
 ${section("01","¿Cuánto mejoraron las pruebas aisladas?",lab(a),a?legend:'')}
 ${section("02","Comparación de las pruebas aisladas",contrast())}
 ${section("03","¿Qué tamaño tienen las operaciones evaluadas?",functional())}
 <div id="pagina2">
 ${section("04","Cobertura y tiempos de integración",integration(i),i?legend:'')}
 ${section("05","¿Dónde conviene revisar el código?",structure(s))}
 </div>
 ${raw.simultaneas?section("06","¿Qué pasa si dos personas editan a la vez?",simultaneas(raw.simultaneas)):''}`;
 if($('metodo'))$('metodo').open=Boolean(open);
 if($('ref'))$('ref').onclick=()=>{sinRef=!sinRef;render();$('ref').focus({preventScroll:true})};
 activar(0);
}
function activar(pasos){
 const todas=document.querySelectorAll('.section');
 slide=(slide+pasos+todas.length)%todas.length;
 todas.forEach((s,j)=>s.classList.toggle('active',j===slide));
 $('posicion').textContent='Tema '+(slide+1)+' de '+todas.length+' · '+names[scope];
 if(pasos)window.scrollTo(0,0);
}
function presentar(modo){
 presentando=modo;
 document.body.classList.toggle('show',modo);
 $('presentar').textContent=modo?'Salir de la sustentación':'Modo sustentación';
 $('presentar').setAttribute('aria-pressed',String(modo));
 activar(0);window.scrollTo(0,0);
}
$('presentar').onclick=()=>presentar(!presentando);
$('prev').onclick=()=>activar(-1);
$('next').onclick=()=>activar(1);
document.addEventListener('keydown',e=>{
 if(!presentando||e.ctrlKey||e.altKey||e.metaKey)return;
 if(e.key==='Escape')presentar(false);
 else if(['ArrowRight','PageDown','ArrowLeft','PageUp'].includes(e.key)){
   e.preventDefault();activar(['ArrowRight','PageDown'].includes(e.key)?1:-1);
 }else if(/^[0-3]$/.test(e.key)){scope=keys[Number(e.key)];render()}
});
const sha=raw.estaticas?.commit||iso.commit||api.commit;
$('revision').textContent=sha?'taigaio/taiga-back   ·   '+sha.slice(0,7):'taigaio/taiga-back';
$('filtros').innerHTML=keys.map(k=>`<button type="button" data-pick="${k}">${names[k]}</button>`).join('');
$('filtros').addEventListener('click',e=>{if(e.target.dataset.pick){scope=e.target.dataset.pick;render()}});
$('imprimir').addEventListener('click',()=>window.print());
render();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    destino = RAIZ / "Tablero.html"
    destino.write_text(PAGINA.replace("__DATOS__", datos()), encoding="utf-8")
    print(destino)
