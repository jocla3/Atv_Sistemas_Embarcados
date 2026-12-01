"""Leitura e validação da configuração."""

import copy
import math
from pathlib import Path
from urllib.parse import urlparse

import yaml

from zonas import ZONAS

TIPOS = ('celular', 'url', 'webcam', 'arquivo')
QUADRO_INTEIRO = [[0, 0], [1, 0], [1, 1], [0, 1]]


def _ponto(p):
    if (not isinstance(p, (list, tuple)) or len(p) != 2 or
            not all(isinstance(v, (int, float)) and math.isfinite(v) and 0 <= v <= 1 for v in p)):
        raise ValueError(f'Ponto inválido: {p}. Use duas coordenadas de 0 a 1.')
    return [float(v) for v in p]


def validar_zonas(zonas):
    if not isinstance(zonas, dict) or not zonas:
        raise ValueError('A câmera precisa de pelo menos uma zona.')
    saida = {}
    for nome, poligono in zonas.items():
        if nome not in ZONAS:
            raise ValueError(f'Zona desconhecida: {nome}.')
        if not isinstance(poligono, list) or len(poligono) < 3:
            raise ValueError(f'A zona {nome} precisa de pelo menos 3 pontos.')
        saida[nome] = [_ponto(p) for p in poligono]
    return saida


def validar_linha(linha):
    if linha is None:
        return None
    if not isinstance(linha, list) or len(linha) != 2 or linha[0] == linha[1]:
        raise ValueError('A linha da porta precisa de dois pontos diferentes.')
    return [_ponto(p) for p in linha]


def validar_nome(nome):
    nome = ' '.join(nome.split()) if isinstance(nome, str) else ''
    if not 1 <= len(nome) <= 30:
        raise ValueError('O nome precisa ter de 1 a 30 caracteres.')
    return nome


def validar_fonte(tipo, fonte):
    """Valida a fonte vinda do painel ou do arquivo e devolve o valor normalizado."""
    if tipo not in TIPOS:
        raise ValueError('Tipo de câmera desconhecido.')
    if tipo == 'celular':
        return None
    if tipo == 'webcam':
        texto = str(0 if fonte in (None, '') else fonte)
        if not texto.isdigit() or int(texto) > 9:
            raise ValueError('O índice da webcam vai de 0 a 9.')
        return texto
    if tipo == 'url':
        url = urlparse(str(fonte or '').strip())
        if url.scheme not in ('http', 'https', 'rtsp') or not url.hostname:
            raise ValueError('Informe um endereço como http://192.168.0.101:8080/video.')
        if url.scheme == 'http' and url.path in ('', '/'):
            url = url._replace(path='/video')  # o IP Webcam transmite nesse caminho
        return url.geturl()
    if not fonte or not Path(fonte).is_file():
        raise ValueError('Arquivo de vídeo não encontrado.')
    return str(fonte)


def tipo_da_fonte(fonte):
    texto = str(fonte)
    return 'webcam' if texto.isdigit() else 'url' if '://' in texto else 'arquivo'


class Configuracao:
    def __init__(self, caminho):
        self.caminho = Path(caminho)
        self.local = self.caminho.with_name('config.local.yaml')
        dados = yaml.safe_load(self.caminho.read_text(encoding='utf-8'))
        ajustes = {}
        if self.local.is_file():
            ajustes = (yaml.safe_load(self.local.read_text(encoding='utf-8')) or {}).get('cameras') or {}
        self.dados = dados
        self.cameras = []
        for camera in dados['cameras'][:3]:
            camera = {**copy.deepcopy(camera), **(ajustes.get(camera['id']) or {})}
            camera['nome'] = validar_nome(camera['nome'])
            camera['zonas'] = validar_zonas(camera['zonas'])
            camera['linha_porta'] = validar_linha(camera.get('linha_porta'))
            if camera.get('tipo') not in TIPOS:
                raise ValueError(f'Tipo inválido na câmera {camera["id"]}.')
            self.cameras.append(camera)

    def __getitem__(self, chave):
        return self.dados[chave]

    def salvar_camera(self, camera):
        """Grava só os ajustes locais, sem tocar no config.yaml versionado."""
        dados = {}
        if self.local.is_file():
            dados = yaml.safe_load(self.local.read_text(encoding='utf-8')) or {}
        campos = ('nome', 'tipo', 'fonte', 'zonas', 'linha_porta')
        dados.setdefault('cameras', {})[camera['id']] = {c: camera.get(c) for c in campos}
        temporario = self.local.with_suffix('.tmp')
        temporario.write_text(yaml.safe_dump(dados, allow_unicode=True, sort_keys=False), encoding='utf-8')
        temporario.replace(self.local)
