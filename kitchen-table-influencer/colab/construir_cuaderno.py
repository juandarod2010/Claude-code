"""Genera KT_Wan21_I2V_Colab.ipynb y CELDAS.md a partir de las celdas de abajo.

Uso: python3 construir_cuaderno.py   (desde esta carpeta)
Fuente única: si cambias una celda, cámbiala aquí y vuelve a correr el script.
"""
import json
import pathlib

AQUI = pathlib.Path(__file__).resolve().parent
API = json.loads((AQUI.parent / "comfyui" / "kt_wan21_i2v_9x16_API.json").read_text())

CELDAS = []


def md(texto):
    CELDAS.append(("markdown", texto.strip("\n")))


def code(titulo, texto):
    CELDAS.append(("code", texto.strip("\n"), titulo))


md("""
# Kitchen Table · Hexo en video (Wan 2.1 imagen a video, Colab gratis)

**Antes de empezar:** *Entorno de ejecución → Cambiar tipo de entorno → GPU T4* (este cuaderno ya lo pide).

Corre las celdas **en orden**. La primera vez tarda 20–30 min (instalación y descarga); después, 10–15 min por sesión.

| Celda | Qué hace | ¿Cada sesión? |
|---|---|---|
| 1 | Revisa que haya GPU | Sí |
| 2 | Conecta tu Google Drive | Sí |
| 3 | Instala ComfyUI (sin interfaz web) | Sí |
| 4 | Descarga los modelos o los copia desde tu Drive | Sí (rápido si ya están en Drive) |
| 5 | Arranca ComfyUI en segundo plano | Sí |
| 6 | Sube las imágenes de Hexo | Cuando cambies imágenes |
| 7 | Pega el plan de clips (ID, imagen, prompt) | Sí |
| 8 | Renderiza, guarda en Drive y exporta 1080×1920 | Sí |
| 9 | (Opcional) Descarga todo en .zip | No |
| 10 | (Opcional) Voz de Hexo con Kokoro (licencia Apache 2.0) | No |

**Reglas de Colab gratis que respeta este cuaderno:** no abre la interfaz web de ComfyUI ni túneles (Colab gratis lo prohíbe: *“bypassing the notebook UI to interact primarily via a web UI”*). Todo se maneja desde estas celdas. Deja la pestaña abierta mientras renderiza.
""")

code("1. Revisar GPU, RAM y disco", r'''
#@title 1. Revisar GPU, RAM y disco
import subprocess
gpu = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True, text=True).stdout.strip()
if not gpu:
    raise SystemExit('No hay GPU. Menú Entorno de ejecución → Cambiar tipo de entorno → T4 GPU, y vuelve a correr esta celda.')
print('GPU:', gpu)
!free -h | head -2
!df -h /content | tail -1
''')

code("2. Conectar Google Drive", r'''
#@title 2. Conectar Google Drive (modelos, recortes y clips quedan guardados)
import os, shutil
from google.colab import drive
drive.mount('/content/drive')
KT = '/content/drive/MyDrive/KitchenTable_Video'
for sub in ['modelos', 'recortes', 'clips', 'clips_1080x1920', 'voz']:
    os.makedirs(f'{KT}/{sub}', exist_ok=True)
try:
    total, usado, libre = shutil.disk_usage('/content/drive/MyDrive')
    print(f'Drive: {libre/1e9:.1f} GB libres de {total/1e9:.1f} GB')
except Exception as e:
    print('No pude leer el espacio de Drive:', e)
print('Carpeta de trabajo:', KT)
''')

code("3. Instalar ComfyUI", r'''
#@title 3. Instalar ComfyUI + nodos GGUF + VideoHelperSuite (~3 min)
%cd /content
!git clone -q https://github.com/comfyanonymous/ComfyUI.git 2>/dev/null || (cd ComfyUI && git pull -q)
!pip install -q -r /content/ComfyUI/requirements.txt
%cd /content/ComfyUI/custom_nodes
!git clone -q https://github.com/city96/ComfyUI-GGUF.git 2>/dev/null || true
!git clone -q https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git 2>/dev/null || true
!pip install -q -r ComfyUI-GGUF/requirements.txt -r ComfyUI-VideoHelperSuite/requirements.txt
!apt-get -qq install -y aria2 > /dev/null
%cd /content
print('Instalación lista')
''')

