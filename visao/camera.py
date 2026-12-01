"""Fontes de vídeo. Todas guardam só o quadro mais recente, na memória."""

import os
import threading
import time

# Precisa vir antes do cv2: recusa imagens grandes demais enviadas por um celular.
os.environ.setdefault('OPENCV_IO_MAX_IMAGE_PIXELS', str(4096 * 2160))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

LARGURA = 640


def ajustar(quadro):
    altura, largura = quadro.shape[:2]
    if largura <= LARGURA:
        return quadro
    return cv2.resize(quadro, (LARGURA, round(altura * LARGURA / largura)), interpolation=cv2.INTER_AREA)


class Camera:
    """Captura em thread própria, com reconexão. Aceita índice, URL ou arquivo."""

    def __init__(self, fonte, repetir=True):
        self.fonte = int(fonte) if str(fonte).isdigit() else str(fonte)
        self.arquivo = isinstance(self.fonte, str) and '://' not in self.fonte
        self.repetir = repetir
        self.erro = None
        self._quadro = None
        self._seq = 0
        self._quando = 0.0
        self._trava = threading.Lock()
        self._fim = threading.Event()
        self._thread = threading.Thread(target=self._executar, daemon=True)
        self._thread.start()

    def _abrir(self):
        if isinstance(self.fonte, int):
            # No Windows o DirectShow abre a webcam bem mais rápido.
            captura = cv2.VideoCapture(self.fonte, cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY)
        elif self.arquivo:
            captura = cv2.VideoCapture(self.fonte)
        else:
            captura = cv2.VideoCapture(self.fonte, cv2.CAP_FFMPEG, [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000])
        captura.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return captura

    def _executar(self):
        espera = 0.5
        while not self._fim.is_set():
            captura = self._abrir()
            if not captura.isOpened():
                captura.release()
                self.erro = 'Não foi possível abrir a câmera.'
                self._fim.wait(espera)
                espera = min(espera * 2, 8)
                continue
            fps = captura.get(cv2.CAP_PROP_FPS) if self.arquivo else 0
            intervalo = 1 / fps if 1 <= fps <= 120 else (1 / 25 if self.arquivo else 0)
            while not self._fim.is_set():
                inicio = time.monotonic()
                ok, quadro = captura.read()
                if not ok:
                    break
                espera, self.erro = 0.5, None
                quadro = ajustar(quadro)
                with self._trava:
                    self._quadro, self._quando = quadro, time.monotonic()
                    self._seq += 1
                if intervalo:
                    self._fim.wait(max(0, intervalo - (time.monotonic() - inicio)))
            captura.release()
            if self._fim.is_set() or (self.arquivo and not self.repetir):
                return
            if not self.arquivo:
                self.erro = 'O vídeo parou. Reconectando.'
                self._fim.wait(espera)
                espera = min(espera * 2, 8)

    def quadro(self):
        with self._trava:
            return self._seq, self._quadro, self._quando

    def parar(self):
        self._fim.set()
        if threading.current_thread() is not self._thread:
            self._thread.join(timeout=2)


class CameraCelular:
    """Recebe JPEGs enviados pelo navegador do celular. Só decodifica o que for usado."""

    def __init__(self):
        self.erro = None
        self._jpeg = None
        self._seq = 0
        self._quando = 0.0
        self._trava = threading.Lock()

    def receber(self, jpeg):
        with self._trava:
            self._jpeg, self._quando = jpeg, time.monotonic()
            self._seq += 1

    def quadro(self):
        with self._trava:
            seq, jpeg, quando = self._seq, self._jpeg, self._quando
        if jpeg is None:
            return seq, None, quando
        try:
            quadro = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
        except cv2.error:
            quadro = None
        if quadro is None:
            # Imagem inválida não pode manter a câmera "no ar".
            with self._trava:
                if self._seq == seq:
                    self._jpeg, self._quando = None, 0.0
            return seq, None, 0.0
        return seq, ajustar(quadro), quando

    def seq(self):
        with self._trava:
            return self._seq

    def parar(self):
        with self._trava:
            self._jpeg = None
