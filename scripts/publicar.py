"""Genera el informe y el artículo desde las evidencias. Requiere ReportLab."""
from pathlib import Path
import sys, os, json, csv, math, argparse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

B=Path(__file__).resolve().parents[1]
E=B/"evidencias"
load=lambda name:json.loads((E/name).read_text(encoding="utf-8-sig"))
st=load("estaticas/resumen.json")["alcances"]
ais=load("aisladas/resumen.json")
pf=load("funcional/resumen.json")
COM=load("repositorio.json")["corte_elegido"]
URL="https://github.com/taigaio/taiga-back/tree/"+COM
mods=["tasks","issues","userstories"]
names=["Tareas","Incidencias","Historias"]
authors=["Ccorimanya Zamata José Luis","Diaz Ticona Sebastian","Soncco Mamani Max Junior"]
W,H=A4
M=44
T=W-2*M
navy="#102B40"
teal="#006D6B"
mint="#DAF1EA"
tint="#F0F5F7"
ink="#192F3C"
slate="#486475"
line="#C7D8DD"
gold="#FFCA72"
cl=HexColor
fonts=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
if (fonts/"segoeui.ttf").exists():
    for n,src in zip(["Book","Bold","Head","Serif"],["segoeui.ttf","segoeuib.ttf","segoeuib.ttf","georgia.ttf"]):
        pdfmetrics.registerFont(TTFont(n,str(fonts/src)))
else:
    for n,src in zip(["Book","Bold","Head","Serif"],["Vera.ttf","VeraBd.ttf","VeraBd.ttf","Vera.ttf"]):
        pdfmetrics.registerFont(TTFont(n,src))
pdfmetrics.registerFontFamily("Book",normal="Book",bold="Bold",italic="Book",boldItalic="Bold")
def n(x,dp=0):
    return f"{x:,.{dp}f}".replace(","," ").replace(".",",")
def pct(num,den):
    return n(num*100/den,2)+" %"
def init(file,title,kind):
    global c,numero,doc
    doc=kind
    c=canvas.Canvas(str(B/file),pagesize=A4,pageCompression=1)
    c.setTitle(title)
    c.setAuthor(" / ".join(authors))
    numero=0
def box(x,y,w,h,color):
    c.setFillColor(cl(color))
    c.rect(x,H-y-h,w,h,stroke=0,fill=1)
def label(x,y,txt,size=10,font="Book",color=ink,right=False):
    c.setFillColor(cl(color))
    c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,H-y,str(txt))
def block(txt,x,y,width,sz=10.35,lead=15.1,font="Book",color=ink):
    style=ParagraphStyle("p",fontName=font,fontSize=sz,leading=lead,textColor=cl(color),spaceAfter=0)
    p=Paragraph(txt,style)
    _,h=p.wrap(width,H)
    p.drawOn(c,x,H-y-h)
    return y+h
def start(chapter,title,sub=None,sz=23):
    global numero,y
    numero+=1
    c.bookmarkPage(f"p{numero}")
    c.addOutlineEntry(chapter + "   "+title,f"p{numero}")
    box(M,31,16,4,teal)
    label(M+23,36,"CALIDAD DE SOFTWARE     /     UNSA     /     2026-B",8.2,"Bold",teal)
    label(W-M,36,doc,8.2,"Bold",slate,True)
    box(M,48,T,0.65,line)
    label(M,75,chapter.upper(),9.1,"Bold",teal)
    y=block(title,M,84,T,sz,sz*1.19,"Bold",navy)+9
    if sub:
        y=block(sub,M,y,T,11.2,15.6,"Book",slate)+13
def paragraph(txt,size=10.25,ld=14.6,gap=8):
    global y
    y=block(txt,M,y,T,size,ld)+gap
def h(txt):
    global y
    y+=5
    label(M,y+12,txt,13,"Bold",navy)
    y+=21
def note(title,txt):
    global y
    y+=5
    height=Paragraph(txt,ParagraphStyle("n",fontName="Book",fontSize=10.1,leading=14.3)).wrap(T-28,H)[1]+40
    box(M,y,T,height,mint)
    box(M,y,3.2,height,teal)
    label(M+14,y+17,title,10.2,"Bold",teal)
    block(txt,M+14,y+23,T-28,10.1,14.3)
    y+=height+9
def table(rows,widths,sz=9.1,pad=6):
    global y
    widths=[w*T/sum(widths) for w in widths]
    for i,row in enumerate(rows):
        style=ParagraphStyle("cel",fontName="Bold" if i==0 else "Book",fontSize=sz,
                             leading=sz*1.34,textColor=cl("#ffffff" if i==0 else ink))
        cells=[Paragraph(str(v),style) for v in row]
        assert len(cells)==len(widths)
        sizes=[p.wrap(w-12,H)[1] for p,w in zip(cells,widths)]
        high=max(sizes)+pad*2
        box(M,y,T,high,navy if i==0 else (tint if i%2 else "#ffffff"))
        x=M
        for p,w,hh in zip(cells,widths,sizes):
            p.drawOn(c,x+6,H-y-hh-pad)
            x+=w
        y+=high
    box(M,y,T,0.6,line)
    y+=10
def refs(rows):
    global y
    for num,txt,link in rows:
        label(M,y+9,num,8.5,"Bold",teal)
        begin=y
        y=block(txt,M+23,y,T-23,9.25,12.4,"Book",ink)+6.2
        if link:
            c.linkURL(link,(M+21,H-y+4,W-M,H-begin),relative=0,thickness=0)
def end():
    print(doc,numero,round(y))
    if y>779: raise ValueError(f"Contenido excedido en página {numero}: {y}")
    box(M,791,T,.6,line)
    dia = 15 if doc=="INFORME FINAL" else 14
    label(M,810,f"TAIGA    /    ac6755f     ·     Ingeniería de Sistemas     ·     {dia} de diciembre de 2026",8.3,"Head",slate)
    label(W-M,810,f"{numero:02}",10,"Bold",teal,True)
    c.showPage()
