"""Genera kt_wan21_i2v_9x16_UI.json (formato de la interfaz de ComfyUI) desde el JSON API.

Uso: python3 construir_workflow_ui.py
El JSON API es la fuente única; este script solo le da posiciones, grupos y una nota.
"""
import json
import pathlib

AQUI = pathlib.Path(__file__).resolve().parent
API = json.loads((AQUI / "kt_wan21_i2v_9x16_API.json").read_text())

# Orden de los widgets de cada nodo (tal como los guarda la interfaz) y tipos de salida.
WIDGETS = {
    "UnetLoaderGGUF": ["unet_name"],
    "LoraLoaderModelOnly": ["lora_name", "strength_model"],
    "ModelSamplingSD3": ["shift"],
    "CLIPLoaderGGUF": ["clip_name", "type"],
    "CLIPTextEncode": ["text"],
    "VAELoader": ["vae_name"],
    "CLIPVisionLoader": ["clip_name"],
    "LoadImage": ["image", "__upload"],
    "CLIPVisionEncode": ["crop"],
    "WanImageToVideo": ["width", "height", "length", "batch_size"],
    "KSampler": ["seed", "__control", "steps", "cfg", "sampler_name", "scheduler", "denoise"],
    "VAEDecode": [],
}
SALIDAS = {
    "UnetLoaderGGUF": [("MODEL", "MODEL")], "LoraLoaderModelOnly": [("MODEL", "MODEL")],
    "ModelSamplingSD3": [("MODEL", "MODEL")], "CLIPLoaderGGUF": [("CLIP", "CLIP")],
    "CLIPTextEncode": [("CONDITIONING", "CONDITIONING")], "VAELoader": [("VAE", "VAE")],
    "CLIPVisionLoader": [("CLIP_VISION", "CLIP_VISION")], "LoadImage": [("IMAGE", "IMAGE"), ("MASK", "MASK")],
    "CLIPVisionEncode": [("CLIP_VISION_OUTPUT", "CLIP_VISION_OUTPUT")],
    "WanImageToVideo": [("positive", "CONDITIONING"), ("negative", "CONDITIONING"), ("latent", "LATENT")],
    "KSampler": [("LATENT", "LATENT")], "VAEDecode": [("IMAGE", "IMAGE")], "VHS_VideoCombine": [("Filenames", "VHS_FILENAMES")],
}
TIPO_ENTRADA = {"model": "MODEL", "clip": "CLIP", "vae": "VAE", "clip_vision": "CLIP_VISION", "image": "IMAGE",
                "positive": "CONDITIONING", "negative": "CONDITIONING", "clip_vision_output": "CLIP_VISION_OUTPUT",
                "start_image": "IMAGE", "latent_image": "LATENT", "samples": "LATENT", "images": "IMAGE"}
POS = {"1": (40, 60), "2": (40, 200), "3": (40, 360), "4": (40, 480), "7": (40, 620), "8": (40, 740),
       "9": (420, 60), "5": (420, 460), "6": (420, 720), "10": (800, 60), "11": (800, 200),
       "12": (1180, 60), "13": (1180, 420), "14": (1520, 60)}
TAM = {"5": (360, 230), "6": (360, 150), "9": (340, 380), "14": (320, 560), "12": (320, 300)}

nodos, enlaces, nid_enlace = [], [], 0
salidas_por_nodo = {k: [[] for _ in SALIDAS[v["class_type"]]] for k, v in API.items()}
entradas_por_nodo = {}
for k, v in API.items():
    entradas = []
    for nombre, val in v["inputs"].items():
        if isinstance(val, list) and len(val) == 2 and isinstance(val[0], str):
            nid_enlace += 1
            origen, slot = val
            tipo = TIPO_ENTRADA[nombre]
            enlaces.append([nid_enlace, int(origen), slot, int(k), len(entradas), tipo])
            salidas_por_nodo[origen][slot].append(nid_enlace)
            entradas.append({"name": nombre, "type": tipo, "link": nid_enlace})
    entradas_por_nodo[k] = entradas

for k, v in API.items():
    ct, ins = v["class_type"], v["inputs"]
    if ct == "VHS_VideoCombine":
        widgets = {n: ins[n] for n in ["frame_rate", "loop_count", "filename_prefix", "format", "pix_fmt", "crf",
                                       "save_metadata", "trim_to_audio", "pingpong", "save_output"]}
        widgets["videopreview"] = {"hidden": False, "paused": False, "params": {}}
    else:
        widgets = []
        for w in WIDGETS[ct]:
            widgets.append("image" if w == "__upload" else "randomize" if w == "__control" else ins[w])
    nodos.append({
        "id": int(k), "type": ct, "pos": list(POS[k]), "size": list(TAM.get(k, (340, 100))), "flags": {},
        "order": int(k), "mode": 0, "title": v.get("_meta", {}).get("title", ct),
        "inputs": entradas_por_nodo[k],
        "outputs": [{"name": n, "type": t, "links": salidas_por_nodo[k][i], "slot_index": i}
                    for i, (n, t) in enumerate(SALIDAS[ct])],
        "properties": {"Node name for S&R": ct}, "widgets_values": widgets,
        **({"color": "#432", "bgcolor": "#653"} if k in ("5", "9", "14") else {}),
    })

nodos.append({"id": 99, "type": "Note", "pos": [800, 560], "size": [340, 260], "flags": {}, "order": 99, "mode": 0,
              "title": "CÓMO SE USA", "inputs": [], "outputs": [], "properties": {},
              "widgets_values": ["1) En el nodo naranja 'SUBE AQUI EL RECORTE' carga la imagen de Frijo (vertical 9:16).\n"
                                 "2) En 'PEGA AQUI EL PROMPT' escribe el movimiento en inglés (una sola acción).\n"
                                 "3) Pulsa Run. El MP4 de 480x832 sale en output/kt/.\n\n"
                                 "En Colab gratis NO uses esta interfaz (Colab la prohíbe): usa las celdas del cuaderno, "
                                 "que corren este mismo workflow y además exportan 1080x1920."]})

grupos = [
    {"title": "MODELOS (no tocar)", "bounding": [20, -10, 370, 900], "color": "#3f789e"},
    {"title": "1 · IMAGEN Y 2 · PROMPT", "bounding": [400, -10, 380, 900], "color": "#b06634"},
    {"title": "3 · GENERAR Y EXPORTAR 9:16", "bounding": [780, -10, 1080, 900], "color": "#8A8"},
]
ui = {"last_node_id": 99, "last_link_id": nid_enlace, "nodes": sorted(nodos, key=lambda n: n["id"]),
      "links": enlaces, "groups": grupos, "config": {}, "extra": {"ds": {"scale": 0.7, "offset": [0, 0]}}, "version": 0.4}
(AQUI / "kt_wan21_i2v_9x16_UI.json").write_text(json.dumps(ui, ensure_ascii=False, indent=1))
print("ok:", len(nodos), "nodos,", len(enlaces), "enlaces")
