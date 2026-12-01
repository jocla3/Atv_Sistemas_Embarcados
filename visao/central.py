"""Controla as três câmeras, a detecção em lote e a publicação."""

import secrets
import threading
import time
import traceback

import cv2

from camera import Camera, CameraCelular
from configuracao import QUADRO_INTEIRO, validar_fonte, validar_nome
from heatmap import MapaCalor
from simulador import CameraSimulada
from zonas import (ZONAS, ContadorLinha, ContadorPassagens, Permanencia, Suavizador, combinar_ocupacao,
                   contar_por_zona, normalizar, ponto_pe, zona_do_ponto)

VERDE, LARANJA, AZUL, BRANCO = (90, 190, 60), (48, 114, 244), (224, 125, 37), (255, 255, 255)


class CameraLogica:
    """Uma câmera: fonte de vídeo, contagem e prévia."""

    def __init__(self, dados, config):
        self.dados = dados
        self.id = dados['id']
        self.config = config
        self.trava = threading.RLock()
        self.fonte = None
        self.token = None
        self.rastreador = None
        self.espectadores = 0
        self.previa = None
        self.previa_seq = 0
        self.tamanho = (4, 3)
        self._reiniciar()

    def _reiniciar(self):
        self.seq = 0
        self.ultimo = None
        self.fps = 0.0
        self.pessoas = 0
        self.zerar()

    def zerar(self):
        """Zera as contagens sem desligar a câmera."""
        mapa = self.config['heatmap']
        self.suavizador = Suavizador(self.config['zona_vazia_apos_s'])
        self.passagens = ContadorPassagens(self.config['passagem_min_s'])
        self.permanencia = Permanencia()
        linha = self.dados['linha_porta']
        self.linha = ContadorLinha(*linha) if linha else None
        self.mapa = MapaCalor(mapa['cols'], mapa['linhas'], mapa['meia_vida_s'])
        self.contagem = {zona: 0 for zona in self.dados['zonas']}

    @property
    def zona(self):
        return next(iter(self.dados['zonas']))

    def ligar(self, rastreador, simular=False):
        with self.trava:
            self.desligar()
            self._reiniciar()
            self.rastreador = rastreador
            if simular:
                self.fonte = CameraSimulada(self.id)
            elif self.dados['tipo'] == 'celular':
                self.token = secrets.token_urlsafe(12)
                self.fonte = CameraCelular()
            else:
                self.fonte = Camera(validar_fonte(self.dados['tipo'], self.dados['fonte']))

    def desligar(self):
        with self.trava:
            fonte, self.fonte, self.token = self.fonte, None, None
            self.ultimo, self.previa, self.pessoas, self.fps = None, None, 0, 0.0
        if fonte:
            fonte.parar()

    def estado(self, agora):
        with self.trava:
            if self.fonte is None:
                return 'desligada'
            if self.ultimo is None:
                return 'aguardando'
            return 'online' if agora - self.ultimo <= self.config['sem_quadro_s'] else 'sem_sinal'

    def processar(self, tracks, largura, altura, agora):
        """Atualiza as contagens e devolve os eventos do quadro."""
        intervalo = min(agora - self.ultimo, 1.0) if self.ultimo else 0.0
        if intervalo > 0:
            self.fps = 0.8 * self.fps + 0.2 / intervalo if self.fps else 1 / intervalo
        self.ultimo = agora
        self.tamanho = (largura, altura)
        pontos = {t[0]: normalizar(ponto_pe(t[1:5]), largura, altura) for t in tracks}
        zonas = self.dados['zonas']

        self.pessoas = len(pontos)
        self.contagem = self.suavizador.atualizar(contar_por_zona(pontos.values(), zonas), agora)
        self.permanencia.atualizar({t: zona_do_ponto(p, zonas) for t, p in pontos.items()}, agora)
        self.mapa.decair(intervalo)
        for ponto in pontos.values():
            self.mapa.adicionar(ponto, intervalo)

        eventos = ['passagem'] * self.passagens.atualizar(pontos, agora)
        if self.linha:
            eventos += self.linha.atualizar(pontos, agora)
        return eventos

    def desenhar(self, quadro, tracks):
        imagem = quadro.copy()
        altura, largura = imagem.shape[:2]

        def pixel(p):
            return int(p[0] * (largura - 1)), int(p[1] * (altura - 1))

        for poligono in self.dados['zonas'].values():
            if poligono != QUADRO_INTEIRO:
                pontos = [pixel(p) for p in poligono]
                for a, b in zip(pontos, pontos[1:] + pontos[:1]):
                    cv2.line(imagem, a, b, AZUL, 1, cv2.LINE_AA)
        if self.linha:
            cv2.line(imagem, pixel(self.linha.a), pixel(self.linha.b), LARANJA, 2, cv2.LINE_AA)
        for track, x1, y1, x2, y2, conf in tracks:
            a, b = (int(x1), int(y1)), (int(x2), int(y2))
            cv2.rectangle(imagem, a, b, VERDE, 2)
            rotulo = f'{track}  {conf:.0%}'
            (w, h), _ = cv2.getTextSize(rotulo, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            topo = max(a[1] - h - 8, 0)
            cv2.rectangle(imagem, (a[0], topo), (a[0] + w + 8, topo + h + 8), VERDE, -1)
            cv2.putText(imagem, rotulo, (a[0] + 4, topo + h + 3), cv2.FONT_HERSHEY_SIMPLEX, 0.5, BRANCO, 1,
                        cv2.LINE_AA)
        return imagem

    def resumo(self, agora):
        with self.trava:
            estado = self.estado(agora)
            ativa = estado == 'online'
            media = self.permanencia.medias().get(self.zona)
            return {
                'id': self.id, 'nome': self.dados['nome'], 'zona': self.zona, 'zonas': list(self.dados['zonas']),
                'estado': estado,
                'pessoas': self.pessoas if ativa else 0, 'passagens': self.passagens.total,
                'fps': round(self.fps, 1) if ativa else 0,
                'permanenciaS': round(media, 1) if media is not None else None,
            }


class Central:
    def __init__(self, config, publicador, detector=None, simular=False, mostrar=False):
        self.config = config
        self.publicador = publicador
        self.detector = detector
        self.simular = simular
        self.mostrar = mostrar
        self.cameras = {c['id']: CameraLogica(c, config) for c in config.cameras}
        self._fim = threading.Event()
        self._threads = [threading.Thread(target=self._detectar, daemon=True),
                         threading.Thread(target=self._publicar, daemon=True)]

    def iniciar(self):
        for thread in self._threads:
            thread.start()

    def encerrar(self):
        self._fim.set()
        for thread in self._threads:
            if thread.is_alive():
                thread.join(timeout=3)
        for camera in self.cameras.values():
            camera.desligar()

    def configurar(self, id_, dados):
        """Aplica nome, zona, tipo e fonte vindos do painel."""
        camera = self.cameras[id_]
        novo = dict(camera.dados)
        if 'nome' in dados:
            novo['nome'] = validar_nome(dados['nome'])
        if 'zona' in dados and dados['zona'] != camera.zona:
            if dados['zona'] not in ZONAS:
                raise ValueError('Zona desconhecida.')
            novo['zonas'] = {dados['zona']: QUADRO_INTEIRO}
        if 'tipo' in dados:
            # Arquivo local só pela linha de comando ou pelo config.yaml.
            if dados['tipo'] not in ('celular', 'url', 'webcam'):
                raise ValueError('Tipo de câmera desconhecido.')
            novo['tipo'] = dados['tipo']
            novo['fonte'] = validar_fonte(dados['tipo'], dados.get('fonte'))
        with camera.trava:
            if novo != camera.dados:
                camera.dados = novo
                if set(novo['zonas']) != set(camera.contagem):
                    camera.contagem = {zona: 0 for zona in novo['zonas']}
                self.config.salvar_camera(novo)

    def ligar(self, id_):
        rastreador = self.detector.novo_rastreador() if self.detector else None
        self.cameras[id_].ligar(rastreador, self.simular)

    def zerar(self):
        for camera in self.cameras.values():
            with camera.trava:
                camera.zerar()

    def por_token(self, token):
        for camera in self.cameras.values():
            if camera.token and secrets.compare_digest(camera.token.encode(), token.encode()):
                return camera
        return None

    def _coletar(self):
        lote = []
        for camera in self.cameras.values():
            fonte = camera.fonte
            if fonte is None:
                continue
            if isinstance(fonte, CameraCelular) and fonte.seq() == camera.seq:
                continue
            seq, quadro, _ = fonte.quadro()
            if quadro is not None and seq != camera.seq:
                camera.seq = seq
                lote.append((camera, fonte, quadro))
        return lote

    def _passo(self):
        lote = self._coletar()
        if not lote:
            self._fim.wait(0.01)
            return
        reais = [(c, f, q) for c, f, q in lote if not isinstance(f, CameraSimulada)]
        caixas = self.detector.detectar([q for _, _, q in reais]) if reais else []
        por_camera = {c.id: caixa for (c, _, _), caixa in zip(reais, caixas)}
        for camera, fonte, quadro in lote:
            with camera.trava:
                if camera.fonte is not fonte:  # desligada durante a detecção
                    continue
                if isinstance(fonte, CameraSimulada):
                    tracks = fonte.tracks()
                else:
                    tracks = camera.rastreador.atualizar(por_camera[camera.id], quadro)
                altura, largura = quadro.shape[:2]
                eventos = camera.processar(tracks, largura, altura, time.monotonic())
                for tipo in eventos:
                    self.publicador.evento(tipo, camera.id)
                if camera.espectadores > 0 or self.mostrar:
                    imagem = camera.desenhar(quadro, tracks)
                    if camera.espectadores > 0:
                        ok, jpeg = cv2.imencode('.jpg', imagem, [cv2.IMWRITE_JPEG_QUALITY, 75])
                        if ok:
                            camera.previa = jpeg.tobytes()
                            camera.previa_seq += 1
                    if self.mostrar:
                        cv2.imshow(f'Camera {camera.id}', imagem)
        if self.mostrar:
            cv2.waitKey(1)

    def _detectar(self):
        while not self._fim.is_set():
            try:
                self._passo()
            except Exception:
                traceback.print_exc()
                self._fim.wait(1)
        if self.mostrar:
            cv2.destroyAllWindows()

    def _publicar(self):
        proximo_resumo = proximo_mapa = 0.0
        while not self._fim.wait(0.1):
            try:
                agora = time.monotonic()
                online = []
                for camera in self.cameras.values():
                    with camera.trava:
                        if camera.estado(agora) == 'online':
                            online.append((camera, dict(camera.contagem)))
                self.publicador.status(bool(online))
                if online:
                    self.publicador.ocupacao(*combinar_ocupacao([c for _, c in online]))
                if agora >= proximo_resumo:
                    proximo_resumo = agora + 1
                    self.publicador.cameras([c.resumo(agora) for c in self.cameras.values()])
                if agora >= proximo_mapa:
                    proximo_mapa = agora + 10
                    for camera, _ in online:
                        with camera.trava:
                            grade = camera.mapa.para_json()
                        self.publicador.heatmap(camera.id, grade)
            except Exception:
                traceback.print_exc()
