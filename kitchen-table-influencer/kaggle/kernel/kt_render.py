"""Kitchen Table · render de Hexo en Kaggle (GPU gratis, sin interfaz web).

Lee de un dataset de Kaggle: config.json, plan.txt, voces.txt (opcional), recortes/*.jpg|png y el workflow API.
Deja en /kaggle/working: clips_1080x1920/*.mp4, clips_480x832/*.mp4, voz/*.wav, resumen.json y comfyui.log.

Pruebas locales sin GPU: KT_ENTRADA=<carpeta> KT_SALIDA=<carpeta> KT_COMFY=<ComfyUI> KT_CPU=1 KT_SIN_DESCARGA=1
"""
import copy, glob, json, os, random, shutil, subprocess, sys, time, urllib.error, urllib.request

T0 = time.time()
ENV = os.environ.get


def buscar_entrada():
    if ENV("KT_ENTRADA"):
        return ENV("KT_ENTRADA")
    for p in glob.glob("/kaggle/input/**/plan.txt", recursive=True):
        return os.path.dirname(p)
    sys.exit("No encontré plan.txt en /kaggle/input")


ENTRADA = buscar_entrada()
SALIDA = ENV("KT_SALIDA", "/kaggle/working")
COMFY = ENV("KT_COMFY", "/tmp/ComfyUI")
CPU = ENV("KT_CPU") == "1"
CFG = {
    "cuantizacion": "Q3_K_M", "texto": "Q4_K_M", "acelerador": "lightx2v", "duracion_seg": 5, "fps_salida": 16,
    "max_minutos": 600, "dos_gpus": False, "seed": -1, "color_fondo": "#DEF1F1",
    "estilo": "3D stop-motion puppet animation, felt and clay textures, soft studio lighting, plain pale mint background, static camera",
    "negativo": "blurry, low quality, distorted face, only two eyes, missing forehead eye, four eyes, glasses falling off, extra eyes, "
                "missing eyes, extra limbs, deformed arms, morphing, melting, flickering, watermark, text, letters, subtitles, logo, "
                "static image, overexposed, camera shake",
    "voz": "em_alex", "velocidad_voz": 1.15,
}
CFG.update(json.load(open(f"{ENTRADA}/config.json")) if os.path.exists(f"{ENTRADA}/config.json") else {})
RESUMEN = {"inicio": time.strftime("%Y-%m-%d %H:%M:%S"), "config": CFG, "clips": [], "errores": []}
for sub in ("clips_1080x1920", "clips_480x832", "voz"):
    os.makedirs(f"{SALIDA}/{sub}", exist_ok=True)


def log(*a):
    print(f"[{(time.time() - T0) / 60:5.1f} min]", *a, flush=True)


def sh(cmd, **kw):
    log("$", cmd if isinstance(cmd, str) else " ".join(cmd))
    return subprocess.run(cmd, shell=isinstance(cmd, str), check=True, **kw)


def guardar_resumen():
    RESUMEN["minutos_total"] = round((time.time() - T0) / 60, 1)
    json.dump(RESUMEN, open(f"{SALIDA}/resumen.json", "w"), indent=1, ensure_ascii=False)


# 1. GPU
try:
    RESUMEN["gpu"] = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                                    capture_output=True, text=True).stdout.strip().splitlines()
except FileNotFoundError:
    RESUMEN["gpu"] = []
log("GPU:", RESUMEN["gpu"] or "ninguna")
if not RESUMEN["gpu"] and not CPU:
    sys.exit("No hay GPU: activa el acelerador T4 en el kernel.")

# 2. ComfyUI + nodos
if not os.path.exists(f"{COMFY}/main.py"):
    sh(["git", "clone", "-q", "--depth", "1", "https://github.com/comfyanonymous/ComfyUI.git", COMFY])
    for repo in ("city96/ComfyUI-GGUF", "Kosinkadink/ComfyUI-VideoHelperSuite"):
        sh(["git", "clone", "-q", "--depth", "1", f"https://github.com/{repo}.git", f"{COMFY}/custom_nodes/{repo.split('/')[1]}"])
    sh([sys.executable, "-m", "pip", "install", "-q", "-r", f"{COMFY}/requirements.txt",
        "-r", f"{COMFY}/custom_nodes/ComfyUI-GGUF/requirements.txt",
        "-r", f"{COMFY}/custom_nodes/ComfyUI-VideoHelperSuite/requirements.txt", "huggingface_hub"])