code("4. Modelos (Drive primero, si no Hugging Face)", r'''
#@title 4. Modelos: se copian desde tu Drive o se descargan (y se guardan en Drive si cabe)
CUANTIZACION = "Q3_K_M" #@param ["Q3_K_M", "Q3_K_S", "Q4_K_S", "Q4_K_M"]
#@markdown Q3_K_M (8,6 GB) es la opción segura en T4 y en Drive gratis. Q4_K_M (11,3 GB) da más calidad pero puede quedarse sin memoria.
TEXTO = "Q4_K_M" #@param ["Q4_K_M", "Q3_K_M"]
ACELERADOR = "lightx2v" #@param ["lightx2v", "causvid"]
#@markdown lightx2v está hecho para imagen a video (4 pasos). CausVid es la alternativa que pediste (6 pasos).
RESERVA_DRIVE_GB = 1.0 #@param {type:"number"}
import os, shutil, subprocess
HF = 'https://huggingface.co'
M = '/content/ComfyUI/models'
LORAS = {
    'lightx2v': ('Kijai/WanVideo_comfy', 'Lightx2v/lightx2v_I2V_14B_480p_cfg_step_distill_rank32_bf16.safetensors'),
    'causvid':  ('Kijai/WanVideo_comfy', 'Wan21_CausVid_14B_T2V_lora_rank32_v2.safetensors'),
}
# (repo, ruta, carpeta). Orden = prioridad para guardar en Drive: primero lo pequeño.
ARCHIVOS = [
    ('Comfy-Org/Wan_2.1_ComfyUI_repackaged', 'split_files/vae/wan_2.1_vae.safetensors', 'vae'),
    (*LORAS[ACELERADOR], 'loras'),
    ('Comfy-Org/Wan_2.1_ComfyUI_repackaged', 'split_files/clip_vision/clip_vision_h.safetensors', 'clip_vision'),
    ('city96/umt5-xxl-encoder-gguf', f'umt5-xxl-encoder-{TEXTO}.gguf', 'text_encoders'),
    ('city96/Wan2.1-I2V-14B-480P-gguf', f'wan2.1-i2v-14b-480p-{CUANTIZACION}.gguf', 'diffusion_models'),
]
CACHE = f'{KT}/modelos'
def libre_drive_gb():
    try: return shutil.disk_usage('/content/drive/MyDrive')[2] / 1e9
    except Exception: return 0
for repo, ruta, carpeta in ARCHIVOS:
    nombre = ruta.split('/')[-1]
    os.makedirs(f'{M}/{carpeta}', exist_ok=True)
    destino, cache = f'{M}/{carpeta}/{nombre}', f'{CACHE}/{nombre}'
    if os.path.exists(destino):
        print('ya está:', nombre); continue
    if os.path.exists(cache):
        print('copiando desde Drive:', nombre)
        shutil.copy(cache, destino); continue
    print('descargando:', nombre)
    subprocess.run(['aria2c', '-q', '-x16', '-s16', '-c', '-d', f'{M}/{carpeta}', '-o', nombre,
                    f'{HF}/{repo}/resolve/main/{ruta}'], check=True)
    gb = os.path.getsize(destino) / 1e9
    if libre_drive_gb() - gb > RESERVA_DRIVE_GB:
        print(f'  guardando en Drive ({gb:.1f} GB) para la próxima sesión...')
        shutil.copy(destino, cache + '.parcial'); os.replace(cache + '.parcial', cache)
    else:
        print(f'  no cabe en Drive ({gb:.1f} GB); la próxima sesión se descarga de nuevo (3–6 min).')
UNET_NAME = f'wan2.1-i2v-14b-480p-{CUANTIZACION}.gguf'
CLIP_NAME = f'umt5-xxl-encoder-{TEXTO}.gguf'
LORA_NAME = LORAS[ACELERADOR][1].split('/')[-1]
PRESET = {'lightx2v': dict(strength=1.0, steps=4, cfg=1.0, sampler='lcm', scheduler='simple'),
          'causvid':  dict(strength=0.5, steps=6, cfg=1.0, sampler='euler', scheduler='simple')}[ACELERADOR]
print('Listo:', UNET_NAME, '|', CLIP_NAME, '|', LORA_NAME, '|', PRESET)
''')