def stocks():
    global y
    for i,(lab,ini,aft) in enumerate([("Conjunto base",50,18.75),("Sin consultas por referencia",100,90.625),("Conjunto ampliado",100,100)]):
        yy=y+i*39
        label(M,yy+15,lab,9.4,"Head",ink)
        for j,(val,col) in enumerate([(ini,slate),(aft,teal)]):
            pos=yy+14*j
            box(M+146,pos+2,274,8,tint)
            box(M+146,pos+2,274*val/100,8,col)
            label(W-M,pos+10,n(val,3 if val==90.625 else (2 if val==18.75 else 0))+" %",9,"Bold",col,True)
    y+=120
    box(M,y-1,12,7,slate)
    label(M+17,y+6,"Cobertura de ramas",8.8,"Head",slate)
    box(M+151,y-1,12,7,teal)
    label(M+168,y+6,"Mutaciones detectadas",8.8,"Head",teal)
    y+=20
def articulo():
    global y
    assert ais["total"]["sin_by_ref"]["detectados"]==29
    init("Articulo.pdf","Cobertura de ramas y sensibilidad a mutaciones en Taiga","PROPUESTA DE ARTÍCULO")
    start("Investigación aplicada   /   01","Efecto de tres consultas por referencia en la detección de mutaciones en Taiga",sz=24)
    y=block("   ·   ".join(authors),M,y,T,9.4,13,"Head",teal)+5
    paragraph("Escuela Profesional de Ingeniería de Sistemas, Universidad Nacional de San Agustín de Arequipa",9.1,12.5,12)
    h("Resumen")
    paragraph("La cobertura de ramas indica qué salidas del programa se ejecutan. Para evaluar cuánto distingue entre comportamientos correctos e incorrectos, se compararon tres conjuntos de pruebas sobre nueve funciones de Taiga y 32 cambios artificiales. Los conjuntos de 47 y 50 casos recorrieron las mismas 58 ramas. El primero detectó 29 cambios y el segundo los 32. Tres pruebas de consulta por referencia explican la diferencia. En esta muestra, el criterio de aceptación debe considerar los valores de entrada además de los caminos recorridos.")
    paragraph("<b>Palabras clave</b>   Pruebas de software, mutación, cobertura de ramas, GQM, Taiga.",9.3,13)
    h("1. Problema y pregunta de investigación")
    paragraph("Un equipo puede consultar una tarea por identificador o por referencia. Ambas acciones pasan por la misma decisión de selección de serializador. Si una prueba solo usa el identificador, una modificación que omita la segunda acción puede quedar sin detectar. La pregunta fue si dos suites con idéntica cobertura pueden tener diferente capacidad de detectar este tipo de cambio.")
    paragraph("El estudio adopta la capacidad de prueba dentro de la mantenibilidad como foco de calidad de producto [1]. Siguiendo GQM [2], el objetivo fue evaluar la discriminación de las pruebas. Los indicadores fueron ramas recorridas sobre ramas posibles y mutantes detectados sobre mutantes definidos.")
    h("2. Materiales y método")
    paragraph("Se fijó la revisión ac6755f de taiga-back [3]. En tareas, incidencias e historias de usuario se seleccionó una función para elegir el serializador, una para comprobar condiciones al guardar y otra para decidir el cierre. Se tomó una muestra intencional de nueve funciones para comparar los tres recursos. Se ejecutaron sus cuerpos originales con dobles de prueba en lugar de la infraestructura de Django.")
    paragraph("El guion aisladas.py registró los destinos de las decisiones con Coverage.py [4]. Se construyó una base de doce casos nominales y se añadieron 38 casos alternativos y de rechazo. Para aislar el efecto de by_ref, se retiró únicamente una consulta por referencia por módulo. Todos los conjuntos se ejecutaron sobre el mismo código sin mutar y sobre las mismas 32 variantes dirigidas, una modificación por variante.")
    note("Ejemplo del control","En tareas, las acciones retrieve y by_ref seleccionan el mismo serializador. Una variante que reconozca solo la primera acción conserva el resultado de retrieve y cambia el resultado de by_ref. El caso adicional comprueba precisamente esa diferencia.")
    end()
    start("Investigación aplicada   /   02","Resultados y discusión","El control retira tres entradas concretas sin cambiar las ramas recorridas.")
    table([["Conjunto","Casos correctos","Ramas","Detectados","Supervivientes"],["Base propia","12 / 12","29 / 58","6 / 32","26"],["Sin by_ref","47 / 47","58 / 58","29 / 32","3"],["Ampliado","50 / 50","58 / 58","32 / 32","0"]],[24,21,16,19,20])
    paragraph("Tabla 1. Cada caso correcto es una ejecución sobre las funciones originales. Un mutante se cuenta una sola vez cuando al menos una prueba distingue su salida o excepción de la esperada.",9.2,12.3)
    h("3. Efecto observado")
    paragraph("La base cubrió el 50 % de las ramas y detectó el 18,75 % de los mutantes. Al pasar de 47 a 50 casos, la cobertura permaneció en 100 % y la detección pasó de 90,625 % a 100 %. La mejora de 9,375 puntos porcentuales proviene de tres cambios en los selectores de serializador, uno por recurso. El control conservaba la consulta retrieve, que ya recorría la salida compartida con by_ref.")
    h("4. Interpretación y límites")
    paragraph("Probar un representante por salida puede omitir entradas que tienen el mismo destino, pero significados distintos para el usuario. El equipo debería conservar casos explícitos para ambos modos de consulta y comprobar la clase de serializador devuelta. Una revisión que solo mire el porcentaje de ramas habría considerado equivalentes los dos conjuntos mayores.")
    paragraph("Los mutantes se eligieron deliberadamente y las pruebas adicionales se diseñaron con conocimiento del código. La muestra es pequeña y las tres implementaciones comparten patrones. El resultado describe esas variantes y no permite extrapolar un porcentaje de defectos evitados, estimar fiabilidad en producción ni calificar la suite completa de Taiga.")
    h("5. Conclusión y reproducción")
    paragraph("En las nueve funciones estudiadas, conservar las consultas por referencia mejora la detección sin cambiar la cobertura. Para reproducirlo, ejecutar python scripts/aisladas.py RUTA_RAIZ_TAIGA desde el proyecto y contrastar los archivos de casos y mutaciones en evidencias/aisladas/.")
    h("Referencias")
    refs([("[1]","ISO/IEC (2023). 25010. SQuaRE. Product quality model. IEC, segunda edición.","https://webstore.iec.ch/en/publication/90024"),
          ("[2]","Calabrese, J. et al. (2017). Assistant for the Evaluation of Software Product Quality Characteristics Proposed by ISO/IEC 25010 Based on GQM-Defined Metrics. CACIC, UNLP.","https://sedici.unlp.edu.ar/handle/10915/66260"),
          ("[3]","Taiga. taigaio/taiga-back. Revisión ac6755f. Código y pruebas de los tres componentes.",URL),
          ("[4]","Coverage.py. Branch coverage measurement. Documentación de la medición de ramas.","https://coverage.readthedocs.io/en/latest/branch.html")])
    end()
    c.save()

