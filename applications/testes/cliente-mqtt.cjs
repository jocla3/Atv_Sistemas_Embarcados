'use strict';

const mqtt = require('mqtt');

const topicos = 'grupo3/iluminacao/';
const topicoOcupacao = 'grupo3/fluxo/ocupacao';
const topicoVisao = 'grupo3/fluxo/status';
const zonas = ['corredorA', 'corredorB', 'caixa'];
const modos = ['automatico', 'ligada', 'desligada'];
const broker = process.env.GRUPO3_DEMO_BROKER || 'mqtt://mqtt:1883';
// Sensor infravermelho simulado: uma passagem pela porta a cada N segundos (0 desliga).
const intervaloPorta = Number(process.env.GRUPO3_DEMO_PORTA_S ?? 8) * 1000;

let modo = 'automatico';
let tempoApagar = 10000;
let ocupacao = null;
let visaoOnline = false;
let passagensPorta = 0;
const ultimaPresenca = {};
let intervalo;
let intervaloSensor;
let encerrando = false;

const cliente = mqtt.connect(broker, {
    connectTimeout: 5000,
    reconnectPeriod: 0,
    will: { topic: topicos + 'status', payload: 'offline', qos: 1, retain: true }
});

function cameraAtiva(agora) {
    return visaoOnline && ocupacao && agora - ocupacao.recebidaEm <= 5000 ? ocupacao : null;
}

// Plano B do firmware: sem câmera, cada passagem pela porta acende os três LEDs.
function passarNaPorta() {
    const agora = Date.now();
    passagensPorta++;
    if (!cameraAtiva(agora)) for (const zona of zonas) ultimaPresenca[zona] = agora;
    console.log(`Passagem simulada pela porta: ${passagensPorta}.`);
    publicarLeitura();
}

function publicarLeitura(confirmacao) {
    // Mesmas regras do firmware.
    const agora = Date.now();
    const camera = cameraAtiva(agora);
    const luzes = {};
    for (const zona of zonas) {
        if (camera && camera.zonas[zona] > 0) ultimaPresenca[zona] = agora;
        const ocupada = zona in ultimaPresenca && agora - ultimaPresenca[zona] < tempoApagar;
        luzes[zona] = modo === 'automatico' ? ocupada : modo === 'ligada';
    }

    const leitura = {
        luz: Object.values(luzes).some(Boolean), modo, zonas: luzes,
        pessoas: camera ? camera.total : 0, fonte: camera ? 'camera' : 'sensor', porta: passagensPorta,
        simulado: true
    };
    if (confirmacao) leitura.confirmacao = confirmacao;
    cliente.publish(topicos + 'telemetria', JSON.stringify(leitura));
    console.log(leitura);
}

async function encerrar(erro) {
    if (encerrando) return;
    encerrando = true;
    clearInterval(intervalo);
    clearInterval(intervaloSensor);
    if (erro) {
        console.error(erro.message);
        process.exitCode = 1;
    }
    try {
        if (cliente.connected) {
            await cliente.publishAsync(topicos + 'status', 'offline', { qos: 1, retain: true });
        }
    } catch (falha) {
        console.error(falha.message);
        process.exitCode = 1;
    } finally {
        await cliente.endAsync();
    }
}

cliente.on('connect', async () => {
    try {
        await cliente.subscribeAsync([topicos + 'comando', topicos + 'config', topicoOcupacao, topicoVisao]);
        await cliente.publishAsync(topicos + 'status', 'online', { qos: 1, retain: true });
        publicarLeitura();
        intervalo = setInterval(() => {
            publicarLeitura();
        }, 1000);
        if (intervaloPorta > 0) intervaloSensor = setInterval(passarNaPorta, intervaloPorta);
    } catch (erro) {
        void encerrar(erro);
    }
});

cliente.on('message', (topico, payload) => {
    if (encerrando) return;

    const texto = payload.toString();
    if (topico === topicoVisao) {
        if (texto === 'online' || texto === 'offline') visaoOnline = texto === 'online';
        return;
    }
    if (topico !== topicos + 'comando') {
        let dado;
        try {
            dado = JSON.parse(texto);
        } catch {
            return;
        }
        if (topico === topicoOcupacao && dado?.zonas) ocupacao = { ...dado, recebidaEm: Date.now() };
        if (topico === topicos + 'config' && dado?.tempoApagarS >= 2) tempoApagar = dado.tempoApagarS * 1000;
        return;
    }

    let comando = { modo: texto };
    if (texto.startsWith('{')) {
        try {
            comando = JSON.parse(texto);
        } catch {
            return;
        }
    }
    if (!comando || !modos.includes(comando.modo)) return;
    modo = comando.modo;
    publicarLeitura(comando.id);
});

cliente.on('error', erro => void encerrar(erro));
cliente.on('close', () => void encerrar(new Error('A conexão com o broker foi encerrada.')));
process.once('SIGINT', () => void encerrar());
process.once('SIGTERM', () => void encerrar());

console.log('Demonstração com a placa simulada. Use um broker separado da bancada.');
