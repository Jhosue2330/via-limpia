"""Genera video/index.html (montaje del tráiler en HyperFrames) a partir de la lista de tomas."""
import json

TOTAL = 70.5
# (toma, inicio, fin, segundo de la toma donde empieza, zoom inicial, zoom final, entrada)
SHOTS = [
    ('amanecer', 0.0, 4.6, 0.2, 1.00, 1.07, 'fade'),
    ('basura', 4.6, 8.8, 0.1, 1.04, 1.14, 'flash'),
    ('piru', 11.4, 15.4, 0.4, 1.00, 1.08, 'flash'),
    ('corre', 15.4, 18.6, 1.2, 1.00, 1.06, 'punch'),
    ('combo', 18.6, 21.4, 0.6, 1.02, 1.08, 'punch'),
    ('jetpack', 21.4, 24.4, 0.8, 1.00, 1.08, 'punch'),
    ('meta', 24.4, 31.4, 1.4, 1.00, 1.10, 'flash'),
    ('parque_aereo', 31.4, 35.6, 0.3, 1.00, 1.05, 'flash'),
    ('camina', 35.6, 38.1, 0.4, 1.00, 1.06, 'punch'),
    ('vivero', 38.1, 39.3, 0.5, 1.00, 1.05, 'punch'),
    ('tienda', 39.3, 41.7, 0.4, 0.78, 0.81, 'punch'),
    ('carga', 41.7, 43.9, 0.2, 1.00, 1.06, 'punch'),
    ('planta', 43.9, 45.7, 0.3, 1.00, 1.08, 'punch'),
    ('riega', 45.7, 46.9, 0.3, 1.00, 1.05, 'punch'),
    ('crece', 46.9, 51.1, 0.1, 1.00, 1.05, 'flash'),
    ('florece', 51.1, 53.4, 0.3, 1.00, 1.07, 'punch'),
    ('dia_catedral', 53.4, 55.1, 0.4, 1.02, 1.08, 'flash'),
    ('letras', 55.1, 56.6, 0.6, 1.02, 1.08, 'punch'),
    ('tarde', 56.6, 58.3, 0.5, 1.02, 1.08, 'flash'),
    ('noche', 58.3, 60.5, 0.5, 1.02, 1.09, 'flash'),
    ('noche_final', 60.5, 70.5, 0.0, 1.00, 1.08, 'flash'),
]

html, js = [], []


def j(code):
    js.append(code)


for i, (name, a, b, off, z0, z1, entry) in enumerate(SHOTS):
    d = round(b - a, 3)
    if name == 'tienda':   # la tienda arriba, el texto en la franja de abajo
        j("tl.set('#w%d',{transformOrigin:'50%% 0%%'},0);" % i)
    html.append('<div class="shot" id="w%d"><video id="v%d" class="clip" src="assets/video/%s.mp4" muted playsinline '
                'data-start="%s" data-duration="%s" data-media-start="%s" data-track-index="0"></video></div>' % (i, i, name, a, d, off))
    j("tl.fromTo('#w%d',{scale:%s},{scale:%s,duration:%s,ease:'none'},%s);" % (i, z0, z1, d, a))
    if entry == 'flash':
        j("tl.fromTo('#flash',{opacity:0.95},{opacity:0,duration:0.45,ease:'power2.out',immediateRender:false},%s);" % a)
    elif entry == 'punch':
        j("tl.fromTo('#v%d',{scale:1.22},{scale:1,duration:0.38,ease:'power4.out',immediateRender:false},%s);" % (i, a))
        j("tl.fromTo('#flash',{opacity:0.35},{opacity:0,duration:0.22,immediateRender:false},%s);" % a)


def text(tid, a, b, inner, cls, anim='slam', z=20):
    html.append('<div id="%s" class="clip layer %s" data-start="%s" data-duration="%s" data-track-index="2" style="z-index:%d">'
                '<div class="in" id="%s-in">%s</div></div>' % (tid, cls, a, round(b - a, 3), z, tid, inner))
    el = "'#%s-in'" % tid
    if anim == 'slam':
        j("tl.fromTo(%s,{scale:2.6,opacity:0},{scale:1,opacity:1,duration:0.28,ease:'power4.in'},%s);" % (el, a))
        j("tl.fromTo(%s,{x:-14},{x:0,duration:0.25,ease:'elastic.out(2,0.2)',immediateRender:false},%s);" % (el, a + 0.28))
        j("tl.to(%s,{scale:1.07,duration:%s,ease:'none'},%s);" % (el, round(max(0.1, b - a - 0.75), 3), a + 0.53))
    elif anim == 'rise':
        j("tl.fromTo(%s,{y:90,opacity:0},{y:0,opacity:1,duration:0.6,ease:'power3.out'},%s);" % (el, a))
    elif anim == 'slide':
        j("tl.fromTo(%s,{x:-900,opacity:0},{x:0,opacity:1,duration:0.55,ease:'expo.out'},%s);" % (el, a))
    elif anim == 'pop':
        j("tl.fromTo(%s,{scale:0.2,opacity:0,rotation:-8},{scale:1,opacity:1,rotation:0,duration:0.45,ease:'back.out(2.2)'},%s);" % (el, a))
    j("tl.to(%s,{opacity:0,duration:0.22},%s);" % (el, round(b - 0.23, 3)))