# 3. Modelos
LORAS = {"lightx2v": "Lightx2v/lightx2v_I2V_14B_480p_cfg_step_distill_rank32_bf16.safetensors",
         "causvid": "Wan21_CausVid_14B_T2V_lora_rank32_v2.safetensors"}
ARCHIVOS = [
    ("city96/Wan2.1-I2V-14B-480P-gguf", f"wan2.1-i2v-14b-480p-{CFG['cuantizacion']}.gguf", "diffusion_models"),
    ("city96/umt5-xxl-encoder-gguf", f"umt5-xxl-encoder-{CFG['texto']}.gguf", "text_encoders"),
    ("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/vae/wan_2.1_vae.safetensors", "vae"),
    ("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/clip_vision/clip_vision_h.safetensors", "clip_vision"),
    ("Kijai/WanVideo_comfy", LORAS[CFG["acelerador"]], "loras"),
]
NOMBRES = {}
for repo, ruta, carpeta in ARCHIVOS:
    nombre = os.path.basename(ruta)
    destino = f"{COMFY}/models/{carpeta}/{nombre}"
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    NOMBRES[carpeta] = nombre
    if os.path.exists(destino):
        continue
    if ENV("KT_SIN_DESCARGA") == "1":
        open(destino, "wb").close()
        continue
    from huggingface_hub import hf_hub_download
    t = time.time()
    p = hf_hub_download(repo, ruta, local_dir="/tmp/hf")
    os.replace(p, destino)
    log(f"descargado {nombre} ({os.path.getsize(destino) / 1e9:.1f} GB, {time.time() - t:.0f} s)")
PRESET = {"lightx2v": dict(strength=1.0, steps=4, cfg=1.0, sampler="lcm", scheduler="simple"),
          "causvid": dict(strength=0.5, steps=6, cfg=1.0, sampler="euler", scheduler="simple")}[CFG["acelerador"]]

# 4. Imágenes → 480×832
from PIL import Image