code("5. Arrancar ComfyUI", r'''
#@title 5. Arrancar ComfyUI en segundo plano (sin interfaz web)
POCA_RAM = False #@param {type:"boolean"}
#@markdown Actívalo solo si la celda 8 falla por memoria (RAM): carga y descarga modelos en cada clip, más lento.
import subprocess, time, urllib.request
try: server.kill()
except NameError: pass
args = ['python', 'main.py', '--listen', '127.0.0.1', '--port', '8188']
if POCA_RAM: args += ['--disable-smart-memory', '--cache-none']
log = open('/content/comfyui.log', 'w')
server = subprocess.Popen(args, cwd='/content/ComfyUI', stdout=log, stderr=subprocess.STDOUT)
for _ in range(150):
    try:
        urllib.request.urlopen('http://127.0.0.1:8188/system_stats', timeout=2); print('ComfyUI listo'); break
    except Exception:
        time.sleep(2)
else:
    print('No arrancó. Últimas líneas del registro:'); print(open('/content/comfyui.log').read()[-3000:])
''')

code("6. Imágenes de Hexo", r'''
#@title 6. Imágenes de Hexo → lienzo vertical 480×832
ORIGEN = "Drive (carpeta recortes)" #@param ["Drive (carpeta recortes)", "Subir ahora"]
COLOR_FONDO = "#DEF1F1" #@param {type:"string"}
ALTO_PERSONAJE = 0.55 #@param {type:"slider", min:0.3, max:0.9, step:0.05}
POSICION = "abajo" #@param ["abajo", "centro"]
#@markdown - Recorte (PNG con fondo transparente): se pone sobre el color de fondo, ocupando ALTO_PERSONAJE del alto.
#@markdown - Imagen vertical 9:16 (como hexo_saluda.jpg): se ajusta sin deformar.
import os, glob
from PIL import Image
ENTRADA = '/content/ComfyUI/input'; os.makedirs(ENTRADA, exist_ok=True)
W, H = 480, 832
if ORIGEN.startswith('Drive'):
    fuentes = sorted(glob.glob(f'{KT}/recortes/*.png') + glob.glob(f'{KT}/recortes/*.jp*g') + glob.glob(f'{KT}/recortes/*.webp'))
    if not fuentes: print(f'No hay imágenes en {KT}/recortes. Súbelas ahí desde drive.google.com o usa "Subir ahora".')
else:
    from google.colab import files
    fuentes = []
    for nombre, datos in files.upload().items():
        open(f'{KT}/recortes/{nombre}', 'wb').write(datos); fuentes.append(f'{KT}/recortes/{nombre}')
IMAGENES = {}
for ruta in fuentes:
    img = Image.open(ruta).convert('RGBA')
    base = os.path.splitext(os.path.basename(ruta))[0]
    if abs(img.width / img.height - W / H) < 0.08:          # ya es vertical: llenar el lienzo
        escala = max(W / img.width, H / img.height)
        img = img.resize((round(img.width * escala), round(img.height * escala)), Image.LANCZOS)
        x, y = (img.width - W) // 2, (img.height - H) // 2
        lienzo = Image.new('RGBA', (W, H), COLOR_FONDO); lienzo.alpha_composite(img.crop((x, y, x + W, y + H)))
    else:                                                   # recorte: ponerlo sobre el fondo
        caja = img.getbbox() or (0, 0, img.width, img.height); img = img.crop(caja)
        escala = min(ALTO_PERSONAJE * H / img.height, 0.9 * W / img.width)
        img = img.resize((round(img.width * escala), round(img.height * escala)), Image.LANCZOS)
        x = (W - img.width) // 2
        y = H - img.height - int(H * 0.08) if POSICION == 'abajo' else (H - img.height) // 2
        lienzo = Image.new('RGBA', (W, H), COLOR_FONDO); lienzo.alpha_composite(img, (x, y))
    salida = f'{base}_9x16.png'
    lienzo.convert('RGB').save(f'{ENTRADA}/{salida}')
    IMAGENES[base] = salida
print('Listas:', ', '.join(IMAGENES) or 'ninguna')
if IMAGENES:
    from IPython.display import display
    prev = [Image.open(f'{ENTRADA}/{v}') for v in list(IMAGENES.values())[:6]]
    tira = Image.new('RGB', (W * len(prev), H), 'white')
    for i, p in enumerate(prev): tira.paste(p, (i * W, 0))
    display(tira.resize((tira.width // 3, H // 3)))
''')

