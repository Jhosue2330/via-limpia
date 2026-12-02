"""Genera la narración del tráiler con la voz libre Kokoro (local). Uso:
   ~/.local/share/hf-kokoro-venv/bin/python narracion.py"""
import json, os
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

CACHE = os.path.expanduser('~/.cache/hyperframes/tts')
LINEAS = [
    ('n01', "Huancayo... la ciudad incontrastable."),
    ('n02', "Pero la basura está invadiendo sus calles y sus vías."),
    ('n03', "Y alguien no se va a quedar mirando."),
    ('n04', "Él es Piru. ¡El guardián de las vías!"),
    ('n05', "Corre, salta y esquiva los trenes."),
    ('n06', "Recoge toda la basura, encadena combos, ¡y vuela por los cielos con el yetpac!"),
    ('n07', "Llega al botadero, gana estrellas, ¡y celebra a lo grande!"),
    ('n08', "Pero limpiar la ciudad es solo el comienzo."),
    ('n09', "Bienvenido a Mi Parque Wanka."),
    ('n10', "Camina con libertad, visita el vivero y elige árboles nativos del Perú."),
    ('n11', "Llévalos en tus manos, plántalos y riégalos."),
    ('n12', "Y míralos crecer, desde una pequeña semilla, hasta un gran árbol."),
    ('n13', "Vívelo de día, al atardecer, y bajo la noche andina, junto a la Catedral de Huancayo."),
    ('n14', "Vía Limpia. Huancayo, una ciudad limpia."),
    ('n15', "Corre, recoge, planta. ¿Estás listo para limpiar tu ciudad?"),
]
k = Kokoro(CACHE + '/models/kokoro-v1.0.onnx', CACHE + '/voices/voices-v1.0.bin')
dur = {}
for key, text in LINEAS:
    a, sr = k.create(text, voice='em_alex', speed=1.0, lang='es')
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(idx[0] - 800, 0): idx[-1] + 2400]
    sf.write('voz/%s.wav' % key, a, sr)
    dur[key] = round(len(a) / sr, 2)
    print(key, dur[key], text)
json.dump(dur, open('voz/duraciones.json', 'w'))
print('total', round(sum(dur.values()), 1))
