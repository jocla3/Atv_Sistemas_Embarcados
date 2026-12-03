'use strict';

(() => {
    const NS = 'http://www.w3.org/2000/svg';
    const $ = id => document.getElementById(id);
    const ZONAS = ['corredorA', 'corredorB', 'caixa'];
    const PADRAO = { corredorA: 'Corredor A', corredorB: 'Corredor B', caixa: 'Caixa' };
    const CORES = { corredorA: '#338ced', corredorB: '#e76624', caixa: '#00a888' };
    const RETANGULOS = { corredorA: [8, 8, 200, 304], corredorB: [220, 8, 200, 304], caixa: [432, 8, 200, 304] };
    const RAMPA = ['#141d33', '#0e3d7e', '#1b64be', '#338ced', '#6aabf1', '#b6d5f8'];
    let nomes = { ...PADRAO };
    let aba = 'cameras';
    let registros = [];
    let pontos = [];
    let indice = null;
    let mapas = {};
    let dados = null;

    const visivel = () => aba === 'fluxo' && !document.hidden;
    const numero = v => v.toLocaleString('pt-BR', { maximumFractionDigits: 1 });
    const hora = ts => new Date(ts).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });

    function svg(tag, atributos, conteudo) {
        const no = document.createElementNS(NS, tag);
        for (const [k, v] of Object.entries(atributos)) no.setAttribute(k, v);
        if (conteudo !== undefined) no.textContent = conteudo;
        return no;
    }

    async function ler(url) {
        const resposta = await fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(3000) });
        if (!resposta.ok) throw new Error('Painel indisponível');
        return resposta.json();
    }

    // Uma zona coberta por uma câmera própria aparece com o nome do corredor.
    function atualizarNomes(cameras) {
        nomes = { ...PADRAO };
        for (const c of cameras) if (c.zonas.length === 1) nomes[c.zonas[0]] = c.nome;
    }

    function mostrarCartoes(d) {
        $('fx-total').textContent = d.total ?? '—';
        $('fx-estado').textContent = d.online ? (d.simulado ? 'Dados simulados' : 'Câmeras ativas') : 'Nenhuma câmera ativa';
        $('fx-passagens').textContent = d.passagensHoje;
        $('fx-fonte').textContent = d.placa ? { camera: 'Câmera', sensor: 'Sensor' }[d.placa.fonte] : '—';
        $('fx-fonte-nota').textContent = !d.placa ? 'ESP32 sem dados' : d.placa.simulado ? 'Cliente de teste' :
            d.placa.fonte === 'sensor' ? 'Sem câmera: a porta acende as luzes' : 'Informado pelo ESP32';
        $('fx-porta').textContent = d.placa?.porta ?? '—';
        $('fx-porta-nota').textContent = !d.placa ? 'ESP32 sem dados' :
            d.placa.porta === null ? 'Contagem indisponível' : 'Desde que a placa ligou';
        const alerta = $('fluxo-alerta');
        const mensagem = d.lotado ? `Lotação ultrapassada: ${d.total} pessoas, limite de ${d.config.lotacaoMax}.` : '';
        if (alerta.textContent !== mensagem) alerta.textContent = mensagem;
        alerta.hidden = !d.lotado;
    }

    function lampada(x, y, acesa) {
        const g = svg('g', { transform: `translate(${x} ${y})`, class: acesa ? 'lampada-acesa' : '' });
        const desconhecida = acesa === undefined;
        g.append(svg('path', {
            d: 'M0-11a9 9 0 0 0-5 16v4H5V5A9 9 0 0 0 0-11ZM-4 12H4',
            fill: acesa ? '#ffc94d' : 'none', stroke: acesa ? '#ffc94d' : '#eaf1ff', 'stroke-width': 1.5, 'stroke-linejoin': 'round', opacity: desconhecida ? .3 : 1
        }));
        g.append(svg('title', {}, desconhecida ? 'Sem informação da luz' : acesa ? 'Luz acesa' : 'Luz apagada'));
        return g;
    }

    function desenharPlanta() {
        const calor = document.querySelector('input[name=camada]:checked').value === 'calor';
        const nos = [];
        const resumo = [];
        for (const zona of ZONAS) {
            const [x, y, w, h] = RETANGULOS[zona];
            const total = dados?.zonas[zona];
            const coberta = total !== undefined;
            nos.push(svg('rect', {
                x, y, width: w, height: h, rx: 14, stroke: coberta ? '#5fd8ff66' : '#ffffff40', 'stroke-dasharray': coberta ? 'none' : '5 5',
                fill: calor ? 'none' : coberta ? RAMPA[Math.min(total, 5)] : '#ffffff05'
            }));
            const tinta = !calor && total >= 3 ? '#05101f' : '#eaf1ff';
            const nome = nomes[zona];
            const limite = Math.floor(w / (innerWidth <= 680 ? 13 : 9));
            nos.push(svg('text', { x: x + 14, y: y + 28, 'font-size': 15, 'font-weight': 600, fill: tinta, class: 'halo' },
                nome.length > limite ? nome.slice(0, limite - 1) + '…' : nome));
            nos.push(svg('text', { x: x + 14, y: y + 68, 'font-size': coberta ? 32 : 14, 'font-weight': coberta ? 650 : 400, fill: tinta, class: 'halo' },
                coberta ? total : 'sem câmera'));
            nos.push(svg('circle', { cx: x + w - 26, cy: y + h - 26, r: 19, fill: '#0b1120cc' }));
            nos.push(lampada(x + w - 26, y + h - 26, dados?.placa?.zonas[zona]));
            resumo.push(`${nome}: ${coberta ? total + ' pessoas' : 'sem câmera'}`);
        }
        $('planta').replaceChildren(...nos);
        $('planta').setAttribute('aria-label', 'Planta da loja. ' + resumo.join('. '));
        $('planta').classList.toggle('com-calor', calor);
        $('calor').hidden = !calor;
        $('escala-min').textContent = calor ? 'Menos movimento' : '0 pessoas';
        $('escala-max').textContent = calor ? 'Mais movimento' : '5 ou mais';
        $('planta-nota').textContent = calor ?
            'Cada zona mostra onde as pessoas pisaram no quadro da própria câmera, com peso maior para os últimos minutos. A escala é de cada câmera: use as passagens para comparar corredores.' :
            'A lâmpada mostra a luz informada pelo ESP32. Um corredor tracejado está sem câmera ativa, e a luz dele não acende no automático.';
        if (calor) desenharCalor();
    }

    function desenharCalor() {
        const ctx = $('calor').getContext('2d');
        ctx.clearRect(0, 0, 640, 320);
        for (const camera of dados?.cameras ?? []) {
            const mapa = mapas[camera.id];
            if (!mapa) continue;
            const [x, y, w, h] = camera.zonas.length === 1 ? RETANGULOS[camera.zonas[0]] : [8, 8, 624, 304];
            // Desenha a grade em tamanho real e amplia com suavização.
            const grade = document.createElement('canvas');
            grade.width = mapa.cols;
            grade.height = mapa.linhas;
            const pixels = grade.getContext('2d');
            for (const [i, valor] of mapa.valores.entries()) {
                if (valor < .02) continue;
                pixels.globalAlpha = Math.min(1, .25 + valor);
                pixels.fillStyle = valor < .15 ? '#0f4a96' : valor < .35 ? '#2370cd' : valor < .6 ? '#338ced' : valor < .85 ? '#6aabf1' : '#cce3fd';
                pixels.fillRect(i % mapa.cols, Math.floor(i / mapa.cols), 1, 1);
            }
            ctx.save();
            ctx.beginPath();
            ctx.rect(x, y, w, h);
            ctx.clip();
            ctx.filter = 'blur(5px)';
            ctx.drawImage(grade, x, y, w, h);
            ctx.restore();
        }
    }

    function zonasNoGrafico() {
        return ZONAS.filter(z => registros.some(r => r.zonas[z]));
    }

    function desenharGrafico() {
        const alvo = $('grafico');
        const largura = Math.max(300, alvo.parentElement.clientWidth), altura = 240;
        const m = { e: 34, d: 14, t: 12, b: 28 };
        alvo.setAttribute('viewBox', `0 0 ${largura} ${altura}`);
        const zonas = zonasNoGrafico();
        const fim = Math.floor(Date.now() / 60000) * 60000, inicio = fim - 3600000;
        const maior = Math.max(1, ...registros.flatMap(r => Object.values(r.zonas).map(v => v.media)));
        const passo = [1, 2, 5, 10, 20].find(p => maior / p <= 4) ?? 20;
        const topo = Math.ceil(maior / passo) * passo;
        const X = ts => m.e + (ts - inicio) / 3600000 * (largura - m.e - m.d);
        const Y = v => altura - m.b - v / topo * (altura - m.t - m.b);
        const nos = [];
        for (let v = 0; v <= topo; v += passo) {
            nos.push(svg('line', { x1: m.e, x2: largura - m.d, y1: Y(v), y2: Y(v), stroke: '#ffffff14' }));
            nos.push(svg('text', { x: m.e - 8, y: Y(v) + 4, 'text-anchor': 'end', class: 'eixo' }, v));
        }
        for (let i = 0; i <= 4; i++) {
            const ts = inicio + i * 900000;
            nos.push(svg('text', { x: X(ts), y: altura - 6, 'text-anchor': i === 0 ? 'start' : i === 4 ? 'end' : 'middle', class: 'eixo' }, hora(ts)));
        }
        for (const zona of zonas) {
            let d = '', anterior = null;
            for (const r of registros) {
                if (!r.zonas[zona]) { anterior = null; continue; }
                d += `${anterior !== null && r.ts - anterior <= 90000 ? 'L' : 'M'}${X(r.ts).toFixed(1)} ${Y(r.zonas[zona].media).toFixed(1)}`;
                anterior = r.ts;
            }
            nos.push(svg('path', { d, fill: 'none', stroke: CORES[zona], 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
            const ultimo = registros.findLast(r => r.zonas[zona]);
            nos.push(svg('circle', { cx: X(ultimo.ts), cy: Y(ultimo.zonas[zona].media), r: 4, fill: CORES[zona], stroke: '#0e1526', 'stroke-width': 2 }));
        }
        let pico = null;
        for (const r of registros) for (const zona of zonas) {
            if (r.zonas[zona] && (!pico || r.zonas[zona].media > pico.valor)) pico = { ts: r.ts, zona, valor: r.zonas[zona].media };
        }
        if (pico && pico.valor > 0) {
            nos.push(svg('circle', { cx: X(pico.ts), cy: Y(pico.valor), r: 7, fill: 'none', stroke: '#eaf1ff', 'stroke-width': 1.5 }));
            $('grafico-pico').textContent = `Pico: ${nomes[pico.zona]} às ${hora(pico.ts)}, com média de ${numero(pico.valor)} ${pico.valor < 2 ? 'pessoa' : 'pessoas'}.`;
        } else {
            $('grafico-pico').textContent = registros.length ? 'Ninguém foi visto na última hora.' : 'A primeira média aparece depois de um minuto de dados.';
        }
        const mira = svg('line', { id: 'mira', y1: m.t, y2: altura - m.b, stroke: '#eaf1ff80', visibility: 'hidden' });
        nos.push(mira);
        alvo.replaceChildren(...nos);
        pontos = registros.map(r => ({ r, x: X(r.ts) }));
        $('legenda').replaceChildren(...zonas.map(zona => {
            const item = document.createElement('span');
            const traco = document.createElement('i');
            traco.style.background = CORES[zona];
            item.append(traco, nomes[zona]);
            return item;
        }));
        if (indice !== null) apontar(Math.min(indice, pontos.length - 1));
    }

    function desenharTabela() {
        const zonas = zonasNoGrafico();
        const linha = (tag, valores) => {
            const tr = document.createElement('tr');
            for (const v of valores) {
                const celula = document.createElement(tag);
                celula.textContent = v;
                tr.append(celula);
            }
            return tr;
        };
        $('tab-cab').replaceChildren(linha('th', ['Minuto', ...zonas.map(z => nomes[z] + ' (média / máx.)')]));
        $('tab-corpo').replaceChildren(...[...registros].reverse().map(r => linha('td', [hora(r.ts),
            ...zonas.map(z => r.zonas[z] ? `${numero(r.zonas[z].media)} / ${r.zonas[z].max}` : '—')])));
    }

    function apontar(i) {
        const dica = $('dica');
        const mira = $('mira');
        if (i === null || i < 0 || !pontos[i]) {
            indice = null;
            dica.hidden = true;
            mira?.setAttribute('visibility', 'hidden');
            return;
        }
        indice = i;
        const { r, x } = pontos[i];
        mira.setAttribute('x1', x);
        mira.setAttribute('x2', x);
        mira.setAttribute('visibility', 'visible');
        const titulo = document.createElement('p');
        titulo.textContent = hora(r.ts);
        dica.replaceChildren(titulo, ...zonasNoGrafico().filter(z => r.zonas[z]).map(z => {
            const item = document.createElement('div');
            const traco = document.createElement('i');
            traco.style.background = CORES[z];
            const valor = document.createElement('strong');
            valor.textContent = numero(r.zonas[z].media);
            item.append(traco, valor, nomes[z]);
            return item;
        }));
        dica.hidden = false;
        const limite = $('grafico').clientWidth - dica.offsetWidth;
        dica.style.left = Math.max(0, Math.min(x + 12, limite)) + 'px';
    }

    function atualizarRegistros(lista) {
        registros = lista;
        desenharGrafico();
        desenharTabela();
    }

    $('grafico').addEventListener('pointermove', e => {
        if (!pontos.length) return;
        const x = e.clientX - $('grafico').getBoundingClientRect().left;
        apontar(pontos.reduce((melhor, p, i) => Math.abs(p.x - x) < Math.abs(pontos[melhor].x - x) ? i : melhor, 0));
    });
    $('grafico').addEventListener('pointerleave', () => apontar(null));
    $('grafico').addEventListener('blur', () => apontar(null));
    $('grafico').addEventListener('focus', () => apontar(pontos.length - 1));
    $('grafico').addEventListener('keydown', e => {
        const passo = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
        if (!passo || !pontos.length) return;
        e.preventDefault();
        apontar(Math.min(pontos.length - 1, Math.max(0, (indice ?? pontos.length) + passo)));
    });
    for (const radio of document.querySelectorAll('input[name=camada]')) radio.addEventListener('change', desenharPlanta);

    let volta = 0;
    async function ciclo() {
        if (visivel()) {
            try {
                dados = await ler('/api/fluxo');
                atualizarNomes(dados.cameras);
                mostrarCartoes(dados);
                if (volta++ % 5 === 0) {
                    const [h, calor] = await Promise.all([ler('/api/fluxo/historico?minutos=60'), ler('/api/fluxo/heatmap')]);
                    mapas = calor.cameras;
                    atualizarRegistros(h.registros);
                }
            } catch {
                dados = null;
                for (const id of ['fx-total', 'fx-passagens', 'fx-porta', 'fx-fonte']) $(id).textContent = '—';
                $('fx-estado').textContent = 'Sem conexão com o servidor';
                $('fluxo-alerta').hidden = true;
            }
            desenharPlanta();
        }
        setTimeout(ciclo, 1000);
    }

    document.addEventListener('aba', evento => {
        aba = evento.detail;
        volta = 0;
        if (aba === 'fluxo') desenharPlanta();
    });
    document.addEventListener('reiniciado', () => { volta = 0; });
    addEventListener('resize', () => { if (visivel()) desenharGrafico(); });
    ciclo();
})();
