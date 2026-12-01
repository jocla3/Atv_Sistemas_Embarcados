"""Mapa de calor em grade, sem guardar imagem."""

import numpy as np


class MapaCalor:
    def __init__(self, cols=32, linhas=18, meia_vida_s=120.0):
        self.cols, self.linhas = cols, linhas
        self.meia_vida_s = meia_vida_s
        self.grade = np.zeros((linhas, cols), dtype=float)

    def adicionar(self, ponto, peso=1.0):
        """O peso é o tempo desde o quadro anterior, para não depender do FPS."""
        x, y = ponto
        coluna = min(max(int(x * self.cols), 0), self.cols - 1)
        linha = min(max(int(y * self.linhas), 0), self.linhas - 1)
        self.grade[linha, coluna] += peso

    def decair(self, segundos):
        self.grade *= 0.5 ** (segundos / self.meia_vida_s)

    def normalizado(self):
        maximo = self.grade.max()
        return self.grade / maximo if maximo > 1e-6 else np.zeros_like(self.grade)

    def para_json(self):
        valores = [round(float(v), 2) for v in self.normalizado().ravel()]
        return {'cols': self.cols, 'linhas': self.linhas, 'valores': valores}