# Apertura
text('t_ciudad', 0.9, 4.45, '<p class="kicker">EN EL CORAZÓN DE LOS ANDES</p><h1 class="gold huge">HUANCAYO</h1>', 'low', 'rise')
text('t_basura', 5.2, 8.7, '<h2 class="alert">LA BASURA<br>INVADE LAS VÍAS</h2>', 'center', 'slam')
text('t_alguien', 8.85, 9.55, '<h2 class="white">ALGUIEN</h2>', 'center', 'slam')
text('t_alguien2', 9.55, 11.38, '<h2 class="gold">NO SE VA A<br>QUEDAR MIRANDO</h2>', 'center', 'slam')
# Piru
text('t_piru', 12.0, 15.3, '<div class="bar"><h1>PIRU</h1><p>EL GUARDIÁN DE LAS VÍAS</p></div>', 'third', 'slide')
# La carrera
text('t_corre', 15.5, 16.4, '<h2 class="gold">¡CORRE!</h2>', 'low', 'slam')
text('t_salta', 16.4, 17.3, '<h2 class="white">¡SALTA!</h2>', 'low', 'slam')
text('t_esquiva', 17.3, 18.55, '<h2 class="alert">¡ESQUIVA!</h2>', 'low', 'slam')
text('t_recoge', 18.8, 21.3, '<h2 class="green">¡RECOGE!</h2><p class="sub">COMBOS Y PODERES</p>', 'low', 'slam')
text('t_vuela', 21.6, 24.3, '<h2 class="gold">¡VUELA!</h2><p class="sub">CON EL JETPACK</p>', 'low', 'slam')
text('t_llega', 24.8, 28.4, '<div class="stars"><span id="s1">★</span><span id="s2">★</span><span id="s3">★</span></div><h2 class="gold">¡LLEGA AL BOTADERO!</h2>', 'low', 'rise')
for n, at in ((1, 25.4), (2, 25.9), (3, 26.4)):
    j("tl.fromTo('#s%d',{scale:0,rotation:-180,opacity:0},{scale:1,rotation:0,opacity:1,duration:0.45,ease:'back.out(3)'},%s);" % (n, at))
html.append('<div id="velo" class="clip layer" data-start="28.5" data-duration="2.9" data-track-index="1" style="z-index:10"><div class="in dark" id="velo-in"></div></div>')
j("tl.fromTo('#velo-in',{opacity:0},{opacity:0.86,duration:0.6},28.5);")
text('t_comienzo', 28.9, 31.35, '<p class="kicker">PERO LIMPIAR LA CIUDAD</p><h2 class="white">ES SOLO EL<br><span class="gold">COMIENZO</span></h2>', 'center', 'slam')
# El parque
text('t_parque', 32.0, 35.5, '<p class="kicker">BIENVENIDO A</p><h1 class="green huge">MI PARQUE<br>WANKA</h1>', 'center', 'pop')
for tid, a, b, n, word, cls in (
        ('t_camina', 35.75, 38.0, '', 'EXPLORA', 'white'),
        ('t_compra', 39.4, 41.6, '1', 'COMPRA', 'gold'),
        ('t_lleva', 41.85, 43.85, '2', 'LLÉVALO', 'white'),
        ('t_planta', 44.0, 45.65, '3', '¡PLANTA!', 'green'),
        ('t_riega', 45.75, 46.85, '4', '¡RIEGA!', 'blue')):
    badge = '<span class="num">%s</span>' % n if n else ''
    text(tid, a, b, '<div class="step">%s<h2 class="%s">%s</h2></div>' % (badge, cls, word),
         'lowleft lowest' if tid == 't_compra' else 'lowleft', 'slam')
