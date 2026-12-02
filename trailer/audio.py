"""Mezcla la banda sonora: música del juego (se baja cuando habla la voz), narración y efectos."""
import json
import subprocess

A = '../ViaLimpia/Assets/Resources/audio'
TOTAL = 70.5
VOZ = [('n01', 1.0), ('n02', 4.9), ('n03', 8.95), ('n04', 11.8), ('n05', 15.55), ('n06', 18.75), ('n07', 24.6),
       ('n08', 28.8), ('n09', 32.0), ('n10', 35.8), ('n11', 42.0), ('n12', 46.9), ('n13', 53.5), ('n14', 61.1), ('n15', 64.4)]
# (efecto, segundo, volumen, velocidad)
SFX = [('Firework', 0.05, 0.5, 0.5), ('Horn', 4.55, 0.35, 0.9), ('Firework', 8.8, 0.8, 0.45), ('Firework', 9.55, 0.9, 0.45),
       ('Whoosh', 11.2, 0.9, 0.8), ('Star', 12.0, 0.6, 0.9),
       ('Whoosh', 15.3, 0.7, 1.0), ('Jump', 16.4, 0.7, 1.0), ('Whoosh', 17.2, 0.7, 1.2), ('Combo', 18.9, 0.7, 1.0), ('Coin', 19.7, 0.5, 1.0), ('Coin', 20.2, 0.5, 1.1),
       ('PowerUp', 21.4, 0.8, 1.0), ('Victory', 25.0, 0.8, 1.0), ('Star', 25.4, 0.8, 1.0), ('Star', 25.9, 0.8, 1.12), ('Star', 26.4, 0.8, 1.26),
       ('Firework', 25.6, 0.6, 1.0), ('Firework', 26.9, 0.5, 1.2), ('Firework', 28.9, 0.9, 0.45), ('Whoosh', 31.2, 0.9, 0.7), ('Victory', 32.0, 0.5, 1.2),
       ('Whoosh', 35.5, 0.5, 1.1), ('Jump', 37.0, 0.5, 1.0), ('Button', 39.4, 0.8, 1.0), ('Coin', 40.9, 0.9, 1.0), ('Whoosh', 41.6, 0.5, 1.0),
       ('PowerUp', 44.4, 0.6, 1.0), ('Trash', 45.8, 0.6, 0.8), ('Star', 47.7, 0.6, 0.9), ('Star', 48.5, 0.6, 1.0), ('Star', 49.3, 0.6, 1.12), ('Star', 50.1, 0.7, 1.26),
       ('Combo', 51.8, 0.6, 1.0), ('Whoosh', 53.3, 0.6, 0.9), ('Whoosh', 56.5, 0.5, 1.0), ('Whoosh', 58.2, 0.5, 0.8),
       ('Firework', 60.9, 1.0, 0.45), ('Victory', 61.0, 0.8, 1.0), ('Firework', 62.0, 0.5, 1.0), ('Firework', 62.9, 0.4, 1.25), ('Star', 64.2, 0.6, 1.0)]

inputs, f = [], []


def add(path):
    inputs.extend(['-i', path])
    return len(inputs) // 2 - 1


# Música: menú al principio, la del juego cuando aparece Piru.
m1 = add(A + '/SonidoMenu.ogg')
m2 = add(A + '/SonidoJuego.ogg')
fmt = 'aresample=48000,aformat=channel_layouts=stereo'
f.append('[%d]%s,atrim=0:11.6,volume=0.45,afade=t=in:d=1.2,afade=t=out:st=10.9:d=0.7[mA]' % (m1, fmt))
f.append('[%d]%s,atrim=0:%s,volume=0.62,afade=t=in:d=0.15,afade=t=out:st=%s:d=2.2,adelay=11400:all=1[mB]'
         % (m2, fmt, TOTAL - 11.4, TOTAL - 11.4 - 2.2))
f.append('[mA][mB]amix=inputs=2:normalize=0:duration=longest[music]')
vs = []
for i, (k, at) in enumerate(VOZ):
    n = add('voz/%s.wav' % k)
    f.append('[%d]%s,adelay=%d:all=1[v%d]' % (n, fmt, int(at * 1000), i))
    vs.append('[v%d]' % i)
# Voz cálida y clara: filtro, compresión suave, brillo y un poco de sala.
f.append(''.join(vs) + 'amix=inputs=%d:normalize=0:duration=longest,highpass=f=75,'
         'equalizer=f=180:t=q:w=1:g=2.5,equalizer=f=3200:t=q:w=1.2:g=2.5,equalizer=f=7500:t=q:w=1.5:g=-2,'
         'acompressor=threshold=-20dB:ratio=3:attack=8:release=180:makeup=2,aecho=0.9:0.75:38|71:0.09|0.05,volume=1.7,'
         'apad=whole_dur=%s,asplit=2[voice][key]' % (len(vs), TOTAL))
f.append('[music][key]sidechaincompress=threshold=0.02:ratio=6:attack=25:release=420[ducked]')
fx = []
for i, (name, at, vol, speed) in enumerate(SFX):
    n = add(A + '/sfx/%s.ogg' % name)
    f.append('[%d]%s,asetrate=%d,aresample=48000,volume=%s,adelay=%d:all=1[s%d]' % (n, fmt, int(48000 * speed), vol * 0.75, int(at * 1000), i))
    fx.append('[s%d]' % i)
f.append(''.join(fx) + 'amix=inputs=%d:normalize=0:duration=longest[sfx]' % len(fx))
f.append('[ducked][voice][sfx]amix=inputs=3:normalize=0:duration=longest,atrim=0:%s,loudnorm=I=-14:TP=-1.2:LRA=9,aresample=48000[out]' % TOTAL)
cmd = ['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(f), '-map', '[out]', '-c:a', 'pcm_s16le', 'video/assets/audio/mezcla.wav']
subprocess.run(cmd, check=True)
print('mezcla lista')
