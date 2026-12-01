"""API do painel (só neste computador) e página dos celulares (rede local, HTTPS)."""

import asyncio
import datetime
import io
import ipaddress
import socket
import ssl
import time
from pathlib import Path
from urllib.parse import urlparse

import segno
from aiohttp import web

from camera import CameraCelular

PASTA = Path(__file__).resolve().parent
LOCAIS = {'localhost', '127.0.0.1'}
MAX_JPEG = 600 * 1024


def ip_local():
    """IP da rota padrão. O connect de um socket UDP não envia nenhum pacote."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('192.0.2.1', 9))
            return s.getsockname()[0]
        except OSError:
            return '127.0.0.1'


def certificado(ip):
    """Certificado autoassinado. O navegador só libera a câmera do celular em HTTPS."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    pasta = PASTA / 'certificado'
    pasta.mkdir(exist_ok=True)
    arquivo, chave_arquivo = pasta / f'{ip}.crt', pasta / f'{ip}.key'
    agora = datetime.datetime.now(datetime.timezone.utc)
    if arquivo.is_file() and chave_arquivo.is_file():
        atual = x509.load_pem_x509_certificate(arquivo.read_bytes())
        if atual.not_valid_after_utc > agora + datetime.timedelta(days=1):
            return arquivo, chave_arquivo
    chave = ec.generate_private_key(ec.SECP256R1())
    nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Grupo 3 - cameras locais')])
    cert = (x509.CertificateBuilder().subject_name(nome).issuer_name(nome).public_key(chave.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(agora - datetime.timedelta(hours=1))
            .not_valid_after(agora + datetime.timedelta(days=365))
            .add_extension(x509.SubjectAlternativeName([
                x509.IPAddress(ipaddress.ip_address(ip)), x509.DNSName('localhost')]), False)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False)
            .sign(chave, hashes.SHA256()))
    chave_arquivo.write_bytes(chave.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    arquivo.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return arquivo, chave_arquivo


def _origem_local(origem):
    try:
        url = urlparse(origem)
        return url.scheme == 'http' and url.hostname in LOCAIS
    except ValueError:
        return False


@web.middleware
async def proteger_api(request, handler):
    """Só o painel aberto neste computador usa a API.

    O Host barra DNS rebinding. A Origin barra outros sites abertos no navegador.
    """
    if request.url.host not in LOCAIS:
        raise web.HTTPForbidden()
    origem = request.headers.get('Origin')
    if origem is not None and not _origem_local(origem):
        raise web.HTTPForbidden()
    # Imagem só com CORS: um <img> comum em outro site não manda Origin e é recusado.
    if request.path.endswith(('/video', '/qr.svg')) and origem is None:
        raise web.HTTPForbidden()
    if request.method == 'POST' and (origem is None or request.content_type != 'application/json'):
        raise web.HTTPForbidden()
    resposta = web.Response() if request.method == 'OPTIONS' else await handler(request)
    if not resposta.prepared:
        cabecalhos(resposta, origem)
    return resposta


def cabecalhos(resposta, origem):
    resposta.headers['Cache-Control'] = 'no-store'
    resposta.headers['X-Content-Type-Options'] = 'nosniff'
    if origem:
        resposta.headers['Access-Control-Allow-Origin'] = origem
        resposta.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        resposta.headers['Access-Control-Allow-Methods'] = 'GET, POST'
        resposta.headers['Vary'] = 'Origin'


class Servidor:
    def __init__(self, central, config, ip=None):
        self.central = central
        self.porta_painel = config['painel']['porta']
        self.porta_celular = config['celular']['porta']
        self.ip = ip or config['celular']['ip'] or ip_local()
        self._runners = []

    def link(self, camera):
        return f'https://{self.ip}:{self.porta_celular}/c/{camera.token}' if camera.token else None

    def _camera(self, request):
        try:
            return self.central.cameras[int(request.match_info['id'])]
        except (KeyError, ValueError):
            raise web.HTTPNotFound()

    async def listar(self, request):
        agora = time.monotonic()
        cameras = []
        for camera in self.central.cameras.values():
            fonte = camera.fonte
            cameras.append({**camera.resumo(agora), 'tipo': camera.dados['tipo'], 'fonte': camera.dados['fonte'],
                            'link': self.link(camera), 'erro': fonte.erro if fonte else None})
        return web.json_response({
            'cameras': cameras, 'mqtt': self.central.publicador.conectado, 'simulado': self.central.simular,
            'modelo': self.central.detector.nome if self.central.detector else None})

    async def _corpo(self, request):
        try:
            dados = await request.json()
        except ValueError:
            dados = None
        if not isinstance(dados, dict):
            raise ValueError('Envie um objeto JSON.')
        return dados

    async def configurar(self, request):
        camera = self._camera(request)
        try:
            self.central.configurar(camera.id, await self._corpo(request))
        except ValueError as erro:
            return web.json_response({'erro': str(erro)}, status=400)
        return web.json_response({'ok': True})

    async def ligar(self, request):
        camera = self._camera(request)
        try:
            self.central.configurar(camera.id, await self._corpo(request))
            await asyncio.to_thread(self.central.ligar, camera.id)
        except ValueError as erro:
            return web.json_response({'erro': str(erro)}, status=400)
        return web.json_response({'ok': True, 'link': self.link(camera)})

    async def desligar(self, request):
        camera = self._camera(request)
        await asyncio.to_thread(camera.desligar)
        return web.json_response({'ok': True})

    async def reiniciar(self, request):
        try:
            if (await self._corpo(request)).get('confirmar') is not True:
                raise ValueError('Confirme o reinício.')
        except ValueError as erro:
            return web.json_response({'erro': str(erro)}, status=400)
        await asyncio.to_thread(self.central.zerar)
        return web.json_response({'ok': True})

    async def qr(self, request):
        camera = self._camera(request)
        link = self.link(camera)
        if not link:
            raise web.HTTPNotFound()
        saida = io.BytesIO()
        segno.make(link, error='m').save(saida, kind='svg', scale=5, border=3, dark='#173329', light='#ffffff')
        return web.Response(body=saida.getvalue(), content_type='image/svg+xml')

    async def video(self, request):
        camera = self._camera(request)
        resposta = web.StreamResponse(headers={'Content-Type': 'multipart/x-mixed-replace; boundary=quadro'})
        cabecalhos(resposta, request.headers.get('Origin'))
        await resposta.prepare(request)
        camera.espectadores += 1
        seq = -1
        try:
            while camera.fonte is not None:
                jpeg = camera.previa
                if jpeg is not None and camera.previa_seq != seq:
                    seq = camera.previa_seq
                    await resposta.write(b'--quadro\r\nContent-Type: image/jpeg\r\nContent-Length: ' +
                                         str(len(jpeg)).encode() + b'\r\n\r\n' + jpeg + b'\r\n')
                elif request.transport is None or request.transport.is_closing():
                    break
                await asyncio.sleep(0.05)
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        finally:
            camera.espectadores -= 1
        return resposta

    async def pagina_celular(self, request):
        if not self.central.por_token(request.match_info['token']):
            raise web.HTTPNotFound(text='Link expirado. Leia o QR code do painel de novo.')
        return web.FileResponse(PASTA / 'celular.html', headers={
            'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer',
            'Content-Security-Policy': "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                                       "connect-src 'self'; media-src 'self' blob: mediastream:; base-uri 'none'; "
                                       "frame-ancestors 'none'"})

    async def receber_quadro(self, request):
        camera = self.central.por_token(request.match_info['token'])
        fonte = camera.fonte if camera else None
        if not isinstance(fonte, CameraCelular):
            raise web.HTTPGone(text='Câmera desligada no painel.')
        jpeg = await request.read()
        if not jpeg.startswith(b'\xff\xd8'):
            raise web.HTTPBadRequest()
        fonte.receber(jpeg)
        return web.json_response({'nome': camera.dados['nome'], 'pessoas': camera.pessoas,
                                  'passagens': camera.passagens.total}, headers={'Cache-Control': 'no-store'})

    async def iniciar(self):
        painel = web.Application(middlewares=[proteger_api], client_max_size=16 * 1024)
        painel.add_routes([
            web.get('/api/cameras', self.listar),
            web.post('/api/cameras/{id}/config', self.configurar),
            web.post('/api/cameras/{id}/ligar', self.ligar),
            web.post('/api/cameras/{id}/desligar', self.desligar),
            web.post('/api/reiniciar', self.reiniciar),
            web.get('/api/cameras/{id}/qr.svg', self.qr),
            web.get('/api/cameras/{id}/video', self.video),
            web.options('/{resto:.*}', self.listar),
        ])
        celular = web.Application(client_max_size=MAX_JPEG)
        celular.add_routes([web.get('/c/{token}', self.pagina_celular),
                            web.post('/f/{token}', self.receber_quadro)])
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(*certificado(self.ip))
        for app, host, porta, contexto in ((painel, '127.0.0.1', self.porta_painel, None),
                                           (celular, '0.0.0.0', self.porta_celular, tls)):
            runner = web.AppRunner(app, access_log=None, shutdown_timeout=1)
            await runner.setup()
            self._runners.append(runner)
            await web.TCPSite(runner, host, porta, ssl_context=contexto).start()

    async def encerrar(self):
        for runner in self._runners:
            await runner.cleanup()