text('t_crece', 47.2, 51.0, '<h2 class="green">MÍRALOS CRECER</h2><p class="sub">DE LA SEMILLA AL GRAN ÁRBOL</p>', 'low', 'rise')
text('t_vida', 51.3, 53.3, '<h2 class="gold">¡HAZ FLORECER<br>TU CIUDAD!</h2>', 'center', 'pop')
text('t_dia', 53.5, 55.0, '<h2 class="white">DE DÍA</h2>', 'low', 'slam')
text('t_cat', 55.15, 56.55, '<h2 class="gold">TU HUANCAYO</h2>', 'low', 'slam')
text('t_tarde', 56.7, 58.2, '<h2 class="orange">AL ATARDECER</h2>', 'low', 'slam')
text('t_noche', 58.4, 60.4, '<h2 class="blue">BAJO LA NOCHE</h2>', 'low', 'slam')
# Cierre
html.append('<div id="velo2" class="clip layer" data-start="60.5" data-duration="10" data-track-index="1" style="z-index:10"><div class="in dark" id="velo2-in"></div></div>')
j("tl.fromTo('#velo2-in',{opacity:0},{opacity:0.45,duration:0.8},60.5);")
j("tl.to('#velo2-in',{opacity:0.82,duration:0.7},64.0);")
text('t_logo', 60.9, 64.0, '<div id="rays"></div><h1 class="logo">VÍA LIMPIA</h1><p class="ribbon">HUANCAYO, UNA CIUDAD LIMPIA</p>', 'center', 'slam')
j("tl.fromTo('#rays',{rotation:0,opacity:0},{rotation:40,opacity:0.55,duration:3.0,ease:'none'},60.9);")
text('t_fin', 64.1, 70.5,
     '<h1 class="logo small">VÍA LIMPIA</h1><h2 class="white question">¿LISTO PARA<br><span class="gold">LIMPIAR TU CIUDAD?</span></h2>'
     '<p class="tags">CORRE · RECOGE · PLANTA</p>'
     '<p class="team">Meza Miranda Jhosue Alejandro · Castro Inga Angeli Eliana · Limache Cunyas Cielo Noemí</p>'
     '<p class="uni">Universidad Continental · Desarrollo de Videojuegos · 2026 · ODS 11</p>', 'center', 'pop')
j("tl.fromTo('#fade',{opacity:0},{opacity:1,duration:0.7},69.8);")
j("tl.fromTo('#fade2',{opacity:1},{opacity:0,duration:0.9},0);")
# Barras de cine en la apertura.
j("tl.fromTo('#barTop',{y:0},{y:-140,duration:0.5,ease:'power3.in',immediateRender:false},11.1);")
j("tl.fromTo('#barBot',{y:0},{y:140,duration:0.5,ease:'power3.in',immediateRender:false},11.1);")
# Confeti en la meta y en el logo (posiciones fijas con semilla).
import random
rnd = random.Random(7)
for group, start, dur in (('c1', 25.2, 3.4), ('c2', 61.1, 3.0)):
    bits = []
    for k in range(90):
        x = rnd.uniform(0, 1920)
        c = rnd.choice(['#F4C542', '#2FD15F', '#FF4D5E', '#3EA6FF', '#FF8A2A', '#FFFFFF'])
        bits.append('<i id="%s_%d" style="left:%dpx;background:%s"></i>' % (group, k, x, c))
        t0 = start + rnd.uniform(0, 0.7)
        j("tl.fromTo('#%s_%d',{y:-60,x:0,rotation:0},{y:%d,x:%d,rotation:%d,duration:%.2f,ease:'power1.in'},%.2f);"
          % (group, k, rnd.randint(1150, 1500), rnd.randint(-220, 220), rnd.randint(-720, 720), rnd.uniform(1.5, 2.3), t0))
    html.append('<div id="%s" class="clip layer confetti" data-start="%s" data-duration="%s" data-track-index="3" style="z-index:15">%s</div>'
                % (group, start, dur, ''.join(bits)))

