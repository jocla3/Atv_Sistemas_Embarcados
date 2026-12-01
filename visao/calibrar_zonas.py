"""Desenha as zonas e a linha da porta sobre um quadro da câmera.

Clique nos cantos de cada zona, na ordem mostrada. Teclas: z desfaz, n pula a zona,
s salva em config.local.yaml, Esc sai sem salvar.
"""

import argparse
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np

from camera import Camera
from configuracao import Configuracao, tipo_da_fonte, validar_fonte, validar_linha, validar_zonas
from zonas import ZONAS

CORES = ((224, 125, 37), (48, 114, 244), (148, 184, 0), (0, 166, 242))
PASTA = Path(__file__).resolve().parent


def quadro_da_fonte(fonte):
    camera = Camera(fonte)
    try:
        limite = time.monotonic() + 10
        while time.monotonic() < limite:
            _, quadro, _ = camera.quadro()
            if quadro is not None:
                return quadro
            time.sleep(0.05)
    finally:
        camera.parar()
    raise SystemExit('A câmera não entregou imagem em 10 segundos.')


def quadro_do_servico(porta, camera):
    """Celular conectado por QR code: pega um quadro do módulo de visão em execução."""
    pedido = urllib.request.Request(f'http://127.0.0.1:{porta}/api/cameras/{camera}/video',
                                    headers={'Origin': 'http://127.0.0.1'})
    try:
        with urllib.request.urlopen(pedido, timeout=10) as resposta:
            dados = b''
            while len(dados) < 2_000_000:
                dados += resposta.read(1024)
                inicio = dados.find(b'\xff\xd8')
                fim = dados.find(b'\xff\xd9', inicio + 2) if inicio >= 0 else -1
                if fim > 0:
                    return cv2.imdecode(np.frombuffer(dados[inicio:fim + 2], np.uint8), cv2.IMREAD_COLOR)
    except OSError as erro:
        raise SystemExit(f'Abra o main.py, ligue a câmera {camera} no painel e transmita pelo celular. ({erro})')
    raise SystemExit('Nenhum quadro recebido.')


class Calibrador:
    def __init__(self, quadro):
        self.quadro = quadro
        self.etapas = [*ZONAS, 'linha da porta']
        self.etapa = 0
        self.pontos = {nome: [] for nome in self.etapas}

    def clicar(self, evento, x, y, *_):
        if evento != cv2.EVENT_LBUTTONDOWN or self.etapa >= len(self.etapas):
            return
        nome = self.etapas[self.etapa]
        altura, largura = self.quadro.shape[:2]
        self.pontos[nome].append([round(min(max(x / (largura - 1), 0), 1), 4),
                                  round(min(max(y / (altura - 1), 0), 1), 4)])
        if len(self.pontos[nome]) == (2 if nome == 'linha da porta' else 4):
            self.etapa += 1

    def desfazer(self):
        if self.etapa < len(self.etapas) and self.pontos[self.etapas[self.etapa]]:
            self.pontos[self.etapas[self.etapa]].pop()
        elif self.etapa:
            self.etapa -= 1
            if self.pontos[self.etapas[self.etapa]]:
                self.pontos[self.etapas[self.etapa]].pop()

    def pular(self):
        if self.etapa < len(self.etapas):
            self.pontos[self.etapas[self.etapa]] = []
            self.etapa += 1

    def resultado(self):
        zonas = {z: self.pontos[z] for z in ZONAS if len(self.pontos[z]) == 4}
        linha = self.pontos['linha da porta']
        return validar_zonas(zonas), validar_linha(linha if len(linha) == 2 else None)

    def desenhar(self):
        imagem = self.quadro.copy()
        altura, largura = imagem.shape[:2]
        for i, (nome, pontos) in enumerate(self.pontos.items()):
            cor = CORES[i] if i < len(ZONAS) else (60, 60, 236)
            pixels = [(int(x * (largura - 1)), int(y * (altura - 1))) for x, y in pontos]
            for p in pixels:
                cv2.circle(imagem, p, 4, cor, -1, cv2.LINE_AA)
            fechado = pixels + pixels[:1] if len(pixels) == 4 else pixels
            for a, b in zip(fechado, fechado[1:]):
                cv2.line(imagem, a, b, cor, 2, cv2.LINE_AA)
            if pixels:
                cv2.putText(imagem, nome, (pixels[0][0] + 6, pixels[0][1] + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, cor, 2)
        texto = self.etapas[self.etapa] if self.etapa < len(self.etapas) else 'pronto, tecle s'
        cv2.rectangle(imagem, (0, 0), (largura, 26), (30, 30, 30), -1)
        cv2.putText(imagem, f'{texto} | z desfaz  n pula  s salva  Esc sai', (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (255, 255, 255), 1, cv2.LINE_AA)
        return imagem


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--config', default=PASTA / 'config.yaml')
    p.add_argument('--camera', type=int, default=1)
    p.add_argument('--fonte', help='URL, índice da webcam ou arquivo')
    args = p.parse_args()
    config = Configuracao(args.config)
    dados = next((c for c in config.cameras if c['id'] == args.camera), None)
    if dados is None:
        raise SystemExit('Câmera desconhecida.')
    if args.fonte:
        dados['tipo'] = tipo_da_fonte(args.fonte)
        dados['fonte'] = args.fonte
    if dados['tipo'] == 'celular':
        quadro = quadro_do_servico(config['painel']['porta'], args.camera)
    else:
        quadro = quadro_da_fonte(validar_fonte(dados['tipo'], dados['fonte']))

    calibrador = Calibrador(quadro)
    janela = f'Calibrar camera {args.camera}'
    cv2.namedWindow(janela)
    cv2.setMouseCallback(janela, calibrador.clicar)
    while True:
        cv2.imshow(janela, calibrador.desenhar())
        tecla = cv2.waitKey(30) & 0xFF
        if tecla == ord('z'):
            calibrador.desfazer()
        elif tecla == ord('n'):
            calibrador.pular()
        elif tecla == ord('s'):
            try:
                dados['zonas'], dados['linha_porta'] = calibrador.resultado()
            except ValueError as erro:
                print(erro)
                continue
            config.salvar_camera(dados)
            print('Salvo em config.local.yaml. Reinicie o main.py para aplicar.')
            break
        elif tecla == 27 or cv2.getWindowProperty(janela, cv2.WND_PROP_VISIBLE) < 1:
            break
    cv2.destroyAllWindows()


if __name__ == '__main__':
    try:
        main()
    except ValueError as erro:
        raise SystemExit(f'Erro: {erro}')