def informe():
    global y
    api=load("integracion/resumen.json")
    a=api["total"]
    sel=st["seleccion"]
    backend=st["backend"]
    init("Informe_Taiga.pdf","Evaluación de la calidad del backend de Taiga","INFORME FINAL")
    start("Escuela Profesional de Ingeniería de Sistemas","Evaluación de la calidad del backend de Taiga",sz=31)
    y=block("Tareas, incidencias e historias de usuario en un sistema de gestión ágil",M,y,T,14.5,19,"Book",slate)+21
    box(M,y,T,146,navy)
    label(M+18,y+24,"UNIVERSIDAD NACIONAL DE SAN AGUSTÍN DE AREQUIPA",9,"Bold",gold)
    label(M+18,y+48,"Calidad de Software    /    1704254    /    Semestre 2026-B",11,"Head","#ffffff")
    for i,au in enumerate(authors):
        label(M+18,y+79+i*21,au,11.8,"Book","#ffffff")
    y+=168
    h("Resumen ejecutivo")
    paragraph(f"Se estudió el código de {backend['archivos']} archivos Python de Taiga y se profundizó en los {sel['archivos']} archivos de tres módulos. Para evaluar si una ampliación de pruebas mejora la verificación del producto, se combinaron métricas de complejidad, puntos de función, pruebas locales con PostgreSQL y un experimento de mutación sobre nueve funciones.")
    table([["Indicador","Resultado del estudio"],
        ["Complejidad ciclomática",f"{sel['cc_mayor_10']} de {sel['funciones']} funciones superan 10. El máximo es 25 en la exportación de historias."],
        ["Tamaño funcional",f"{n(pf['pf'],2)} PF ajustados para nueve transacciones seleccionadas."],
        ["Pruebas de integración",f"{a['aprobadas']} de {a['pruebas']} pruebas aprobadas en la ejecución ampliada. Se comprobaron {a['cumplidos']} de {a['requisitos']} requisitos con éxito."],
        ["Ramas en los tres paquetes",f"{a['cubiertas_antes']} de {a['ramas']} en la referencia y {a['cubiertas_despues']} de {a['ramas']} con los nuevos casos."],
        ["Detección de cambios", "La suite aislada ampliada detectó 32/32 mutaciones dirigidas. El control detectó 29/32 con igual cobertura de ramas."]],[30,70],9.55)
    note("Decisión técnica","Conservar ambos modos de consulta. En la ampliación de incidencias, las 77 pruebas pasaron en el original y en la variante que redujo la complejidad de 11 a 4. Las páginas 11 y 12 explican el cambio y la demora observada con diez clientes.")
    end()
    start("01   /   Caso y alcance","¿Qué conviene verificar antes de una actualización?","Una persona que coordina el trabajo necesita que el estado guardado coincida con la ficha consultada, los recuentos del tablero y la exportación.")
    h("Usuarios y evidencia de la necesidad")
    paragraph("En Taiga, quien desarrolla registra avances en tareas, incidencias e historias [1]. Quien coordina el proyecto puede exportar esos registros para preparar informes [9]. Si un filtro oculta una historia, el equipo podría dejarla fuera de la planificación aunque la ficha siga disponible.")
    paragraph("En mayo de 2026 un usuario informó que, tras filtrar por historias sin épica, la lista apareció vacía aunque otras vistas mostraban los registros. El equipo comunicó la corrección [10]. El caso ilustra por qué conviene contrastar vistas. Aquí se probó el filtro por estado. El caso histórico queda fuera del recuento de defectos.")
    h("Por qué se seleccionó Taiga")
    paragraph("La consulta del 13 de diciembre de 2026 registró 858 estrellas en taigaio/taiga-back, por encima del mínimo de 500 comunicado por el equipo. Las estrellas justifican la elegibilidad. La calidad se evalúa aparte. La aplicación emplea Python y Django con una adaptación de Django REST Framework. Su estructura permite comparar tres recursos con operaciones similares.")
    table([["Alcance","Unidad observada","Uso legítimo del resultado"],
           ["Backend","527 archivos en taiga/","Describir tamaño y distribución de complejidad."],
           ["Tres módulos","34 archivos de producción","Comparar código, pruebas y cobertura de las funciones seleccionadas."],
           ["API local","18 comprobaciones y 150 lecturas","Verificar contratos y observar latencias bajo una carga concreta."],
           ["Muestra aislada","9 funciones y 32 mutantes","Estimar qué cambios distinguen las aserciones diseñadas."]],[21,32,47])
    h("Viabilidad de un servicio de evaluación")
    paragraph("Taiga ofrece mantenimiento y actualizaciones para instalaciones propias [11]. Un equipo que las gestiona por su cuenta podría contratar una revisión independiente antes de actualizar. Recibiría las pruebas repetibles, un tablero y una recomendación sobre sus flujos críticos. La oferta existente también supone competencia.")
    note("Escenario ilustrativo, pendiente de validación comercial","Con 12 horas a S/ 30 y S/ 40 de infraestructura, una revisión costaría S/ 400. A un precio hipotético de S/ 500, quedarían S/ 100 por revisión antes de costos fijos e impuestos. Una preparación inicial de S/ 600 se recuperaría con seis revisiones. Ninguna cifra representa una venta ni una tarifa comprobada.")
    end()
    start("02   /   Método","Modelo de producto y proceso de evaluación","Se seleccionaron atributos pertinentes para una API y se definieron reglas de decisión verificables.")
    paragraph("ISO/IEC 25010:2023 [3] organiza el modelo de producto. El estudio cubre adecuación funcional, eficiencia de desempeño y mantenibilidad. La adaptación de ISO/IEC/IEEE 12207:2026 [4] organiza la configuración, la verificación y la revisión de evidencia. GQM [5] vincula cada objetivo con una pregunta y una medida.")
    table([["Pregunta de calidad","Indicador","Regla del estudio"],
      ["¿Se conservan los datos y los estados?","Contratos aprobados / contratos definidos.","6 de 6 por módulo. Verificar alta, detalle, edición, CSV, filtros y rechazo sin versión."],
      ["¿Cuánto tarda una lectura válida?","Media y p95 de 50 GET consecutivos por módulo.","p95 de hasta 250 ms en cada módulo y ninguna respuesta incorrecta."],
      ["¿La ampliación recorre más ramas?","Ramas cubiertas / ramas medibles, antes y después.","Ganancia global de al menos una rama y cero regresiones entre casos originales."],
      ["¿Las pruebas distinguen cambios?","Mutaciones detectadas / mutaciones aplicadas.","Mejorar la detección sin fallos sobre la versión original de las funciones."],
      ["¿Dónde priorizar revisión?","Funciones con CC mayor que 10 sobre todas las funciones.","Revisar cada exceso. La complejidad es un criterio de prioridad."]],[30,29,41],9.35)
    paragraph("La cobertura de requisitos describe lo ejecutado del inventario que se definió para el estudio. No mide todas las funciones ofrecidas por el producto. Los umbrales son decisiones académicas para este laboratorio y no provienen de una certificación.")
    h("Flujo de control y trazabilidad")
    paragraph("Se fijó el commit y se separaron producción, migraciones y pruebas. Se midió el código sin modificarlo. Después se compararon las pruebas originales y ampliadas sobre el mismo alcance. Las mediciones temporales se hicieron por separado, sin instrumentar cobertura. Cada caso de aceptación conserva un identificador, el resultado y su enlace a JUnit.")
    paragraph("En la interpretación de McCall, la corrección y la eficiencia se observan durante la operación. La facilidad de prueba y la mantenibilidad orientan la revisión. Se usan prácticas de medición y gestión de configuración de CMMI para organizar evidencias. Una comprobación documental de brechas inspirada en SCAMPI no permite otorgar un nivel de madurez organizacional.")
    note("Control reproducible","La distribución del código, las versiones y las decisiones se detallan en los anexos Plan de calidad y Método estático. El registro de trazabilidad identifica las 18 comprobaciones y permite contrastarlas con los XML de ejecución.")
    end()
    start("03   /   Producto","Tamaño y complejidad del código","Las historias reúnen la función más compleja. Las incidencias presentan la mayor proporción de funciones por encima del umbral de revisión.")
    tabla=[["Alcance","Archivos","NCLOC","CLOC","LOC","Funciones","CC > 10","Máx."]]
    for label_,key in zip(["Backend","Tareas","Incidencias","Historias","Selección"],["backend",*mods,"seleccion"]):
        v=st[key]
        tabla.append([label_,*[n(v[k]) for k in ["archivos","ncloc","cloc","loc","funciones","cc_mayor_10","cc_max"]]])
    table(tabla,[18,12,13,11,12,14,12,8],9.1,4.5)
    paragraph("LOC suma líneas de código y de comentario. Se excluyeron 270 archivos de migraciones. Las 5 247 líneas seleccionadas incluyen 401 de comentario (7,64 %). La suma de los tres módulos ya está incluida en el backend. Los comentarios pueden contener licencias o separadores, de modo que su densidad no mide la utilidad de la documentación.")
    h("Prioridades que se desprenden de los datos")
    table([["Módulo","Proporción con CC > 10","Método de mayor complejidad","Decisión"],
        ["Tareas","3 / 69 (4,35 %)","tasks_to_csv, CC 17","Verificar texto con coma y tilde."],
        ["Incidencias","4 / 50 (8,00 %)","IssueViewSet.filters_data, CC 17","Comprobar recuentos por estado."],
        ["Historias","3 / 117 (2,56 %)","userstories_to_csv, CC 25","Contrastar el CSV con el dato original."]],[18,21,34,27],9.1,4.6)
    paragraph("Nueve de las diez funciones priorizadas corresponden a exportar, filtrar o actualizar datos. La restante valida relaciones al guardar una incidencia. La mediana de CC es 2 en los tres paquetes. El promedio o la mediana, por sí solos, ocultarían las funciones que justifican las pruebas adicionales.")
    h("Halstead y dependencias")
    table([["Paquete","Volumen sumado","Dificultad mediana","Esfuerzo sumado","Importa / lo importan"]]+
          [[name,n(st[m]["volumen"],2),n(st[m]["dificultad_mediana"],2),n(st[m]["esfuerzo"],2),f"{st[m]['dependencias_externas']} / {st[m]['dependientes_externos']}"] for name,m in zip(names,mods)],[17,19,22,20,22],8.9,4.3)
    paragraph("Radon calcula el volumen y el esfuerzo por archivo [6]. Se suman los resultados locales sin fusionar vocabularios. La dificultad mediana es por archivo. Las dependencias son módulos internos distintos que cruzan la frontera de cada paquete. Estos conteos no equivalen a horas de trabajo ni a defectos.",9.55,13.5)
    end()
    start("04   /   Tamaño funcional","Nueve operaciones y una frontera común","La estimación separa cuánto trabajo funcional ofrece la API de cuántas líneas de código ocupa su implementación.")
    paragraph("La frontera comprende el alta, la lectura por identificador y la actualización de estado de tareas, incidencias e historias. En los tres casos, el alta y la edición introducen datos y la consulta recupera la ficha. El catálogo de configuración que comparten los recursos se cuenta una vez. Las pruebas complementarias de filtros y exportación no amplían esta estimación.")
    table([["Elemento","Conteo","Cálculo","Puntos"],
           ["Entradas externas","5 simples y 1 media","5 × 3 + 1 × 4","19"],
           ["Consultas externas","3 medias","3 × 4","12"],
           ["Ficheros internos","3 simples y 1 medio","3 × 5 + 1 × 7","22"],
           ["Salidas y ficheros externos","Sin elementos en la frontera","0","0"],
           ["Total sin ajustar","9 transacciones y 4 ficheros","19 + 12 + 22","53"]],[31,34,22,13])
    paragraph("Se adoptaron los pesos de las diapositivas 17 a 19 de la clase de métricas. Los catorce factores técnicos se valoraron entre 0 y 5 y sumaron 33. El factor de ajuste fue 0,65 + 0,01 × 33 = 0,98. El resultado fue 53 × 0,98 = <b>51,94 puntos de función</b>.")
    h("Sensibilidad de la estimación")
    paragraph("Disminuir en uno cada factor técnico, con un mínimo de cero, da 46,11 PF. Aumentarlos en uno, con un tope de cinco, da 58,30 PF. Se trata de escenarios de juicio, sin significado de intervalo estadístico. Si se simplifica solo la configuración compartida, la estimación pasa a 49,98 PF. El inventario y las justificaciones permiten que otro evaluador revise los supuestos.")
    h("Cálculo manual de control")
    paragraph("El método get_serializer_class de tareas (api.py, líneas 75 a 82) contiene dos decisiones. La CC es 1 + 2 = 3. Bajo la convención de Radon aparecen 2 operadores y 3 operandos distintos, con 2 y 4 apariciones totales. El vocabulario es 5 y la longitud es 6.")
    note("Resultados de Halstead","Volumen = 6 × log₂(5) = 13,93. Dificultad = (2 / 2) × (4 / 3) = 1,33. Esfuerzo = volumen × dificultad = 18,58, usando los valores sin redondear. Estos cálculos corresponden a un solo método. El anexo de medición estática conserva el desglose.")
    end()
    start("05   /   Integración","Comportamiento de la API con PostgreSQL","La ampliación conserva las pruebas de referencia y añade seis verificaciones por recurso. El código de producción se mantiene fijo.")
    paragraph("El entorno usa Python 3.10.19, Django 3.2.25 y PostgreSQL 16.2. La referencia comprende los archivos de integración test_tasks.py, test_issues.py y test_userstories.py del repositorio. El cliente de pruebas de Django entra en el enrutamiento de la aplicación y consulta una base local efímera con las migraciones de Taiga. La sesión utiliza la fixture de acceso del proyecto.")
    tabla=[["Recurso","Base aprobada","Ampliada aprobada","Contratos","Ramas antes","Ramas después"]]
    for nombre,k in zip([*names,"Total"],[*mods,"total"]):
        v=api[k]
        tabla.append([nombre,f"{v['aprobadas_antes']} / {v['pruebas_antes']}",f"{v['aprobadas']} / {v['pruebas']}",f"{v['cumplidos']} / {v['requisitos']}",f"{v['cubiertas_antes']} / {v['ramas']}",f"{v['cubiertas_despues']} / {v['ramas']}"])
    table(tabla,[17,15,18,15,17,18],9.1)
    dr=a["cubiertas_despues"]-a["cubiertas_antes"]
    dl=a["lineas_despues"]-a["lineas_antes"]
    paragraph(f"La cobertura de ramas pasó de {pct(a['cubiertas_antes'],a['ramas'])} a {pct(a['cubiertas_despues'],a['ramas'])}, una diferencia de <b>{n(dr*100/a['ramas'],2)} puntos porcentuales</b> ({dr} ramas netas). Las sentencias ejecutadas pasaron de {a['lineas_antes']} a {a['lineas_despues']} de {a['lineas']}, con {dl} adicionales. Coverage.py cuenta sentencias y destinos de rama [7]. Estos denominadores son diferentes de las líneas físicas y de los caminos independientes de McCabe.")
    paragraph("Se observaron cinco ramas nuevas y dos ausentes en la segunda ejecución. Las dos últimas corresponden a propietarios sin elementos. Dos pruebas independientes recuperaron ambos caminos. El saldo neto se calculó antes del control y a partir de cifras sin redondear.")
    h("Qué se comprobó en cada recurso")
    paragraph("Los casos verifican el alta con estado inicial, la lectura por identificador, la persistencia del estado tras editar, la exportación de un asunto con coma y tilde, el conteo de filtros y el rechazo de una edición sin versión. El cambio de estado se comprueba con una nueva lectura. Para la edición rechazada se verifica también que el estado original se conserve.")
    paragraph(f"De los {a['requisitos']} contratos planificados se aprobaron {a['cumplidos']}. La proporción de contratos con resultados incorrectos fue {pct(a['requisitos']-a['cumplidos'],a['requisitos'])}. En tres pruebas posteriores, una por recurso, el estado editado coincidió en la ficha, los recuentos por estado y el CSV. Estos controles se informan por separado de las 188 pruebas.")
    note("Incidencia de entorno resuelta","En un ensayo de diagnóstico sin migraciones fallaron tres conteos de filtros porque faltaba la función reduce_dim. La migración 0046 del paquete projects la crea. Se repitieron los casos con el esquema completo. Se registra una causa de entorno y se excluye del recuento de defectos del producto.")
    end()
    start("06   /   Desempeño","Lectura de fichas bajo carga local","Se registraron tiempos de extremo a extremo dentro del cliente de pruebas de Django, sin transporte HTTP externo ni renderizado de navegador.")
    paragraph("Cada recurso se preparó con datos sintéticos, un proyecto y una ficha. Se descartaron cinco lecturas de calentamiento y se cronometraron 50 consultas consecutivas de la misma ficha, con un solo cliente y sin medición de cobertura. El p95 es la observación 48 de los 50 tiempos ordenados. El criterio local propuesto fue p95 de hasta 250 ms y cero respuestas incorrectas por recurso.")
    tabla=[["Recurso","Media (ms)","p50 (ms)","p95 (ms)","Máx. (ms)","Errores","Decisión"]]
    for nombre,k in zip(names,mods):
        v=api[k]
        tabla.append([nombre,*[n(v[key],2) for key in ("latencia_media_ms","p50_ms","p95_ms","max_ms")],f"{v['errores']} / 50","Cumple" if v['p95_ms']<=250 and v['errores']==0 else "Revisar"])
    table(tabla,[18,15,13,13,15,11,15],9.25)
    h("Percentil 95 por recurso")
    escala=max(250,max(api[k]["p95_ms"] for k in mods))
    for k,nombre in zip(mods,names):
        val=api[k]["p95_ms"]
        label(M,y+11,nombre,9.5,"Head")
        box(M+88,y+2,336,10,tint)
        box(M+88,y+2,336*val/escala,10,teal if val<=250 else "#A54825")
        box(M+88+336*250/escala,y,1,15,navy)
        label(W-M,y+11,n(val,2)+" ms",9.2,"Bold",teal,True)
        y+=24
    paragraph("Cada barra parte de cero. La marca vertical señala el límite de 250 ms. Los valores dependen del equipo y de su carga al ejecutar el estudio.",9.15,12.8)
    h("Resultados y límites")
    paragraph(f"En conjunto se observaron {a['errores']} respuestas incorrectas entre {a['peticiones']} solicitudes. La media global fue {n(a['latencia_media_ms'],2)} ms. El máximo observado de memoria residente del proceso de pruebas fue {n(a['rss_max_mib'],2)} MiB. El tiempo medio de CPU de ese proceso por solicitud fue {n(a['cpu_media_ms'],2)} ms. Estas mediciones incluyen al cliente de pruebas y excluyen el proceso separado de PostgreSQL.")
    paragraph("La ejecución mide una lectura repetida con datos pequeños. Para estimar capacidad serían necesarios otros volúmenes de datos, usuarios simultáneos, varias repeticiones y una instalación comparable a la de los usuarios. Este ensayo no permite pronosticar disponibilidad mensual ni tiempo medio entre fallos.")
    note("Dónde verificar la medición","Los tres archivos tiempos_*.csv contienen todas las muestras y el estado de cada respuesta. En resumen.json se guardan los estadísticos por recurso y el agregado. El p95 global se obtiene ordenando las 150 mediciones, no promediando percentiles.")
    end()
    start("07   /   Mejora verificable","Qué detectan las pruebas que la cobertura omite","Un segundo experimento aisló nueve funciones originales. Las dependencias externas se sustituyeron por dobles para poder comprobar cada decisión.")
    h("Cobertura y detección en tres conjuntos propios")
    stocks()
    table([["Recurso","Casos base y final","Ramas base y final","Detectados en la base","Detectados al final"]]+
       [[names[i],f"{u['antes']['casos']} y {u['despues']['casos']}",f"{u['antes']['cubiertas']} y {u['despues']['cubiertas']} de {u['antes']['ramas']}",f"{u['antes']['detectados']} / {u['antes']['mutantes']}",f"{u['despues']['detectados']} / {u['despues']['mutantes']}"] for i,u in enumerate(ais["modulos"][m] for m in mods)],[17,21,22,22,18],9.15)
    paragraph("La base de 12 casos recorrió 29/58 ramas y detectó 6/32 mutantes. Al incorporar 38 casos, se recorrieron 58/58 ramas y se detectaron los 32 cambios artificiales. En ambos conjuntos, todas las pruebas pasaron sobre las funciones originales.")
    h("El control que explica la diferencia")
    paragraph("Al retirar solamente las tres consultas por referencia, los 47 casos restantes siguieron recorriendo todas las ramas. Sobrevivieron tres mutantes. Una consulta por identificador ya recorría el mismo camino, pero no podía detectar una variante que dejara de reconocer la segunda acción. Incluir ambas entradas añadió 9,375 puntos porcentuales de detección sin aumentar la cobertura.")
    paragraph("El código original no se reescribió. La mejora entregada es una ampliación ejecutable de las pruebas, con casos de aceptación y una verificación específica de los selectores. Los 32 cambios se aplicaron individualmente en memoria. Una mutación artificial no equivale a un defecto observado en producción.")
    note("Decisión de mantenimiento","Conservar los tres casos by_ref. Al revisar una actualización, comprobar las acciones que comparten una condición aunque el indicador de ramas ya alcance el 100 %. El detalle del experimento se encuentra en el artículo y en evidencias/aisladas/.")
    end()
    start("08   /   Decisión y seguimiento","Resultados de aceptación y límites","La decisión se refiere a la batería evaluada y al entorno de laboratorio. La adopción en un equipo real requiere otra validación.")
    tmp=list(csv.DictReader((E/"integracion"/"pruebas.csv").open(encoding="utf-8-sig")))
    bz={(r["modulo"],r["prueba"]):r["resultado"] for r in tmp if r["fase"]=="antes"}
    reg=sum(bz[(r["modulo"],r["prueba"])]=="ok" and r["resultado"]!="ok" for r in tmp if r["fase"]=="despues" and r["origen"]=="Taiga")
    ok=[a["requisitos"]==a["cumplidos"]==18,all(api[m]["p95_ms"]<=250 and api[m]["errores"]==0 for m in mods),dr>0 and reg==0,ais["total"]["despues"]["detectados"]>ais["total"]["antes"]["detectados"]]
    tabla=[["Objetivo GQM","Evidencia","Resultado"]]
    for i,(nom,med) in enumerate([
        ("G1 · Adecuación funcional",f"{a['cumplidos']} de 18 comprobaciones de contrato aprobadas."),
        ("G2 · Desempeño local",f"Mayor p95 entre recursos de {n(max(api[m]['p95_ms'] for m in mods),2)} ms. Respuestas incorrectas = {a['errores']}."),
        ("G3 · Cobertura y regresión",f"Cambio de {dr} ramas y {reg} regresiones identificadas."),
        ("G4 · Detección dirigida","6/32 mutantes en la base y 32/32 en la ampliación.")]):
        tabla.append([nom,med,"Cumple" if ok[i] else "Revisar"])
    tabla.append(["G5 · Analizabilidad","10 funciones priorizadas, 9 de ellas en tres familias comunes.","Revisión dirigida"])
    table(tabla,[32,47,21],9.6)
    h("Fallas y defectos")
    paragraph("Una falla es una manifestación observada. Un defecto es una causa confirmada. Las incidencias que administra Taiga como parte de un proyecto son datos de la aplicación. Tampoco se incluyen los mutantes artificiales, las fallas por omitir migraciones ni todas las entradas abiertas de GitHub.")
    paragraph("Para la muestra de tres paquetes se tomó el denominador de 5,247 KLOC. " + ("En las pruebas finales no se confirmó un defecto único del producto. La densidad observada en esta ejecución es 0 / 5,247 = 0 defectos por KLOC. Hace falta una serie histórica depurada para estimar la densidad de defectos reportados en uso real." if a["pruebas"]==a["aprobadas"] else "La densidad requiere separar las fallas pendientes de las causas comprobadas. Consultar el registro de hallazgos antes de inferir defectos."))
    h("Revisión de la decisión")
    paragraph("Se propone que otra persona repita los casos del módulo, contraste el XML con la matriz y deje una decisión firmada con su evidencia. La aceptación de un despliegue también requiere validar la utilidad con usuarios representativos. En especial, conviene observar si el filtro y la ficha les permiten distinguir estados sin ambigüedad.")
    note("Dictamen del laboratorio",("Se cumplen las cuatro reglas cuantitativas. Se recomienda integrar las pruebas añadidas a la regresión del equipo y mantener en revisión los diez puntos de complejidad." if all(ok) else "Quedan criterios por revisar. Repetir los casos fuera de umbral en las mismas condiciones y documentar la causa antes de recomendar la aceptación.")+" El estudio no otorga certificación ni sustituye una prueba de carga o una evaluación de uso real.")
    end()
    start("09   /   Evidencia","Cómo revisar y reproducir el estudio","El paquete conserva el código de análisis, los resultados originales, el tablero y las instrucciones para repetir las mediciones.")
    table([["Pregunta del revisor","Ubicación dentro del paquete"],
       ["¿Qué código se analizó?","evidencias/repositorio.json y el archivo taiga-base.zip. Revisar commit y SHA-256 antes de medir."],
       ["¿Cómo se calculó cada indicador?","anexos/Metodo_estatico.md y Tamano_funcional.md. Revisar las filas de archivos, funciones y factores en evidencias/."],
       ["¿Qué casos y mutaciones se usaron?","evidencias/aisladas/ contiene casos, sustituciones, resultados por función y el control sin by_ref."],
       ["¿Qué pasó al ejecutar la API?","evidencias/integracion/ contiene JUnit, trazabilidad, tiempos y cobertura por archivo. Los datos del tablero provienen de estos resultados."],
       ["¿Qué decisiones se proponen?","anexos/Plan_de_calidad.md, registro de hallazgos, artículo y guía de sustentación. README.md detalla la ejecución."]],[36,64],9.45)
    h("Referencias y materiales")
    refs([
        ("[1]","Taiga. Funciones de gestión ágil, historias e incidencias. taiga.io. Consulta del 13 de diciembre de 2026.","https://taiga.io/"),
        ("[2]","Taiga. Repositorio taigaio/taiga-back. Código, CHANGELOG y pruebas de integración. Revisión "+COM+".",URL),
        ("[3]","ISO/IEC (2023). 25010. Systems and software Quality Requirements and Evaluation (SQuaRE). Product quality model. Segunda edición. Ficha pública de IEC.","https://webstore.iec.ch/en/publication/90024"),
        ("[4]","ISO/IEC/IEEE (2026). 12207. Systems and software engineering. Software life cycle processes. Ficha pública de IEC.","https://webstore.iec.ch/en/publication/113447"),
        ("[5]","Calabrese, J., Muñoz, R., Pasini, A., Esponda, S., Boracchia, M. y Pesado, P. (2017). Assistant for the Evaluation of Software Product Quality Characteristics Proposed by ISO/IEC 25010 Based on GQM-Defined Metrics. CACIC, UNLP.","https://sedici.unlp.edu.ar/handle/10915/66260"),
        ("[6]","Radon. Introduction to Code Metrics. Convenciones de complejidad y medidas de Halstead.","https://radon.readthedocs.io/en/latest/intro.html"),
        ("[7]","Coverage.py. Branch coverage measurement. Recuento de destinos de ramas.","https://coverage.readthedocs.io/en/latest/branch.html"),
        ("[8]","Silva Fernández, J. M. Calidad de Software, UNSA 2026-B. Métricas, diap. 13–19, 28 y 35–36. Producto, diap. 8–13. ISO 12207, diap. 19–23. Sílabo y rúbrica del trabajo final.",None),
        ("[9]","TaigaTeam (2022). Making CSV reports. Guía de exportación para hojas de cálculo.","https://community.taiga.io/t/making-csv-reports/163"),
        ("[10]","Taiga Community (18 de mayo de 2026). Reporte y respuesta sobre el filtro de historias sin épica.","https://community.taiga.io/t/bug-backlog-not-displaying-user-stories-after-applying-no-epic-filter/8840"),
        ("[11]","Taiga. Deployment &amp; pricing options. Servicios de soporte y mantenimiento para instalaciones propias.","https://taiga.io/deployment-pricing-options/")])
    paragraph("Las mediciones principales se realizaron el 13 de diciembre de 2026. Los controles de propietarios y coherencia y la consulta de las fuentes 9 a 11 corresponden al día 14. Los títulos de las fuentes web son enlaces.",9.1,13)
    end()
    informe_incidencias()
    c.save()