W, H = 480, 832
os.makedirs(f"{COMFY}/input", exist_ok=True)
IMAGENES = {}
for ruta in sorted(glob.glob(f"{ENTRADA}/recortes/*")):
    if not ruta.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        continue
    img = Image.open(ruta).convert("RGBA")
    base = os.path.splitext(os.path.basename(ruta))[0]
    lienzo = Image.new("RGBA", (W, H), CFG["color_fondo"])
    if abs(img.width / img.height - W / H) < 0.08:
        esc = max(W / img.width, H / img.height)
        img = img.resize((round(img.width * esc), round(img.height * esc)), Image.LANCZOS)
        x, y = (img.width - W) // 2, (img.height - H) // 2
        lienzo.alpha_composite(img.crop((x, y, x + W, y + H)))
    else:
        img = img.crop(img.getbbox() or (0, 0, img.width, img.height))
        esc = min(0.55 * H / img.height, 0.9 * W / img.width)
        img = img.resize((round(img.width * esc), round(img.height * esc)), Image.LANCZOS)
        lienzo.alpha_composite(img, ((W - img.width) // 2, H - img.height - int(H * 0.08)))
    lienzo.convert("RGB").save(f"{COMFY}/input/{base}_9x16.png")
    IMAGENES[base] = f"{base}_9x16.png"
log("imágenes:", ", ".join(IMAGENES))

# 5. Plan
PLAN = []
for n, linea in enumerate(open(f"{ENTRADA}/plan.txt", encoding="utf-8").read().strip().splitlines(), 1):
    partes = [p.strip() for p in linea.split("|")]
    if len(partes) != 3 or linea.lstrip().startswith("#"):
        continue
    cid, img, prompt = partes
    if os.path.splitext(img)[0] not in IMAGENES:
        RESUMEN["errores"].append(f"{cid}: no existe la imagen {img}")
        continue
    PLAN.append((cid, IMAGENES[os.path.splitext(img)[0]], f"{prompt}, {CFG['estilo']}"))
log(f"plan: {len(PLAN)} clips")

# 6. Servidores ComfyUI (uno por GPU si dos_gpus)
GPUS = ["0", "1"] if CFG["dos_gpus"] and len(RESUMEN["gpu"]) >= 2 else ["0"]
SERVIDORES = []
for i, g in enumerate(GPUS):
    puerto = 8188 + i
    args = [sys.executable, "main.py", "--listen", "127.0.0.1", "--port", str(puerto)] + (["--cpu"] if CPU else [])
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=g)
    proc = subprocess.Popen(args, cwd=COMFY, env=env, stdout=open(f"/tmp/comfyui_{i}.log", "w"), stderr=subprocess.STDOUT)
    SERVIDORES.append((puerto, proc))
for puerto, proc in SERVIDORES:
    for _ in range(300):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{puerto}/system_stats", timeout=2)
            break
        except Exception:
            if proc.poll() is not None:
                sys.exit(f"ComfyUI se cayó al arrancar: {open(f'/tmp/comfyui_{SERVIDORES.index((puerto, proc))}.log').read()[-2000:]}")
            time.sleep(2)
    else:
        sys.exit(f"ComfyUI en el puerto {puerto} no arrancó")
log("ComfyUI listo en", [p for p, _ in SERVIDORES])

WORKFLOW = json.load(open(glob.glob(f"{ENTRADA}/*API.json")[0]))
FRAMES = ((CFG["duracion_seg"] * 16) // 4) * 4 + 1
FFMPEG = shutil.which("ffmpeg")
if not FFMPEG:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def armar(cid, img, prompt):
    wf = copy.deepcopy(WORKFLOW)
    wf["1"]["inputs"]["unet_name"] = NOMBRES["diffusion_models"]
    wf["2"]["inputs"].update(lora_name=NOMBRES["loras"], strength_model=PRESET["strength"])
    wf["4"]["inputs"]["clip_name"] = NOMBRES["text_encoders"]
    wf["7"]["inputs"]["vae_name"] = NOMBRES["vae"]
    wf["8"]["inputs"]["clip_name"] = NOMBRES["clip_vision"]
    wf["5"]["inputs"]["text"] = prompt
    wf["6"]["inputs"]["text"] = CFG["negativo"]
    wf["9"]["inputs"]["image"] = img
    wf["11"]["inputs"]["length"] = FRAMES
    seed = CFG["seed"] if CFG["seed"] >= 0 else random.randint(0, 2**32 - 1)
    wf["12"]["inputs"].update(seed=seed, steps=PRESET["steps"], cfg=PRESET["cfg"],
                              sampler_name=PRESET["sampler"], scheduler=PRESET["scheduler"])
    wf["14"]["inputs"].update(frame_rate=CFG["fps_salida"], filename_prefix=f"kt/{cid}")
    return wf, seed


def enviar(puerto, wf):
    req = urllib.request.Request(f"http://127.0.0.1:{puerto}/prompt", data=json.dumps({"prompt": wf}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req).read())["prompt_id"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode()[:2000])


def estado(puerto, pid):
    h = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{puerto}/history/{pid}").read())
    if pid not in h:
        return None
    st = h[pid].get("status", {})
    if st.get("status_str") == "error":
        info = next((m[1] for m in st.get("messages", []) if m[0] == "execution_error"), {})
        raise RuntimeError(f"nodo {info.get('node_type')}: {info.get('exception_type')}: {str(info.get('exception_message', '')).strip()[:500]}")
    return h[pid]["outputs"]


def vram_usada():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True).stdout.split()
        return [int(x) for x in out]
    except Exception:
        return []


# 7. Render: cada servidor toma el siguiente clip libre
pendientes = list(PLAN)
activos = {}  # puerto -> (cid, pid, t0, seed, prompt)
pico_vram = [0] * max(1, len(RESUMEN["gpu"]))
while pendientes or activos:
    for puerto, proc in SERVIDORES:
        if puerto in activos or not pendientes:
            continue
        if (time.time() - T0) / 60 > CFG["max_minutos"]:
            log("tope de minutos alcanzado; quedan", len(pendientes))
            RESUMEN["sin_hacer"] = [c for c, _, _ in pendientes]
            pendientes = []
            break
        cid, img, prompt = pendientes.pop(0)
        wf, seed = armar(cid, img, prompt)
        try:
            activos[puerto] = (cid, enviar(puerto, wf), time.time(), seed, prompt)
            log(f"{cid} → puerto {puerto} (seed {seed})")
        except Exception as e:
            RESUMEN["errores"].append(f"{cid}: {e}")
            log("ERROR", cid, e)
    for i, v in enumerate(vram_usada()):
        if i < len(pico_vram):
            pico_vram[i] = max(pico_vram[i], v)
    for puerto in list(activos):
        cid, pid, t0, seed, prompt = activos[puerto]
        try:
            salida = estado(puerto, pid)
        except Exception as e:
            RESUMEN["errores"].append(f"{cid}: {e}")
            log("ERROR", cid, e)
            del activos[puerto]
            continue
        if salida is None:
            continue
        del activos[puerto]
        for g in salida.get("14", {}).get("gifs", []):
            ruta = f"{COMFY}/output/{g['subfolder']}/{g['filename']}"
            shutil.copy(ruta, f"{SALIDA}/clips_480x832/{cid}.mp4")
            subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", ruta, "-vf",
                            "scale=1108:1920:flags=lanczos,crop=1080:1920", "-c:v", "libx264", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                            f"{SALIDA}/clips_1080x1920/{cid}_1080x1920.mp4"], check=True)
        dur = time.time() - t0
        RESUMEN["clips"].append({"id": cid, "minutos": round(dur / 60, 2), "seed": seed, "prompt": prompt})
        log(f"{cid} listo en {dur / 60:.1f} min")
        guardar_resumen()
    time.sleep(3)
