"""Original vector scenes, selected from approved Spanish visual cues."""
import re, math, unicodedata
def norm(s):
    return ''.join(x for x in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(x)!='Mn')
MOTIFS=[
('guitar','guitarra|mastil|cuerdas|instrumento|pua'),('piano','piano|tecla|teclado'),('phone','telefono|auricular|llamada|cabina'),
('road','carretera|autopista|coche|retrovisor|viaje|camino|asfalto'),('sea','mar|puerto|barco|olas|costa|agua|marea'),
('clock','reloj|minuto|calendario|tiempo|segundo'),('stage','escenario|microfono|concierto|foco|teatro|telon|estudio'),
('window','ventana|persiana|cristal|habitacion'),('door','puerta|portal|hotel|pasillo'),('book','papel|libro|cuaderno|hoja|carta|tinta|partitura'),
('sky','cielo|sol|luna|estrella|nube|amanecer|atardecer|horizonte'),('tree','arbol|bosque|rama|jardin|hojas'),
('butterfly','mariposa|alas|vuelo'),('train','tren|vagon|estacion|and[eé]n'),('record','vinilo|disco|tocadiscos|surco'),
('city','ciudad|calle|edificio|azotea|barrio'),('fire','fuego|llama|vela|ceniza')]
def draw_scene(d,cue,cy,a,seed,scene):
    # All marks live in the safe illustration window, away from title/captions.
    cue=norm(str(cue))
    tags=[(m.start(),kind) for kind,rx in MOTIFS if (m:=re.search(r'\b(?:'+rx+r')\w*',cue))]
    kind=min(tags)[1] if tags else ['record','sky','book','window'][scene%4]
    cream='#F5DCCD';dark='#17141F'; muted=tuple(int(c*.52+20) for c in a)
    def xy(x,y): return (int(540+x),int(cy+y))
    def box(x,y,z,w): return (*xy(x,y),*xy(z,w))
    def ln(points,c=cream,w=6): d.line([xy(*p) for p in points],fill=c,width=w,joint='curve')
    def poly(points,c=a): d.polygon([xy(*p) for p in points],fill=c)
    def oval(x,y,z,w,c=a,o=None,ww=3): d.ellipse(box(x,y,z,w),fill=c,outline=o,width=ww)
    def rect(x,y,z,w,c=dark,o=None,r=12): d.rounded_rectangle(box(x,y,z,w),radius=r,fill=c,outline=o,width=4)
    def arc(x,y,z,w,start,end,c=cream,ww=5): d.arc(box(x,y,z,w),start,end,fill=c,width=ww)
    # A print-like frame and sparse halftone retain a common identity.
    rect(-430,-290,430,290,dark,muted,24)
    for i in range(13):
        for j in range(9):
            if (i+j+scene)%3==0:
                x=-396+66*i;y=-253+62*j
                oval(x,y,x+2,y+2,muted)
    oval(-224,-219,224,219,None,muted,2)
    if kind=='guitar':
        oval(-183,-30,105,192,a);oval(-105,-83,67,108,a);oval(-58,-12,28,73,dark)
        poly([(-13,-3),(35,18),(176,-200),(130,-222)],cream)
        rect(108,-239,172,-170,a)
        for k in range(4): ln([(-45+k*9,134),(141+k*5,-192)],dark,2)
    elif kind=='piano':
        rect(-221,-124,221,147,cream,muted,13)
        for k in range(1,9): ln([(-221+k*49,-120),(-221+k*49,145)],dark,3)
        for k in [1,2,4,5,6,8]: rect(-238+k*49,-118,-205+k*49,23,dark,r=6)
    elif kind=='phone':
        rect(-185,-95,185,208,a,cream,28);oval(-106,-61,106,151,dark);oval(-58,-13,58,103,a)
        for k in range(9):
            t=k*math.tau/10; x=int(77*math.cos(t));y=45+int(77*math.sin(t));oval(x-8,y-8,x+8,y+8,cream)
        arc(-241,-200,241,26,198,342,cream,41); oval(-238,-128,-146,-47,cream);oval(145,-128,237,-47,cream)
    elif kind=='road':
        oval(-96,-212,96,-20,a);poly([(-260,244),(-36,-55),(36,-55),(260,244)],muted)
        for y in [-26,23,104,197]: ln([(0,y),(0,y+19+y//10)],cream,5)
        ln([(-246,241),(-34,-52)],a,5);ln([(246,241),(34,-52)],a,5)
    elif kind=='sea':
        oval(-83,-195,83,-29,a)
        for j in range(6):
            ln([(x,int(10*math.sin(x/35+j))+j*25) for x in range(-315,316,5)],a if j%2 else cream,3)
        poly([(-39,12),(114,12),(81,49),(-17,49)],cream)
        poly([(27,5),(27,-106),(91,5)],a)
    elif kind=='clock':
        oval(-179,-179,179,179,dark,a,10)
        for i in range(12):
            t=i*math.tau/12
            ln([(149*math.cos(t),149*math.sin(t)),(165*math.cos(t),165*math.sin(t))],cream,4)
        ln([(0,-109),(0,0),(72,39)],cream,8);oval(-12,-12,12,12,a)
    elif kind=='stage':
        poly([(-213,-238),(-312,171),(-34,171)],muted);poly([(213,-238),(34,171),(312,171)],muted)
        oval(-179,115,179,175,None,cream,4);rect(-42,-141,42,18,a,cream,37)
        for k in range(4): ln([(-31,-102+k*13),(31,-102+k*13)],dark,3)
        arc(-69,-112,69,63,0,180,cream,9);ln([(0,62),(0,134),(-86,134),(86,134)],cream,7)
    elif kind in ('window','door'):
        rect(-153,-204,153,196,muted,a,6);rect(-124,-173,124,165,dark,cream,4)
        if kind=='window':
            oval(-86,-135,6,-43,a);ln([(0,-172),(0,166)],cream);ln([(-123,-3),(123,-3)],cream)
        else: oval(78,-6,95,11,cream)
    elif kind=='book':
        poly([(-220,-99),(-117,-124),(0,-79),(117,-124),(220,-99),(220,119),(108,101),(0,144),(-108,101),(-220,119)],cream)
        ln([(0,-78),(0,144)],dark,6)
        for k in range(5):
            ln([(-190,-55+k*29),(-104,-71+k*29),(-32,-46+k*29)],muted,3)
            ln([(32,-46+k*29),(104,-71+k*29),(190,-55+k*29)],muted,3)
    elif kind=='sky':
        oval(-106,-218,106,-6,a)
        poly([(-360,190),(-190,-27),(-52,132),(28,49),(177,180),(250,75),(355,190)],muted)
        ln([(-346,198),(347,198)],cream,4)
    elif kind=='tree':
        ln([(0,202),(-15,22),(0,-157)],a,18)
        for k in range(5):
            x=-(70+k*22) if k%2 else 70+k*22;y=-125+k*37
            ln([(-9,33+k*10),(x,y)],cream,5);oval(x-31,y-31,x+31,y+10,a)
    elif kind=='butterfly':
        for sign in (-1,1):
            poly([(0,59),(sign*41,-121),(sign*183,-190),(sign*197,-20),(sign*125,52),(sign*147,154),(sign*66,130)],a)
            ln([(0,39),(sign*132,-107),(sign*151,-52)],cream,5)
        ln([(0,-49),(0,95)],cream,13)
    elif kind=='train':
        rect(-160,-156,160,119,a,cream,39);rect(-127,-115,127,-23,dark,cream,10)
        oval(-113,40,-71,82,cream);oval(71,40,113,82,cream)
        ln([(-80,118),(-178,223)],cream,5);ln([(80,118),(178,223)],cream,5)
    elif kind=='city':
        for i in range(8):
            x=-310+i*79;top=-67-(seed+i*41+scene*17)%137
            rect(x,top,x+61,155,muted,a,4)
            for y in range(top+20,140,21): rect(x+15,y,x+25,y+9,cream,r=0)
        ln([(-330,157),(330,157)],cream,4)
    elif kind=='fire':
        poly([(-77,117),(-105,10),(-61,36),(-47,-79),(4,-172),(20,-44),(79,-89),(113,16),(79,117)],a)
        poly([(-24,109),(-40,63),(15,-21),(48,62),(23,109)],cream)
        ln([(-124,151),(124,151)],muted,8)
    else:
        for r in range(190,42,-14): oval(-r,-r,r,r,None,a if r%4==0 else muted,3)
        oval(-49,-49,49,49,a);oval(-8,-8,8,8,dark)
        ln([(154,-162),(204,-170),(243,-111),(187,35)],cream,7)
    return kind
