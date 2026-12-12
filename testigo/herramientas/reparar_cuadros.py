"""Revisa un render de Remotion y repara los cuadros rotos.

En el contenedor sin GPU, algunos cuadros salen con la imagen partida (un cuarto repetido en mosaico).
Este script saca todos los cuadros, detecta los que difieren mucho de sus dos vecinos, los vuelve a renderizar
uno a uno con `remotion still` (que sale bien) y monta el vídeo otra vez.

Uso: python herramientas/reparar_cuadros.py out/video.mp4 Composicion out/video_ok.mp4 [escala] [props_json]
"""
import glob, os, subprocess, sys, shutil
from PIL import Image, ImageChops, ImageStat

src, comp, dst = sys.argv[1], sys.argv[2], sys.argv[3]
scale = sys.argv[4] if len(sys.argv) > 4 else "1"
props = sys.argv[5] if len(sys.argv) > 5 else "{}"
CH = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
tmp = "out/_cuadros"
shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
subprocess.run(["ffmpeg", "-v", "error", "-i", src, f"{tmp}/%04d.png"], check=True)
fs = sorted(glob.glob(f"{tmp}/*.png"))
mini = [Image.open(f).convert("L").resize((135, 240)) for f in fs]
d = [ImageStat.Stat(ImageChops.difference(mini[i], mini[i - 1])).mean[0] for i in range(1, len(mini))]
malos = [i for i in range(1, len(mini) - 1) if d[i - 1] > 12 and d[i] > 12]
print(f"{len(fs)} cuadros, {len(malos)} rotos: {malos}")
for i in malos:
    subprocess.run(["npx", "remotion", "still", "src/index.ts", comp, fs[i], f"--frame={i}", f"--scale={scale}",
                    f"--props={props}", "--gl=angle", f"--browser-executable={CH}"], check=True, capture_output=True)
fps = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", src],
                     capture_output=True, text=True).stdout.strip().strip(",")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", fps, "-i", f"{tmp}/%04d.png", "-c:v", "libx264", "-crf", "18",
                "-pix_fmt", "yuv420p", dst], check=True)
print("listo:", dst)
