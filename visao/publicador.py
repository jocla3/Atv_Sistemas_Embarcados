"""Publicação MQTT. Só saem contagens e a grade numérica do mapa de calor."""

import json
import os
import threading
import time

import paho.mqtt.client as mqtt


class Publicador:
    def __init__(self, host, porta, prefixo, simulado=False):
        self.prefixo = prefixo
        self.simulado = simulado
        self._status = 'offline'
        self._ultima = None
        self._quando = 0.0
        self._trava = threading.Lock()
        self.cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                   client_id=f'grupo3-visao-{os.getpid()}')
        self.cliente.will_set(f'{prefixo}/status', 'offline', qos=1, retain=True)
        self.cliente.reconnect_delay_set(1, 10)
        self.cliente.max_queued_messages_set(200)
        self.cliente.on_connect = self._ao_conectar
        self.cliente.connect_async(host, porta, keepalive=10)
        self.cliente.loop_start()

    def _ao_conectar(self, cliente, dados, flags, motivo, propriedades):
        if not motivo.is_failure:
            with self._trava:
                self._enviar_status()
                self._ultima = None

    def _enviar_status(self):
        self.cliente.publish(f'{self.prefixo}/status', self._status, qos=1, retain=True)

    @property
    def conectado(self):
        return self.cliente.is_connected()

    def _json(self, assunto, dado, qos=0, retain=False):
        if self.simulado:
            dado = {**dado, 'simulado': True}
        return self.cliente.publish(f'{self.prefixo}/{assunto}', json.dumps(dado, separators=(',', ':')),
                                    qos=qos, retain=retain)

    def status(self, online):
        """`online` significa que há câmera entregando quadros, e não só que o programa abriu."""
        novo = 'online' if online else 'offline'
        with self._trava:
            if novo == self._status:
                return
            self._status = novo
            self._ultima = None
            if self.conectado:
                self._enviar_status()

    def ocupacao(self, zonas, total):
        """Publica quando muda ou a cada 500 ms."""
        agora = time.monotonic()
        with self._trava:
            if not self.conectado or (zonas == self._ultima and agora - self._quando < 0.5):
                return
            self._ultima, self._quando = dict(zonas), agora
        self._json('ocupacao', {'zonas': zonas, 'total': total, 'ts': int(time.time())})

    def evento(self, tipo, camera):
        self._json('eventos', {'tipo': tipo, 'camera': camera, 'ts': int(time.time())}, qos=1)

    def cameras(self, lista):
        if self.conectado:
            self._json('cameras', {'cameras': lista, 'ts': int(time.time())})

    def heatmap(self, camera, grade):
        if self.conectado:
            self._json(f'heatmap/{camera}', {'camera': camera, **grade}, retain=True)

    def encerrar(self):
        with self._trava:
            self._status = 'offline'
        if self.conectado:
            try:
                self.cliente.publish(f'{self.prefixo}/status', 'offline', qos=1, retain=True).wait_for_publish(2)
            except (RuntimeError, ValueError):
                pass
        self.cliente.disconnect()
        self.cliente.loop_stop()
