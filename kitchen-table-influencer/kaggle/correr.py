"""Sube las entradas a Kaggle, lanza el render en GPU y baja los clips. Lo corre Claude, no Juan.

  python3 correr.py --plan prueba          # 4 clips para medir tiempo, memoria y si se ven los tres ojos
  python3 correr.py --plan todo            # los 28 clips del calendario
  python3 correr.py --plan todo --dos-gpus # usa las dos T4 a la vez
  python3 correr.py --solo-preparar        # arma la carpeta del dataset sin tocar Kaggle

Necesita el CLI de Kaggle (pip install kaggle) y KAGGLE_API_TOKEN (o el token inyectado por la red de la sesión).
"""
import argparse, json, pathlib, re, shutil, subprocess, sys, time

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
DATASET_SLUG, KERNEL_SLUG = "kt-hexo-entrada", "kt-hexo-render"

PRUEBA = ["D01a", "D01b", "D02a", "D04b"]


def bloques_calendario():
    texto = (RAIZ / "calendario" / "14-dias.md").read_text(encoding="utf-8")
    plan = re.search(r"## Todo el plan para pegar en la celda 7.*?```\n(.*?)```", texto, re.S).group(1)
    voces = re.search(r"## Todas las voces para pegar en la celda 10.*?```\n(.*?)```", texto, re.S).group(1)
    return [l for l in plan.splitlines() if l.strip()], [l for l in voces.splitlines() if l.strip()]


def preparar(destino, modo, dos_gpus):
    if destino.exists():
        shutil.rmtree(destino)
    (destino / "recortes").mkdir(parents=True)
    for f in (RAIZ / "recortes").glob("*.jpg"):
        shutil.copy(f, destino / "recortes" / f.name)
    shutil.copy(RAIZ / "comfyui" / "kt_wan21_i2v_9x16_API.json", destino)
    plan, voces = bloques_calendario()
    if modo == "prueba":
        plan = [l for l in plan if l.split("|")[0].strip() in PRUEBA]
        voces = [l for l in voces if l.split("|")[0].strip() in ("D01m", "D01", "D02")]
    (destino / "plan.txt").write_text("\n".join(plan) + "\n", encoding="utf-8")
    (destino / "voces.txt").write_text("\n".join(voces) + "\n", encoding="utf-8")
    (destino / "config.json").write_text(json.dumps({"dos_gpus": dos_gpus, "max_minutos": 600}, indent=1))
    print(f"dataset listo en {destino}: {len(plan)} clips, {len(voces)} voces")


def k(*args, check=True):
    r = subprocess.run(["kaggle", *args], capture_output=True, text=True)
    print("kaggle", " ".join(args), "→", (r.stdout + r.stderr).strip()[-600:])
    if check and r.returncode:
        sys.exit(1)
    return r


def usuario():
    r = subprocess.run(["kaggle", "config", "view"], capture_output=True, text=True).stdout
    m = re.search(r"username:\s*(\S+)", r)
    if not m or m.group(1) in ("None", ""):
        sys.exit("No pude leer el usuario de Kaggle: define KAGGLE_USERNAME.")
    return m.group(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", choices=["prueba", "todo"], default="prueba")
    ap.add_argument("--dos-gpus", action="store_true")
    ap.add_argument("--solo-preparar", action="store_true")
    ap.add_argument("--trabajo", default="/tmp/kt_kaggle")
    a = ap.parse_args()
    trabajo = pathlib.Path(a.trabajo)
    ds, kn, salida = trabajo / "dataset", trabajo / "kernel", trabajo / "salida"
    preparar(ds, a.plan, a.dos_gpus)
    if a.solo_preparar:
        return
    u = usuario()
    (ds / "dataset-metadata.json").write_text(json.dumps(
        {"title": "KT Hexo entrada", "id": f"{u}/{DATASET_SLUG}", "licenses": [{"name": "other"}]}))
    existe = k("datasets", "status", f"{u}/{DATASET_SLUG}", check=False).returncode == 0
    if existe:
        k("datasets", "version", "-p", str(ds), "-m", time.strftime("%Y-%m-%d %H:%M"), "--dir-mode", "zip")
    else:
        k("datasets", "create", "-p", str(ds), "--dir-mode", "zip")
    for _ in range(60):
        if "ready" in k("datasets", "status", f"{u}/{DATASET_SLUG}", check=False).stdout:
            break
        time.sleep(10)
    if kn.exists():
        shutil.rmtree(kn)
    kn.mkdir(parents=True)
    shutil.copy(AQUI / "kernel" / "kt_render.py", kn)
    (kn / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{u}/{KERNEL_SLUG}", "title": "KT Hexo render", "code_file": "kt_render.py", "language": "python",
        "kernel_type": "script", "is_private": "true", "enable_gpu": "true", "enable_internet": "true",
        "machine_shape": "NvidiaTeslaT4", "dataset_sources": [f"{u}/{DATASET_SLUG}"],
        "competition_sources": [], "kernel_sources": [], "model_sources": []}))
    k("kernels", "push", "-p", str(kn), "--accelerator", "NvidiaTeslaT4")
    while True:
        time.sleep(60)
        st = k("kernels", "status", f"{u}/{KERNEL_SLUG}", check=False).stdout.lower()
        if any(x in st for x in ("complete", "error", "cancel")):
            break
    if salida.exists():
        shutil.rmtree(salida)
    k("kernels", "output", f"{u}/{KERNEL_SLUG}", "-p", str(salida), check=False)
    print("salida en", salida)


if __name__ == "__main__":
    main()
