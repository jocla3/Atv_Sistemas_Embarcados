import json

import numpy as np
import pytest

from heatmap import MapaCalor


def test_vazio_nao_divide_por_zero():
    assert not MapaCalor().normalizado().any()


def test_adicionar_posiciona_e_limita_bordas():
    m = MapaCalor(4, 2)
    m.adicionar((0, 0))
    m.adicionar((1, 1), 3)
    assert m.grade[0, 0] == 1 and m.grade[1, 3] == 3
    assert m.normalizado().max() == 1


def test_meia_vida_nao_depende_do_fps():
    rapido, lento = MapaCalor(2, 2, 120), MapaCalor(2, 2, 120)
    for m in (rapido, lento):
        m.adicionar((0, 0), 8)
    for _ in range(1200):
        rapido.decair(.1)
    lento.decair(120)
    assert rapido.grade[0, 0] == pytest.approx(4)
    assert np.allclose(rapido.grade, lento.grade)


def test_json_em_ordem_de_linhas():
    m = MapaCalor(32, 18)
    m.adicionar((.5, 0))
    dado = json.loads(json.dumps(m.para_json()))
    assert (dado['cols'], dado['linhas'], len(dado['valores'])) == (32, 18, 576)
    assert dado['valores'].index(1.0) == 16
