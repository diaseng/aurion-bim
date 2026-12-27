"""Gera frames PNG + GIF + MP4 (ffmpeg local) + manifesto reconciliado F5."""
import hashlib
import json
import subprocess
from pathlib import Path

from aurion_paginacao_f5 import (CAMERA, FPS_REPRODUCAO, PASSO_BLOCOS,
                                 hash_f5, montar_frames, png_bytes,
                                 render_frame, sequencia_blocos, validar_frames)

BASE = Path(__file__).parent
ANIM = BASE / "animacao"
FRAMES = ANIM / "frames"


def main():
    pacote, blocos = sequencia_blocos()
    frames = montar_frames(blocos)
    validar_frames(frames, blocos)
    FRAMES.mkdir(parents=True, exist_ok=True)
    imagens = []
    for f in frames:
        img = render_frame(blocos, f["blocos_visiveis"], len(blocos))
        dados = png_bytes(img)
        nome = f"frame-{f['frame']:03d}.png"
        (FRAMES / nome).write_bytes(dados)
        f["arquivo"] = f"frames/{nome}"
        f["sha256"] = hashlib.sha256(dados).hexdigest()
        imagens.append(img)
    # segura o frame final ~1 s na reprodução
    gif_frames = imagens + [imagens[-1]] * FPS_REPRODUCAO
    gif_frames[0].save(ANIM / "paginacao-f5.gif", save_all=True,
                       append_images=gif_frames[1:],
                       duration=round(1000 / FPS_REPRODUCAO), loop=0, optimize=True)
    subprocess.run(
        ["ffmpeg", "-y", "-framerate", str(FPS_REPRODUCAO),
         "-i", str(FRAMES / "frame-%03d.png"),
         "-vf", f"tpad=stop_mode=clone:stop_duration=1,format=yuv420p",
         "-c:v", "libx264", "-crf", "23", "-movflags", "+faststart",
         str(ANIM / "paginacao-f5.mp4")],
        check=True, capture_output=True, text=True)
    manifesto = {
        "status": "ESTUDO/ENSAIO DECLARADO — NÃO APROVADO",
        "fatia": "F5 animação bloco por bloco determinística",
        "hash_modelo_f1": pacote["hash_modelo"],
        "hash_f5": hash_f5(blocos, frames),
        "total_blocos": len(blocos),
        "quantitativo_por_tipo": pacote["quantitativo_por_tipo"],
        "ordem_assentamento": "fiada crescente → ordem da parede → posição",
        "camera": CAMERA, "passo_blocos_por_frame": PASSO_BLOCOS,
        "n_frames": len(frames),
        "fps_reproducao_arquivo": FPS_REPRODUCAO,
        "fps_render": "NÃO MEDIDO — nenhuma promessa de fps",
        "instancing": "batches por tipo (inteiro/meio/canaleta): máx. 3 draw "
                      "calls/frame, instâncias = blocos visíveis",
        "render": "local CPU (PIL + ffmpeg), sem Colab",
        "sinapi": {"estado": "candidato", "cobertura_confirmada": "0/147",
                   "precifica": False},
        "rt": "", "rt_cobertura": "0/21",
        "prefeitura": "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO",
        "selo": "genérico declarado (modelo oficial não localizado)",
        "preco": None,
        "frames": frames,
        "sequencia": [{k: b[k] for k in ("ordem", "bloco_id", "parede_id",
                                         "fiada", "tipo", "posicao_mm")}
                      for b in blocos],
    }
    (ANIM / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1), encoding="utf-8")
    for nome in ("paginacao-f5.gif", "paginacao-f5.mp4", "manifesto.json"):
        p = ANIM / nome
        print(nome, p.stat().st_size,
              hashlib.sha256(p.read_bytes()).hexdigest())
    print("frames", len(frames), "total", len(blocos), "hash_f5", manifesto["hash_f5"])


if __name__ == "__main__":
    main()
