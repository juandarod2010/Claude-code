# Kitchen Table · influencer IA (Hexo) — producción gratis en Colab

| Carpeta | Qué hay |
|---|---|
| `colab/KT_Wan21_I2V_Colab.ipynb` | El cuaderno. Súbelo a colab.research.google.com (Archivo → Subir cuaderno). |
| `colab/CELDAS.md` | Las mismas celdas, en orden, para copiar y pegar a mano. |
| `comfyui/kt_wan21_i2v_9x16_UI.json` | Workflow para la interfaz de ComfyUI (arrástralo a la ventana). Solo fuera de Colab gratis. |
| `comfyui/kt_wan21_i2v_9x16_API.json` | El mismo workflow en formato API; es el que corre el cuaderno. |
| `recortes/` | 8 poses de Hexo en 9:16 (y con fondo transparente en `transparentes/`). Las usa Kaggle solo. |
| `props/` | Cuadernos de tarea con el error del niño (1080×1920) para los sketches de días impares. Se regeneran con `generar_cuadernos.py`. |
| `calendario/formato-referencia.md` | Lo que copiamos (y lo que no) del Reel de referencia que mandaste. |
| `pantallas/` | 6 pantallas de la app para CapCut. |
| `personaje/` | Opciones evaluadas, ficha de Hexo y su hoja original. |
| `calendario/14-dias.md` | 14 piezas: guion, prompts y voces. Las letras de Suno quedaron en pausa en `letras-suno-en-pausa.md`. |
| `medicion/` | Tablero y regla de cambio. |

## Qué se probó aquí (sin GPU)
- El workflow pasa la validación del servidor real de ComfyUI (último código, nodos GGUF y VideoHelperSuite) con lightx2v y con CausVid: 0 errores de nodos.
- El workflow de interfaz carga en la interfaz real de ComfyUI y se convierte exactamente en el workflow API.
- Las 10 celdas de código no tienen errores de sintaxis; la preparación 9:16 de imágenes y la exportación a 1080×1920 funcionan.
- **Falta probarlo con GPU:** tiempo por clip y memoria en una T4 real. Eso se mide en tu primera sesión.

## Modelos (tamaños reales en Hugging Face, verificados el 18-dic-2026)
| Archivo | Tamaño |
|---|---|
| Wan 2.1 I2V 14B 480p GGUF Q3_K_M (por defecto) | 8,6 GB |
| Wan 2.1 I2V 14B 480p GGUF Q4_K_M (opcional) | 11,3 GB |
| UMT5-XXL GGUF Q4_K_M | 3,7 GB |
| CLIP Vision H | 1,3 GB |
| VAE Wan 2.1 | 0,25 GB |
| LoRA lightx2v I2V rank 32 (por defecto) / CausVid v2 | 0,37 / 0,20 GB |
| **Total por defecto** | **~14,2 GB** |

No se usa fp8: la T4 no lo acelera y el modelo fp8 pesa 17 GB (no cabe en la T4 ni en el Drive gratis).

## Límites reales de Colab gratis
- **Sesión:** máximo 12 h según la página oficial de Colab, pero los límites de GPU son dinámicos y Google no los publica. En la práctica, cuenta con 2–4 h de GPU al día; después sale “Cannot connect to a GPU backend” hasta el día siguiente.
- **Inactividad:** si no tocas la pestaña un rato, se desconecta. Deja la pestaña abierta mientras renderiza.
- **Memoria:** T4 con 15 GB de VRAM y unos 12–13 GB de RAM.
- **Prohibido en el plan gratis:** usar una interfaz web en lugar del cuaderno (la interfaz de ComfyUI por túnel), escritorios remotos y crear deepfakes. Por eso el cuaderno maneja ComfyUI desde celdas.
- **Drive gratis:** 15 GB compartidos con Gmail y Fotos. Todo junto pesa ~14,2 GB: el cuaderno guarda en Drive lo que quepa (primero lo pequeño) y deja 1 GB libre; lo que no quepa se baja de Hugging Face en 3–6 min.

## Cuántos clips por sesión (estimado, sin medir)
- Preparación: 20–30 min la primera vez, 10–15 min después.
- Render: estimado 8–15 min por clip de 5 s en T4 con 4 pasos.
- **≈ 8–12 clips por sesión de 2,5 h.** Los 28 clips de los 14 días salen en ~3 sesiones.
- La celda 8 guarda cada clip en Drive en cuanto termina y salta los que ya existen: si Colab se corta, no se pierde nada.

## Cómo trabajar dentro de los límites
1. Renderiza por lotes: una sesión = 10 clips (5 piezas). No uses la GPU para otra cosa.
2. `MAX_MINUTOS = 150` en la celda 8: para antes de agotar la cuota del día.
3. Prueba prompts con `DURACION_SEG = 3` (casi el doble de rápido) y renderiza a 5 s solo los buenos.
4. `FPS_SALIDA = 12` alarga cada clip a 6,7 s gratis.
5. Edita en CapCut con calma fuera de Colab; Colab solo para renderizar.

Para regenerar el cuaderno o el workflow después de cambiar algo: `python3 colab/construir_cuaderno.py` y `python3 comfyui/construir_workflow_ui.py`.
