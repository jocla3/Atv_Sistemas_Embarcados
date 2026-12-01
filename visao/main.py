"""Detecção de pessoas com até três câmeras. Nenhum quadro é gravado em disco."""

import argparse
import asyncio
import signal
import threading
from pathlib import Path

from central import Central
from configuracao import Configuracao, tipo_da_fonte, validar_fonte
from publicador import Publicador
from servidor import Servidor

PASTA = Path(__file__).resolve().parent


def argumentos():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', default=PASTA / 'config.yaml')
    p.add_argument('--fonte', action='append', default=[],
                   help='URL, índice da webcam ou arquivo. Repita para ligar até três câmeras ao abrir.')
    p.add_argument('--mostrar', action='store_true', help='abre uma janela por câmera neste computador')
    p.add_argument('--simular', action='store_true', help='pessoas fictícias, sem câmera e sem IA')
    p.add_argument('--mqtt-host')
    p.add_argument('--mqtt-porta', type=int)
    p.add_argument('--ip', help='IP deste computador que os celulares devem acessar')
    return p.parse_args()


async def executar(args):
    config = Configuracao(args.config)
    if len(args.fonte) > len(config.cameras):
        raise SystemExit('São no máximo três câmeras.')
    for camera, fonte in zip(config.cameras, args.fonte):
        camera['tipo'] = tipo_da_fonte(fonte)
        camera['fonte'] = validar_fonte(camera['tipo'], fonte)

    detector = None
    if not args.simular:
        from detector import Detector
        print('Carregando o modelo…')
        detector = Detector(config['modelo'], config['modelo_reserva'], config['conf'], config['imgsz'])

    mqtt = config['mqtt']
    publicador = Publicador(args.mqtt_host or mqtt['host'], args.mqtt_porta or mqtt['porta'],
                            mqtt['prefixo'], args.simular)
    central = Central(config, publicador, detector, args.simular, args.mostrar)
    servidor = Servidor(central, config, args.ip)
    fim = asyncio.Event()
    laco = asyncio.get_running_loop()
    for sinal in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sinal, lambda *_: laco.call_soon_threadsafe(fim.set))
    try:
        try:
            await servidor.iniciar()
        except OSError as erro:
            raise SystemExit(f'Não foi possível abrir as portas {servidor.porta_painel} e {servidor.porta_celular}. '
                             f'O módulo já está aberto em outra janela? ({erro})')
        central.iniciar()
        for camera in config.cameras if args.simular else config.cameras[:len(args.fonte)]:
            central.ligar(camera['id'])
        print(f'Pronto. Abra a aba Câmeras do painel. Celulares acessam https://{servidor.ip}:{servidor.porta_celular}')
        if args.simular:
            print('Modo de simulação: os dados são fictícios.')
        while not fim.is_set():  # o intervalo deixa o Windows entregar o Ctrl+C
            try:
                await asyncio.wait_for(fim.wait(), 0.5)
            except asyncio.TimeoutError:
                pass
    finally:
        print('Encerrando…')
        await asyncio.to_thread(central.encerrar)
        await asyncio.to_thread(publicador.encerrar)
        await servidor.encerrar()


if __name__ == '__main__':
    assert threading.current_thread() is threading.main_thread()
    try:
        asyncio.run(executar(argumentos()))
    except (ValueError, OSError) as erro:
        raise SystemExit(f'Erro: {erro}')
