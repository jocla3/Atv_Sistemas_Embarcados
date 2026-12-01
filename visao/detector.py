"""Detecção de pessoas com YOLO e um rastreador ByteTrack por câmera."""

from pathlib import Path

PASTA = Path(__file__).resolve().parent


class Detector:
    def __init__(self, modelo, reserva, conf, imgsz):
        from ultralytics import YOLO, settings

        # A Ultralytics envia estatísticas de uso por padrão. Aqui nada sai da máquina.
        settings.update({'sync': False})
        self.conf, self.imgsz = conf, imgsz
        try:
            self.modelo = YOLO(str(PASTA / modelo))
            self.nome = modelo
        except Exception as erro:
            print(f'Modelo {modelo} indisponível ({erro}). Usando {reserva}.')
            self.modelo = YOLO(str(PASTA / reserva))
            self.nome = reserva

    def detectar(self, quadros):
        """Uma chamada para todas as câmeras: em lote custa bem menos que uma por vez."""
        # O limiar baixo alimenta a segunda etapa do ByteTrack, que recupera pessoas
        # parcialmente encobertas. Só nasce uma pessoa nova acima de `conf`.
        resultados = self.modelo.predict(quadros, conf=0.1, imgsz=self.imgsz, classes=[0], verbose=False)
        return [r.boxes.cpu().numpy() for r in resultados]

    def novo_rastreador(self):
        from ultralytics.trackers.byte_tracker import BYTETracker
        from ultralytics.utils import IterableSimpleNamespace

        return Rastreador(BYTETracker(IterableSimpleNamespace(
            tracker_type='bytetrack', track_high_thresh=self.conf, track_low_thresh=0.1,
            new_track_thresh=self.conf, track_buffer=30, match_thresh=0.95, fuse_score=False)))


class Rastreador:
    """Os identificadores são temporários e valem só dentro de uma câmera."""

    def __init__(self, tracker):
        self._tracker = tracker

    def atualizar(self, caixas, quadro):
        """Devolve [(track_id, x1, y1, x2, y2, conf)]."""
        saida = self._tracker.update(caixas, quadro)
        return [(int(t[4]), *(float(v) for v in t[:4]), float(t[5])) for t in saida]