code("7. Plan de clips", r'''
#@title 7. Plan de clips: una línea por clip →  ID | imagen | prompt de movimiento
#@markdown La imagen es el nombre del archivo sin extensión (por ejemplo `hexo_saluda`). Si omites la imagen se usa la primera.
#@markdown Escribe el movimiento en inglés (Wan lo entiende mejor). ESTILO se agrega solo al final de cada prompt.
PLAN_TEXTO = """
D01a | hexo_grita | the green hexagon-headed puppet with three eyes and pink glasses gasps in shock, mouth wide open, all three eyes widen, hair shakes
D01b | hexo_saluda | the green hexagon-headed puppet with three eyes and pink glasses waves at the viewer with its free hand and grins, holding a pink marker
"""
ESTILO = "3D stop-motion puppet animation, felt and clay textures, soft studio lighting, plain pale mint background, static camera" #@param {type:"string"}
#@markdown El estilo debe coincidir con la imagen (Hexo: títere 3D de fieltro y arcilla). No lo cambies entre clips.
NEGATIVO = "blurry, low quality, distorted face, only two eyes, missing forehead eye, four eyes, glasses falling off, extra eyes, missing eyes, extra limbs, deformed arms, morphing, melting, flickering, watermark, text, letters, subtitles, logo, static image, overexposed, camera shake" #@param {type:"string"}
DURACION_SEG = 5 #@param {type:"slider", min:2, max:5, step:1}
FPS_SALIDA = 16 #@param [16, 12]
#@markdown 16 fps = 5 s por clip. 12 fps = 6,7 s por clip, movimiento más lento y más “stop-motion”, sin costo extra.
SEED = -1 #@param {type:"integer"}
import os
PLAN = []
primera = next(iter(IMAGENES.values()), None)
for n, linea in enumerate(PLAN_TEXTO.strip().splitlines(), 1):
    partes = [p.strip() for p in linea.split('|')]
    if not partes or not partes[-1]: continue
    if len(partes) == 3: cid, img, prompt = partes
    elif len(partes) == 2: cid, (img, prompt) = f'clip{n:02d}', partes
    else: cid, img, prompt = f'clip{n:02d}', '', partes[0]
    img = IMAGENES.get(os.path.splitext(img)[0], primera) if img else primera
    if img is None: raise SystemExit('Primero corre la celda 6 con al menos una imagen.')
    PLAN.append((cid, img, f'{prompt}, {ESTILO}'))
for cid, img, p in PLAN: print(f'{cid:6} [{img}] {p[:100]}...')
''')

