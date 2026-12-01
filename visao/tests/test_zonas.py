import pytest

from zonas import (ContadorLinha, ContadorPassagens, Permanencia, Suavizador, combinar_ocupacao,
                   contar_por_zona, normalizar, ponto_no_poligono, ponto_pe, zona_do_ponto)

QUADRADO = [[0, 0], [1, 0], [1, 1], [0, 1]]
ZONAS = {'entrada': [[0, 0], [.5, 0], [.5, 1], [0, 1]], 'caixa': [[.5, 0], [1, 0], [1, 1], [.5, 1]]}


def test_ponto_pe_e_normalizacao():
    assert ponto_pe((10, 20, 30, 80)) == (20, 80)
    assert normalizar((320, 480), 640, 480) == (.5, 1)
    assert normalizar((-5, 999), 640, 480) == (0, 1)


@pytest.mark.parametrize('ponto,dentro', [
    ((.5, .5), True), ((1.2, .5), False), ((-.1, .5), False), ((.5, 1.0), True), ((1, 1), True), ((0, .3), True)])
def test_ponto_no_poligono(ponto, dentro):
    assert ponto_no_poligono(ponto, QUADRADO) is dentro


def test_poligono_concavo():
    u = [[0, 0], [1, 0], [1, 1], [.7, 1], [.7, .3], [.3, .3], [.3, 1], [0, 1]]
    assert ponto_no_poligono((.15, .8), u)
    assert not ponto_no_poligono((.5, .8), u)


def test_zona_e_contagem():
    assert zona_do_ponto((.2, .5), ZONAS) == 'entrada'
    assert zona_do_ponto((.8, .5), ZONAS) == 'caixa'
    assert zona_do_ponto((.8, 1.5), ZONAS) is None
    assert contar_por_zona([(.1, .1), (.2, .9), (.9, .9), (2, 2)], ZONAS) == {'entrada': 2, 'caixa': 1}


def test_suavizador_so_zera_depois_do_prazo():
    s = Suavizador(1.0)
    assert s.atualizar({'caixa': 0}, 0)['caixa'] == 0
    assert s.atualizar({'caixa': 2}, 1)['caixa'] == 2
    assert s.atualizar({'caixa': 0}, 1.9)['caixa'] == 2
    assert s.atualizar({'caixa': 1}, 1.95)['caixa'] == 1
    assert s.atualizar({'caixa': 0}, 2.5)['caixa'] == 1
    assert s.atualizar({'caixa': 0}, 3.0)['caixa'] == 0


def linha():
    # Vertical, de baixo para cima: a direita da imagem é o lado de dentro.
    return ContadorLinha((.5, 1), (.5, 0))


def test_linha_conta_os_dois_sentidos():
    c = linha()
    assert c.atualizar({1: (.3, .5)}, 0) == []
    assert c.atualizar({1: (.7, .5)}, 1) == ['entrada']
    assert c.atualizar({1: (.3, .5)}, 2) == ['saida']


def test_linha_nao_conta_duas_vezes_nem_treme():
    c = linha()
    c.atualizar({1: (.3, .5)}, 0)
    eventos = []
    for i, x in enumerate((.49, .51, .495, .505, .6, .59, .8)):
        eventos += c.atualizar({1: (x, .5)}, 1 + i * .1)
    assert eventos == ['entrada']


def test_linha_reconta_so_apos_sentido_oposto():
    c = linha()
    eventos = []
    for i, x in enumerate((.3, .7, .3, .7)):
        eventos += c.atualizar({1: (x, .5)}, i)
    assert eventos == ['entrada', 'saida', 'entrada']


def test_linha_ignora_quem_passa_fora_do_segmento():
    c = ContadorLinha((.5, .4), (.5, 0))
    c.atualizar({1: (.3, .9)}, 0)
    assert c.atualizar({1: (.7, .9)}, 1) == []


def test_linha_esquece_track_antigo_e_recusa_ponto_repetido():
    c = linha()
    c.atualizar({1: (.3, .5)}, 0)
    c.atualizar({}, 11)
    assert c.atualizar({1: (.7, .5)}, 12) == []
    with pytest.raises(ValueError):
        ContadorLinha((.5, .5), (.5, .5))


def test_passagem_exige_tempo_minimo_e_conta_uma_vez():
    c = ContadorPassagens(1.0)
    assert c.atualizar([1], 0) == 0
    assert c.atualizar([1, 2], .5) == 0
    assert c.atualizar([1], 1.0) == 1
    assert c.atualizar([1], 5.0) == 0
    assert c.total == 1


def test_permanencia():
    p = Permanencia(tolerancia_s=2)
    p.atualizar({1: 'entrada'}, 0)
    p.atualizar({1: 'entrada'}, 4)
    p.atualizar({1: 'caixa'}, 5)
    assert p.medias() == {'entrada': 4}
    p.atualizar({1: 'caixa'}, 7)
    p.atualizar({}, 9.5)
    assert p.medias() == {'entrada': 4, 'caixa': 2}


def test_combinar_omite_zona_sem_camera_e_limita():
    assert combinar_ocupacao([{'corredorB': 2}, {'corredorA': 1, 'corredorB': 1}]) == ({'corredorA': 1, 'corredorB': 3}, 4)
    assert combinar_ocupacao([]) == ({}, 0)
    assert combinar_ocupacao([{'caixa': 40}, {'caixa': 40}]) == ({'caixa': 50}, 50)