page = '''<!doctype html>
<html lang="es"><head><meta charset="UTF-8"/><meta name="viewport" content="width=1920, height=1080"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
@font-face{font-family:'Juego';src:url('assets/fonts/Titulo.ttf')}
@font-face{font-family:'Golpe';src:url('assets/fonts/Montserrat-Black.ttf')}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1920px;height:1080px;overflow:hidden;background:#000}
#root{position:relative;width:1920px;height:1080px;overflow:hidden;font-family:'Juego'}
.shot{position:absolute;inset:0}.shot video{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover}
#vig{position:absolute;inset:0;z-index:5;background:radial-gradient(ellipse at center,rgba(0,0,0,0) 52%,rgba(0,0,0,0.55) 100%)}
.layer{position:absolute;inset:0;display:flex;pointer-events:none}
.center{align-items:center;justify-content:center;text-align:center}
.low{align-items:flex-end;justify-content:center;text-align:center;padding-bottom:110px}
.lowleft{align-items:flex-end;justify-content:flex-start;padding:0 0 120px 130px}
.lowleft.lowest{padding-bottom:42px}
.third{align-items:flex-end;justify-content:flex-start;padding:0 0 130px 110px}
.in{position:relative}
.dark{position:absolute;inset:0;background:#04140b}
h1,h2{font-family:'Golpe';line-height:1.02;letter-spacing:1px}
h2{font-size:118px}.huge{font-size:190px}
.white,.gold,.green,.alert,.orange,.blue{-webkit-text-stroke:10px #07170d;paint-order:stroke fill;text-shadow:0 14px 34px rgba(0,0,0,0.65)}
.white{color:#FFFDF4}.gold{color:#FFD23F}.green{color:#3BE070}.alert{color:#FF4D4D}.orange{color:#FF9A3C}.blue{color:#6CC4FF}
.kicker{font-size:44px;color:#FFFDF4;letter-spacing:12px;text-shadow:0 4px 16px #000;margin-bottom:8px}
.sub{font-size:44px;color:#FFFDF4;letter-spacing:8px;text-shadow:0 4px 16px #000;margin-top:8px}
.bar{background:linear-gradient(90deg,#0b3d1f 0%,#12662f 70%,rgba(18,102,47,0) 100%);border-left:18px solid #FFD23F;padding:18px 190px 22px 40px}
.bar h1{font-size:170px;color:#FFD23F}.bar p{font-size:50px;color:#FFFDF4;letter-spacing:7px}
.step{display:flex;align-items:center;gap:30px}
.num{display:flex;align-items:center;justify-content:center;width:130px;height:130px;border-radius:65px;background:#FFD23F;color:#07170d;font-family:'Golpe';font-size:78px;box-shadow:0 10px 30px rgba(0,0,0,0.5)}
.stars{font-size:150px;color:#FFD23F;display:flex;justify-content:center;gap:36px;text-shadow:0 0 50px rgba(255,200,40,0.9)}
.stars span{display:inline-block}
.logo{font-size:230px;color:#FFD23F;-webkit-text-stroke:18px #7a3200;paint-order:stroke fill;text-shadow:0 20px 50px rgba(0,0,0,0.7),0 0 90px rgba(255,190,40,0.55);position:relative}
.logo.small{font-size:140px}
.ribbon{position:relative;display:inline-block;margin-top:20px;background:#17913f;color:#fff;font-size:56px;padding:12px 60px;border-radius:60px;border:5px solid #FFFDF4}
#rays{position:absolute;left:50%;top:50%;width:2600px;height:2600px;margin:-1300px 0 0 -1300px;border-radius:1300px;background:repeating-conic-gradient(rgba(255,215,90,0.35) 0deg 7deg,rgba(255,215,90,0) 7deg 20deg)}
.question{font-size:96px;margin-top:34px}
.tags{font-size:52px;color:#3BE070;letter-spacing:12px;margin-top:30px}
.team{font-size:34px;color:#FFFDF4;margin-top:46px}.uni{font-size:28px;color:#BFE3C8;margin-top:10px}
.confetti{display:block;overflow:hidden}.confetti i{position:absolute;top:0;width:16px;height:30px;border-radius:3px}
#flash{position:absolute;inset:0;background:#fffbe8;opacity:0;z-index:30}
#fade,#fade2{position:absolute;inset:0;background:#000;opacity:0;z-index:40}
#barTop,#barBot{position:absolute;left:0;width:1920px;height:130px;background:#000;z-index:12}
#barTop{top:0}#barBot{bottom:0}
#black{position:absolute;inset:0;background:radial-gradient(ellipse at center,#0f3a22 0%,#020805 75%)}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="__T__" data-width="1920" data-height="1080">
<div id="black" class="clip" data-start="8.8" data-duration="2.6" data-track-index="0"></div>
__HTML__
<div id="vig"></div>
<audio id="banda" class="clip" src="assets/audio/mezcla.wav" data-start="0" data-duration="__T__" data-track-index="9" data-volume="1"></audio>
<div id="bars" class="clip" data-start="0" data-duration="11.7" data-track-index="4"><div id="barTop"></div><div id="barBot"></div></div>
<div id="flash"></div><div id="fade"></div><div id="fade2"></div>
</div>
<script>
const tl = gsap.timeline({ paused: true });
__JS__
tl.set({}, {}, __T__);
window.__timelines = window.__timelines || {};
window.__timelines["main"] = tl;
tl.seek(0);
</script></body></html>
'''
page = page.replace('__T__', str(TOTAL)).replace('__HTML__', '\n'.join(html)).replace('__JS__', '\n'.join(js))
open('video/index.html', 'w').write(page)
json.dump({'total': TOTAL, 'shots': SHOTS}, open('video/shots.json', 'w'))
print('index.html listo', len(SHOTS), 'tomas')