code("8. Renderizar", r'''
#@title 8. Renderizar → Drive (480×832 original + 1080×1920 listo para CapCut)
MAX_MINUTOS = 150 #@param {type:"integer"}
#@markdown Deja de empezar clips nuevos al pasar este tiempo, para no agotar la cuota de GPU del día. Lo ya hecho queda en Drive.
import json, copy, random, time, urllib.request, urllib.error, shutil, os, subprocess
from IPython.display import Video, display
WORKFLOW = json.loads(r"""__WORKFLOW__""")
def enviar(wf):
    req = urllib.request.Request('http://127.0.0.1:8188/prompt', data=json.dumps({'prompt': wf}).encode(),
                                 headers={'Content-Type': 'application/json'})
    try: return json.loads(urllib.request.urlopen(req).read())['prompt_id']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode())
def esperar(pid):
    while True:
        h = json.loads(urllib.request.urlopen(f'http://127.0.0.1:8188/history/{pid}').read())
        if pid in h:
            st = h[pid].get('status', {})
            if st.get('status_str') == 'error':
                raise RuntimeError(json.dumps(st.get('messages', [])[-1:], indent=1)[:3000])
            return h[pid]['outputs']
        time.sleep(5)
frames = ((DURACION_SEG * 16) // 4) * 4 + 1
inicio, tiempos = time.time(), []
for i, (cid, img, prompt) in enumerate(PLAN, 1):
    final = f'{KT}/clips_1080x1920/{cid}_1080x1920.mp4'
    if os.path.exists(final):
        print(f'[{i}/{len(PLAN)}] {cid}: ya existe en Drive, lo salto'); continue
    if (time.time() - inicio) / 60 > MAX_MINUTOS:
        print(f'Tope de {MAX_MINUTOS} min alcanzado. Lo que falta se hace en la próxima sesión (vuelve a correr 1–8).'); break
    wf = copy.deepcopy(WORKFLOW)
    wf['1']['inputs']['unet_name'] = UNET_NAME
    wf['2']['inputs'].update(lora_name=LORA_NAME, strength_model=PRESET['strength'])
    wf['4']['inputs']['clip_name'] = CLIP_NAME
    wf['5']['inputs']['text'] = prompt
    wf['6']['inputs']['text'] = NEGATIVO
    wf['9']['inputs']['image'] = img
    wf['11']['inputs']['length'] = frames
    wf['12']['inputs'].update(seed=SEED if SEED >= 0 else random.randint(0, 2**32 - 1), steps=PRESET['steps'],
                              cfg=PRESET['cfg'], sampler_name=PRESET['sampler'], scheduler=PRESET['scheduler'])
    wf['14']['inputs'].update(frame_rate=FPS_SALIDA, filename_prefix=f'kt/{cid}')
    t0 = time.time(); print(f'[{i}/{len(PLAN)}] {cid}: renderizando (seed {wf["12"]["inputs"]["seed"]})...')
    salida = esperar(enviar(wf))
    for g in salida.get('14', {}).get('gifs', []):
        ruta = f"/content/ComfyUI/output/{g['subfolder']}/{g['filename']}"
        shutil.copy(ruta, f'{KT}/clips/{cid}_480x832.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', ruta, '-vf',
                        'scale=1108:1920:flags=lanczos,crop=1080:1920', '-c:v', 'libx264', '-crf', '18',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', final], check=True)
        tiempos.append(time.time() - t0)
        prom = sum(tiempos) / len(tiempos); quedan = len(PLAN) - i
        print(f'   listo en {tiempos[-1]/60:.1f} min · promedio {prom/60:.1f} min · faltan {quedan} (~{quedan*prom/60:.0f} min)')
        display(Video(ruta, embed=True, width=200))
print(f'Terminado en {(time.time()-inicio)/60:.0f} min. Clips en Drive: {KT}/clips_1080x1920')
''')

code("9. (Opcional) Descargar en .zip", r'''
#@title 9. (Opcional) Descargar los clips 1080×1920 en un .zip
!cd "{KT}" && zip -qr /content/clips_kt.zip clips_1080x1920
from google.colab import files
files.download('/content/clips_kt.zip')
''')

