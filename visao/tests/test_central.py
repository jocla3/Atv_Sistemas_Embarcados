import time

import pytest

from central import CameraLogica, Central
from configuracao import Configuracao, validar_fonte, validar_linha, validar_nome, validar_zonas

BASE = """
conf: 0.35
imgsz: 480
zona_vazia_apos_s: 1.0
sem_quadro_s: 2.0
passagem_min_s: 1.0
heatmap: {cols: 32, linhas: 18, meia_vida_s: 120}
cameras:
  - {id: 1, nome: Corredor 1, tipo: celular, fonte: null, zonas: {corredorA: [[0,0],[1,0],[1,1],[0,1]]}}
  - {id: 2, nome: Corredor 2, tipo: celular, fonte: null, zonas: {corredorB: [[0,0],[1,0],[1,1],[0,1]]}}
"""


class PublicadorFalso:
    conectado = True

    def __init__(self):
        self.estados, self.ocupacoes, self.eventos = [], [], []

    def status(self, online):
        self.estados.append(online)

    def ocupacao(self, zonas, total):
        self.ocupacoes.append((zonas, total))

    def evento(self, tipo, camera):
        self.eventos.append((tipo, camera))

    def cameras(self, lista):
        pass

    def heatmap(self, camera, grade):
        pass


@pytest.fixture
def config(tmp_path):
    arquivo = tmp_path / 'config.yaml'
    arquivo.write_text(BASE, encoding='utf-8')
    return Configuracao(arquivo)


def pessoa(id_=1, x=320):
    return (id_, x - 40, 100, x + 40, 400, .9)


def test_processar_conta_pessoas_zona_e_passagem(config):
    c = CameraLogica(config.cameras[0], config)
    assert c.processar([pessoa()], 640, 480, 10.0) == []
    assert c.processar([pessoa()], 640, 480, 11.0) == ['passagem']
    assert (c.pessoas, c.contagem, c.passagens.total) == (1, {'corredorA': 1}, 1)


def test_estado_acompanha_os_quadros(config):
    c = CameraLogica(config.cameras[0], config)
    assert c.estado(0) == 'desligada'
    c.ligar(None, simular=True)
    assert c.estado(10) == 'aguardando'
    c.processar([], 640, 480, 10.0)
    assert c.estado(11.9) == 'online'
    assert c.estado(12.1) == 'sem_sinal'
    assert c.resumo(12.1)['pessoas'] == 0


def test_camera_parada_tira_o_fluxo_do_ar(config):
    """Sem isso o ESP32 receberia contagens velhas e deixaria a luz acesa."""
    config.dados['sem_quadro_s'] = 0.3
    publicador = PublicadorFalso()
    central = Central(config, publicador, simular=True)
    for camera in central.cameras.values():
        camera.ligar(None, simular=True)
    publicar = central._threads[1]
    publicar.start()
    fim = time.monotonic() + 0.5
    while time.monotonic() < fim:
        central._passo()
    assert publicador.estados[-1] is True
    assert set(publicador.ocupacoes[-1][0]) == {'corredorA', 'corredorB'}

    fim = time.monotonic() + 0.6
    while time.monotonic() < fim:  # só a câmera 1 continua entregando quadros
        for camera in (central.cameras[1],):
            camera.processar([], 640, 480, time.monotonic())
        time.sleep(0.05)
    assert set(publicador.ocupacoes[-1][0]) == {'corredorA'}

    time.sleep(0.6)
    assert publicador.estados[-1] is False
    total = len(publicador.ocupacoes)
    time.sleep(0.3)
    assert len(publicador.ocupacoes) == total
    central._fim.set()
    publicar.join(2)


def test_token_vale_so_enquanto_ligada(config):
    central = Central(config, PublicadorFalso())
    central.ligar(1)
    token = central.cameras[1].token
    assert central.por_token(token) is central.cameras[1]
    assert central.por_token('outro') is None and central.por_token('ção') is None
    central.cameras[1].desligar()
    assert central.por_token(token) is None
    central.ligar(1)
    assert central.cameras[1].token != token


def test_ajuste_do_painel_persiste_sem_mudar_o_arquivo_versionado(config):
    antes = config.caminho.read_text(encoding='utf-8')
    central = Central(config, PublicadorFalso())
    central.configurar(1, {'nome': '  Bebidas ', 'zona': 'caixa', 'tipo': 'url', 'fonte': 'http://10.0.0.5:8080'})
    nova = Configuracao(config.caminho).cameras[0]
    assert (nova['nome'], list(nova['zonas']), nova['fonte']) == ('Bebidas', ['caixa'], 'http://10.0.0.5:8080/video')
    assert config.caminho.read_text(encoding='utf-8') == antes


@pytest.mark.parametrize('dados', [
    {'nome': ''}, {'nome': 'x' * 31}, {'nome': 3}, {'zona': 'deposito'}, {'zona': 'entrada'}, {'zona': ['caixa']},
    {'tipo': 'arquivo', 'fonte': 'config.yaml'}, {'tipo': 'url', 'fonte': 'file:///etc/passwd'},
    {'tipo': 'url', 'fonte': 'C:\\video.mp4'}, {'tipo': 'webcam', 'fonte': '-1'}, {'tipo': 'webcam', 'fonte': '99'}])
def test_painel_nao_aplica_ajuste_invalido(config, dados):
    central = Central(config, PublicadorFalso())
    antes = dict(central.cameras[1].dados)
    with pytest.raises(ValueError):
        central.configurar(1, dados)
    assert central.cameras[1].dados == antes


def test_validadores():
    assert validar_nome(' a  b ') == 'a b'
    assert validar_fonte('webcam', None) == '0'
    assert validar_fonte('url', 'http://1.2.3.4:8080/video') == 'http://1.2.3.4:8080/video'
    assert validar_linha([[0, 0], [1, 1]]) == [[0, 0], [1, 1]]
    for ruim in ([[0, 0], [0, 0]], [[0, 0]], [[0, 2], [1, 1]]):
        with pytest.raises(ValueError):
            validar_linha(ruim)
    for ruim in ({}, {'x': [[0, 0], [1, 0], [1, 1]]}, {'caixa': [[0, 0], [1, 1]]}, {'caixa': [[0, 0], [1, 0], ['a', 1]]}):
        with pytest.raises(ValueError):
            validar_zonas(ruim)


def test_encerrar_antes_de_iniciar_nao_quebra(config):
    """Acontece quando a porta já está em uso."""
    Central(config, PublicadorFalso()).encerrar()


def test_zerar_mantem_a_camera_ligada(config):
    central = Central(config, PublicadorFalso(), simular=True)
    camera = central.cameras[1]
    camera.ligar(None, simular=True)
    camera.processar([pessoa()], 640, 480, 10.0)
    camera.processar([pessoa()], 640, 480, 11.0)
    assert camera.passagens.total == 1 and camera.mapa.grade.any()
    central.zerar()
    assert camera.passagens.total == 0 and not camera.mapa.grade.any()
    assert camera.estado(11.5) == 'online' and camera.fonte is not None