RESUMEN["pico_vram_mb"] = pico_vram
for puerto, proc in SERVIDORES:
    proc.terminate()

# 8. Voces (opcional, Kokoro, Apache 2.0)
if os.path.exists(f"{ENTRADA}/voces.txt"):
    try:
        subprocess.run("apt-get -qq install -y espeak-ng > /dev/null 2>&1", shell=True)
        sh([sys.executable, "-m", "pip", "install", "-q", "kokoro>=0.9.4", "soundfile"])
        from kokoro import KPipeline
        import numpy as np, soundfile as sf
        tts = KPipeline(lang_code="e")
        for linea in open(f"{ENTRADA}/voces.txt", encoding="utf-8"):
            if "|" not in linea:
                continue
            partes = [x.strip() for x in linea.split("|")]
            # "ID | texto" (voz de Hexo) o "ID | voz | texto" (p. ej. ef_dora para la mamá fuera de cámara)
            cid, voz, texto = (partes[0], partes[1], "|".join(partes[2:])) if len(partes) > 2 else (partes[0], CFG["voz"], partes[1])
            audio = np.concatenate([a for _, _, a in tts(texto, voice=voz, speed=CFG["velocidad_voz"])])
            sf.write(f"{SALIDA}/voz/{cid}.wav", audio, 24000)
            log(f"voz {cid}: {len(audio) / 24000:.1f} s")
    except Exception as e:
        RESUMEN["errores"].append(f"voces: {e}")
        log("ERROR voces", e)

for i, _ in enumerate(SERVIDORES):
    shutil.copy(f"/tmp/comfyui_{i}.log", f"{SALIDA}/comfyui_{i}.log")
guardar_resumen()
if RESUMEN["clips"]:
    prom = sum(c["minutos"] for c in RESUMEN["clips"]) / len(RESUMEN["clips"])
    log(f"FIN: {len(RESUMEN['clips'])} clips, {prom:.1f} min por clip, pico VRAM {pico_vram} MB")
else:
    log("FIN sin clips. Errores:", RESUMEN["errores"][-3:])