def informe_incidencias():
    global y
    ext=load("incidencias/resumen.json")
    ref=load("refactor/resumen.json")
    carga=load("carga/resumen.json")
    start("10   /   Incidencias     •     15 de diciembre","Integración y control de las ediciones",
          "Diaz Ticona Sebastian   /   Área de sustentación · Calidad funcional de la API de incidencias")
    paragraph("Una incidencia puede recibir cambios desde dos fichas abiertas. La prueba comprueba si el sistema conserva el trabajo ya guardado. Cada caso compara la respuesta HTTP y los datos persistidos en PostgreSQL. El módulo se midió de nuevo por separado, con 11 archivos y la misma revisión del backend.")
    h("De 55 a 77 pruebas sobre el código original")
    paragraph("Se repitieron 49 casos de Taiga y seis de la matriz inicial. Se incorporaron los dos controles de propietarios y coherencia y 20 casos nuevos. Los mismos 77 se ejecutaron sobre una copia con un único método refactorizado. Las tres ejecuciones comparten casos y se informan por separado de las 188 pruebas del estudio general.")
    filas=[["Código y pruebas","Aprobadas","Sentencias","Ramas","Cobertura de ramas"]]
    for k,titulo in [("base","Original · referencia"),("ampliada","Original · ampliada"),("variante","Variante · ampliada")]:
        f=ext["fases"][k]
        filas.append([titulo,f"{f['aprobadas']} / {f['pruebas']}",f"{f['sentencias_cubiertas']} / {f['sentencias']}",f"{f['ramas_cubiertas']} / {f['ramas']}",n(f["cobertura_pct"],2)+" %"])
    table(filas,[27,16,17,15,25])
    paragraph(f"La cobertura del original aumentó {n(ext['variacion_pp'],2)} puntos porcentuales. Las ocho ramas adicionales incluyen cinco validaciones de relaciones de proyecto y tres caminos de cierre y sprint. La referencia de hoy cubrió 74 ramas. La ejecución conjunta del día 13 cubrió 73. No se aisló la causa de esa diferencia.")
    h("Qué debe ocurrir cuando se guarda una incidencia")
    table([["Casos","Situación","Criterio que se comprobó"],
      ["IS01–05","Alta incompleta o versión inválida","HTTP 400. El dato persiste sin alteración o se evita un alta adicional."],
      ["IS06–07","Dos ediciones con la misma versión","Se rechaza repetir el cambio de asunto. Se conserva el asunto si la otra edición solo modifica el estado."],
      ["IS08–11","Consulta por referencia","Se puede usar el número o el slug del proyecto. Una consulta incompleta se rechaza."],
      ["IS12","Cierre y reapertura","La fecha de cierre se asigna y se borra al reabrir."],
      ["IS13–20","Relaciones de la incidencia","Se aceptan catálogos propios y se rechazan los ajenos. Se mantiene el orden de los mensajes. Se puede retirar el sprint."]],[14,32,54],9.1,5)
    note("Decisión de aceptación","Las dos versiones cumplieron los 20 casos nuevos. Un rechazo esperado cuenta como acierto si también deja los datos en el estado previsto. Incidencias.html permite consultar cada requisito y su evidencia en los XML.")
    end()
    start("11   /   Mejora y carga","Una regla para cinco validaciones",
          "Se comparó una variante desechable de IssueViewSet.pre_conditions_on_save con la fuente original de Taiga. El repositorio de origen quedó intacto.")
    paragraph("El método verifica sprint, estado, severidad, prioridad y tipo. La variante recorre una tabla ordenada de campos y mensajes en lugar de mantener cinco condiciones repetidas. Si encuentra una discrepancia devuelve el mensaje de la primera relación inválida. Si todos los valores son válidos continúa la validación heredada.")
    table([["Indicador","Original","Variante","Decisión"],
      ["Complejidad del método",str(ref["original"]["cc"]),str(ref["variante"]["cc"]),"Queda por debajo del umbral de revisión de 10."],
      ["Líneas del método","17","13","Conservar el orden y la traducción de los mensajes."],
      ["Pruebas de la API","77 / 77","77 / 77","Sin regresiones observadas en este conjunto."],
      ["Ramas pendientes","34 de 116","34 de 110","Al cambiar el código cambia el denominador."]],[29,16,16,39],9.2)
    paragraph("En un ensayo separado, cada relación podía faltar, pertenecer al proyecto o pertenecer a otro. Se contrastaron las 3⁵ = 243 combinaciones con una regla independiente. En ambas versiones, 32 continuaron y 211 se rechazaron con el mensaje previsto. Los nombres de campo dinámicos exigen atención al renombrarlos.")
    h("Rendimiento bajo lecturas simultáneas")
    paragraph("Cada nivel envió 100 consultas HTTP locales a la misma ficha de prueba. Se usaron sesiones independientes de una cuenta sintética. Se descartaron 32 calentamientos. El p95 es la duración en la posición 95 de cada serie ordenada.")
    table([["Clientes","Correctas","Mediana","p95","GET por segundo"]]+[
        [str(t["clientes"]),str(t["medidas"]-t["errores"])+" / 100",n(t["mediana_ms"],2)+" ms",n(t["p95_ms"],2)+" ms",n(t["solicitudes_s"],2)] for t in carga],[16,18,22,19,25],9.15)
    paragraph("Al pasar de cinco a diez clientes, el p95 se multiplicó por 2,60 y la tasa de servicio disminuyó. El servidor y el generador de carga compartieron el equipo. La prueba local usó una ronda por nivel. El umbral de 250 ms de la página 7 corresponde a otro protocolo, con el cliente interno y sin conexiones HTTP.")
    note("Recomendación","Mantener los 77 casos y presentar el cambio a revisión. Antes de estimar capacidad, repetir con varias cuentas y datos, alternar el orden de carga y medir tiempos de base de datos. Los anexos Refactor.md y Carga.md documentan las mediciones.")
    end()

if __name__ == "__main__":
    if "--solo-informe" not in sys.argv:
        articulo()
    if "--solo-articulo" not in sys.argv:
        informe()
