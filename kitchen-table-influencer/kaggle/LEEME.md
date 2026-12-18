# Render en Kaggle (lo corre Claude)

Juan no toca Colab. Claude no puede abrir Colab con la cuenta de Google de Juan, pero sí puede usar la **API oficial de Kaggle**, que corre un script en GPU sin interfaz web y devuelve los archivos.

| Pieza | Qué hace |
|---|---|
| `correr.py` | Arma el paquete de entrada (poses, plan, voces, workflow), lo sube como dataset privado, lanza el kernel en GPU T4, espera y baja los resultados. |
| `kernel/kt_render.py` | Lo que corre en Kaggle: instala ComfyUI, baja los modelos de Hugging Face, renderiza cada clip, exporta 1080×1920 y genera las voces con Kokoro. Escribe `resumen.json` con minutos por clip y pico de memoria. |

Probado aquí sin GPU (modelos de mentira): arma el paquete, arranca ComfyUI, envía los 4 clips de prueba, registra errores y escribe el resumen. Falta la corrida real en GPU.

**Kaggle gratis (según su documentación):** GPU T4 ×2 (16 GB cada una), unas 30 h de GPU por semana (`kaggle quota` muestra lo que queda), hasta 12 h por corrida. Para usar GPU e internet en un kernel, la cuenta debe tener el teléfono verificado.

**Plan de uso:** 1.ª corrida = 4 clips de prueba (≈1 h de GPU). Si Hexo conserva los tres ojos, 2.ª corrida = los 28 clips con las dos GPU a la vez (`--dos-gpus`).
