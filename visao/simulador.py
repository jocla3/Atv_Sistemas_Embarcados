"""Câmera falsa para demonstração. Não usa câmera nem IA."""

import random
import time

import cv2
import numpy as np

LARGURA, ALTURA = 640, 480
PESSOAS_POR_MINUTO = {1: 10, 2: 24, 3: 5}


class CameraSimulada:
    """Pessoas fictícias atravessam o corredor. Passa pelas mesmas contagens das câmeras reais."""

    erro = None

    def __init__(self, id_):
        self._taxa = PESSOAS_POR_MINUTO.get(id_, 8)
        self._sorteio = random.Random(id_)
        self._pessoas = []
        self._proximo_id = 1
        self._inicio = time.monotonic()
        self._ultimo = self._inicio
        self._seq = 0
        self._imagem = None

    def quadro(self):
        agora = time.monotonic()
        if self._seq == 0 or agora - self._ultimo >= 0.125:
            self._avancar(agora - self._ultimo)
            self._ultimo = agora
            self._seq += 1
            self._imagem = self._desenhar()
        return self._seq, self._imagem, agora

    def _avancar(self, segundos):
        s = self._sorteio
        if self._seq == 0 or s.random() < self._taxa / 60 * segundos:
            sentido = s.choice((-1, 1))
            self._pessoas.append({
                'id': self._proximo_id, 'x': -40.0 if sentido > 0 else LARGURA + 40.0, 'v': sentido * s.uniform(70, 160),
                'pe': s.uniform(300, 460), 'h': s.uniform(160, 220)})
            self._proximo_id += 1
        for p in self._pessoas:
            p['x'] += p['v'] * segundos
        self._pessoas = [p for p in self._pessoas if -60 < p['x'] < LARGURA + 60]

    def tracks(self):
        return [(p['id'], p['x'] - p['h'] * .2, p['pe'] - p['h'], p['x'] + p['h'] * .2, p['pe'], 0.9)
                for p in self._pessoas if 0 <= p['x'] <= LARGURA]

    def _desenhar(self):
        quadro = np.full((ALTURA, LARGURA, 3), (232, 236, 233), np.uint8)
        cv2.rectangle(quadro, (0, 290), (LARGURA, ALTURA), (208, 216, 211), -1)
        for p in self._pessoas:
            x, pe, h = int(p['x']), int(p['pe']), int(p['h'])
            cv2.circle(quadro, (x, pe - int(h * .85)), int(h * .12), (140, 130, 120), -1, cv2.LINE_AA)
            cv2.rectangle(quadro, (x - int(h * .16), pe - int(h * .7)), (x + int(h * .16), pe), (140, 130, 120), -1)
        cv2.putText(quadro, 'SIMULACAO', (LARGURA - 190, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (90, 90, 90), 2,
                    cv2.LINE_AA)
        return quadro

    def parar(self):
        pass
