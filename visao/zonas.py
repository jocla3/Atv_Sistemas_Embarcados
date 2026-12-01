"""Regras de contagem. Funções puras, sem câmera, modelo ou rede."""

ZONAS = ('corredorA', 'corredorB', 'caixa')
MAX_PESSOAS = 50


def ponto_pe(caixa):
    """Centro da borda inferior de (x1, y1, x2, y2): onde a pessoa pisa."""
    x1, _, x2, y2 = caixa
    return (x1 + x2) / 2, y2


def normalizar(ponto, largura, altura):
    return (min(max(ponto[0] / largura, 0.0), 1.0),
            min(max(ponto[1] / altura, 0.0), 1.0))


def _lado(ponto, a, b):
    return (b[0] - a[0]) * (ponto[1] - a[1]) - (b[1] - a[1]) * (ponto[0] - a[0])


def _na_borda(ponto, a, b, eps=1e-9):
    return (abs(_lado(ponto, a, b)) <= eps and
            min(a[0], b[0]) - eps <= ponto[0] <= max(a[0], b[0]) + eps and
            min(a[1], b[1]) - eps <= ponto[1] <= max(a[1], b[1]) + eps)


def ponto_no_poligono(ponto, poligono):
    """Ray casting. A borda conta como dentro: o pé costuma encostar no fim do quadro."""
    x, y = ponto
    dentro = False
    for i in range(len(poligono)):
        a, b = poligono[i - 1], poligono[i]
        if _na_borda(ponto, a, b):
            return True
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            dentro = not dentro
    return dentro


def zona_do_ponto(ponto, zonas):
    for nome, poligono in zonas.items():
        if ponto_no_poligono(ponto, poligono):
            return nome
    return None


def contar_por_zona(pontos, zonas):
    contagem = {nome: 0 for nome in zonas}
    for ponto in pontos:
        nome = zona_do_ponto(ponto, zonas)
        if nome:
            contagem[nome] += 1
    return contagem


class Suavizador:
    """Mantém a última contagem positiva até a zona ficar vazia por `vazia_apos_s`."""

    def __init__(self, vazia_apos_s):
        self.vazia_apos_s = vazia_apos_s
        self._ultimo = {}

    def atualizar(self, contagem, agora):
        saida = {}
        for zona, total in contagem.items():
            if total > 0:
                self._ultimo[zona] = (total, agora)
                saida[zona] = total
                continue
            anterior, quando = self._ultimo.get(zona, (0, agora))
            saida[zona] = anterior if agora - quando < self.vazia_apos_s else 0
        return saida


def _segmentos_cruzam(p, q, a, b):
    return _lado(p, a, b) * _lado(q, a, b) < 0 and _lado(a, p, q) * _lado(b, p, q) < 0


class ContadorLinha:
    """Conta cruzamentos da linha da porta.

    Olhando de A para B na imagem, passar da esquerda para a direita é `entrada`.
    A margem evita contar quem fica parado sobre a linha. A mesma pessoa só volta
    a contar num sentido depois de cruzar no sentido oposto.
    """

    def __init__(self, a, b, margem=0.02, esquecer_s=10.0):
        self.a, self.b = tuple(a), tuple(b)
        self.margem = margem
        self.esquecer_s = esquecer_s
        self._comprimento = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        if self._comprimento == 0:
            raise ValueError('A linha da porta precisa de dois pontos diferentes.')
        self._tracks = {}

    def atualizar(self, pontos, agora):
        """`pontos` é {track_id: (x, y)}. Devolve a lista de eventos do quadro."""
        eventos = []
        for track, ponto in pontos.items():
            estado = self._tracks.setdefault(track, {'ponto': None, 'ultimo': None, 'visto': agora})
            estado['visto'] = agora
            distancia = _lado(ponto, self.a, self.b) / self._comprimento
            if abs(distancia) < self.margem:
                continue
            anterior = estado['ponto']
            if anterior is not None and _segmentos_cruzam(anterior, ponto, self.a, self.b):
                tipo = 'entrada' if distancia > 0 else 'saida'
                if tipo != estado['ultimo']:
                    estado['ultimo'] = tipo
                    eventos.append(tipo)
            estado['ponto'] = ponto
        self._tracks = {t: e for t, e in self._tracks.items() if agora - e['visto'] <= self.esquecer_s}
        return eventos


class ContadorPassagens:
    """Conta uma vez cada pessoa acompanhada por pelo menos `minimo_s`."""

    def __init__(self, minimo_s, esquecer_s=30.0):
        self.minimo_s = minimo_s
        self.esquecer_s = esquecer_s
        self.total = 0
        self._tracks = {}

    def atualizar(self, tracks, agora):
        novas = 0
        for track in tracks:
            estado = self._tracks.setdefault(track, {'inicio': agora, 'visto': agora, 'contada': False})
            estado['visto'] = agora
            if not estado['contada'] and agora - estado['inicio'] >= self.minimo_s:
                estado['contada'] = True
                novas += 1
        self._tracks = {t: e for t, e in self._tracks.items() if agora - e['visto'] <= self.esquecer_s}
        self.total += novas
        return novas


class Permanencia:
    """Tempo médio das visitas encerradas em cada zona."""

    def __init__(self, tolerancia_s=2.0):
        self.tolerancia_s = tolerancia_s
        self._abertas = {}
        self._soma = {}
        self._visitas = {}

    def _encerrar(self, track):
        zona, inicio, fim = self._abertas.pop(track)
        self._soma[zona] = self._soma.get(zona, 0.0) + fim - inicio
        self._visitas[zona] = self._visitas.get(zona, 0) + 1

    def atualizar(self, zona_por_track, agora):
        for track, zona in zona_por_track.items():
            aberta = self._abertas.get(track)
            if aberta and aberta[0] != zona:
                self._encerrar(track)
                aberta = None
            if zona is not None:
                self._abertas[track] = (zona, aberta[1] if aberta else agora, agora)
        for track in [t for t, v in self._abertas.items() if agora - v[2] > self.tolerancia_s]:
            self._encerrar(track)

    def medias(self):
        return {zona: self._soma[zona] / n for zona, n in self._visitas.items()}


def combinar_ocupacao(por_camera):
    """Soma as contagens das câmeras ativas.

    Zona sem câmera ativa fica de fora, para não ser confundida com "zero pessoas".
    """
    soma = {}
    for contagem in por_camera:
        for nome, total in contagem.items():
            soma[nome] = min(soma.get(nome, 0) + total, MAX_PESSOAS)
    zonas = {nome: soma[nome] for nome in ZONAS if nome in soma}
    return zonas, min(sum(zonas.values()), MAX_PESSOAS)