code("10. (Opcional) Voz de Hexo con Kokoro", r'''
#@title 10. (Opcional) Voz de Hexo con Kokoro TTS (modelo Apache 2.0: uso comercial permitido, gratis)
#@markdown Una línea por audio:  ID | texto  o  ID | voz | texto (ef_dora = mamá fuera de cámara). Sale un .wav por línea en la carpeta voz de tu Drive.
LINEAS = """
D01 | Papá, mamá: soy Hexo, tres ojos para encontrar errores. ¿A tu hijo le dio 269? No es flojera. Es un error con nombre.
"""
VOZ = "em_alex" #@param ["em_alex", "ef_dora", "em_santa"]
VELOCIDAD = 1.15 #@param {type:"slider", min:0.8, max:1.4, step:0.05}
!apt-get -qq install -y espeak-ng > /dev/null
!pip install -q "kokoro>=0.9.4" soundfile
from kokoro import KPipeline
import soundfile as sf, numpy as np
from IPython.display import Audio, display
tts = KPipeline(lang_code='e')
for linea in LINEAS.strip().splitlines():
    if '|' not in linea: continue
    p = [x.strip() for x in linea.split('|')]
    cid, voz, texto = (p[0], p[1], '|'.join(p[2:])) if len(p) > 2 else (p[0], VOZ, p[1])
    audio = np.concatenate([a for _, _, a in tts(texto, voice=voz, speed=VELOCIDAD)])
    sf.write(f'{KT}/voz/{cid}.wav', audio, 24000)
    print(cid, f'{len(audio)/24000:.1f} s'); display(Audio(audio, rate=24000))
''')

md("""
### Si algo falla
- **“CUDA out of memory” en la celda 8:** en la celda 4 elige `Q3_K_S`, corre 4 y 5 otra vez y baja `DURACION_SEG` a 4.
- **La sesión se cae sin error (RAM llena):** activa `POCA_RAM` en la celda 5 y córrela de nuevo.
- **“Cannot connect to a GPU backend”:** se acabó tu cuota gratis de GPU por hoy. Vuelve mañana; lo renderizado está en Drive y la celda 8 salta lo que ya existe.
- **Ver el error del servidor:** `!tail -60 /content/comfyui.log`
- **Hexo pierde un ojo o se deforma:** una sola acción por clip, verbos simples, usa las imágenes de medio cuerpo (la cara más grande se conserva mejor); prueba otro `SEED`.
- **Movimiento muy rápido:** `FPS_SALIDA = 12`.
""")


def construir():
    wf = json.dumps(API, ensure_ascii=False)
    nb_cells, md_out = [], ["# Celdas del cuaderno, en orden\n",
                            "Generado por `construir_cuaderno.py`. Lo más fácil es abrir `KT_Wan21_I2V_Colab.ipynb` en Colab; "
                            "si prefieres pegar a mano, crea una celda de código por bloque, en este orden.\n"]
    for c in CELDAS:
        if c[0] == "markdown":
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": c[1].splitlines(True)})
            continue
        _, src, titulo = c
        src = src.replace("__WORKFLOW__", wf)
        nb_cells.append({"cell_type": "code", "execution_count": None, "metadata": {"cellView": "form"},
                         "outputs": [], "source": src.splitlines(True)})
        md_out.append(f"\n## {titulo}\n\n```python\n{src}\n```\n")
    nb = {"nbformat": 4, "nbformat_minor": 0,
          "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
                       "kernelspec": {"display_name": "Python 3", "name": "python3"},
                       "language_info": {"name": "python"}},
          "cells": nb_cells}
    (AQUI / "KT_Wan21_I2V_Colab.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1))
    (AQUI / "CELDAS.md").write_text("".join(md_out))
    print("ok:", len(nb_cells), "celdas")


if __name__ == "__main__":
    construir()
