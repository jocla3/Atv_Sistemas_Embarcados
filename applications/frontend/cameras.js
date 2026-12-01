'use strict';

// Conversa com o módulo de visão (Python), que roda neste computador na porta 8090.
(() => {
    const servico = `http://${location.hostname}:8090`;
    const estados = { desligada: 'Desligada', aguardando: 'Aguardando', online: 'Detectando', sem_sinal: 'Sem sinal', fora: 'Indisponível' };
    const $ = id => document.getElementById(id);
    const cartoes = new Map();
    let disponivel = false;
    let aba = 'cameras';

    const visivel = () => aba === 'cameras' && !document.hidden;

    async function pedir(caminho, dados) {
        const resposta = await fetch(servico + caminho, dados === undefined ?
            { cache: 'no-store', signal: AbortSignal.timeout(3000) } :
            { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(dados), signal: AbortSignal.timeout(8000) });
        const corpo = await resposta.json().catch(() => ({}));
        if (!resposta.ok) throw new Error(corpo.erro || 'O módulo de visão recusou o pedido.');
        return corpo;
    }

    function criar(camera) {
        const raiz = $('modelo-camera').content.firstElementChild.cloneNode(true);
        const q = classe => raiz.querySelector(classe);
        const c = {
            id: camera.id, raiz, estado: 'desligada', link: null, ocupado: false, erro: '',
            nome: q('.cam-nome'), chip: q('.chip'), img: q('img'), vazio: q('.vazio'), pessoas: q('.n-pessoas'),
            passagens: q('.n-passagens'), fps: q('.n-fps'), tipo: q('.cam-tipo'), campo: q('.campo-fonte'),
            fonte: q('.cam-fonte'), zona: q('.cam-zona'), botao: q('.cam-ligar'), msg: q('.cam-msg')
        };
        c.nome.value = camera.nome;
        c.tipo.value = camera.tipo === 'arquivo' ? 'celular' : camera.tipo;
        c.fonte.value = camera.fonte ?? '';
        c.zona.value = camera.zona;
        raiz.setAttribute('aria-label', `Câmera ${camera.id}`);

        c.nome.addEventListener('change', () => enviar(c, 'config', { nome: c.nome.value }));
        c.nome.addEventListener('keydown', e => { if (e.key === 'Enter') c.nome.blur(); });
        c.zona.addEventListener('change', () => enviar(c, 'config', { zona: c.zona.value }));
        c.tipo.addEventListener('change', () => { c.fonte.value = ''; mostrarCampo(c); });
        c.botao.addEventListener('click', () => c.estado === 'desligada' ? ligar(c) : enviar(c, 'desligar', {}));
        c.img.addEventListener('error', () => { c.img.hidden = true; c.img.removeAttribute('src'); });
        mostrarCampo(c);
        $('cameras').append(raiz);
        cartoes.set(camera.id, c);
        return c;
    }

    function mostrarCampo(c) {
        c.campo.hidden = c.tipo.value === 'celular';
        c.campo.firstChild.textContent = c.tipo.value === 'webcam' ? 'Número da webcam' : 'Endereço';
        c.fonte.placeholder = c.tipo.value === 'webcam' ? '0' : 'http://192.168.0.101:8080/video';
    }

    async function enviar(c, acao, dados) {
        c.ocupado = true;
        c.erro = '';
        pintarBotoes();
        try {
            await pedir(`/api/cameras/${c.id}/${acao}`, dados);
        } catch (erro) {
            c.erro = erro.name === 'Error' ? erro.message : 'Falha ao falar com o módulo de visão.';
        }
        c.ocupado = false;
        await consultar();
    }

    const ligar = c => enviar(c, 'ligar', { tipo: c.tipo.value, fonte: c.fonte.value.trim() });

    function pintarBotoes() {
        let alguma = false, todas = cartoes.size > 0;
        for (const c of cartoes.values()) {
            const ligada = c.estado !== 'desligada' && c.estado !== 'fora';
            alguma ||= ligada;
            todas &&= ligada;
            c.botao.textContent = ligada ? 'Desligar' : 'Ligar câmera';
            c.botao.classList.toggle('principal', !ligada);
            c.botao.disabled = !disponivel || c.ocupado;
            c.tipo.disabled = c.fonte.disabled = !disponivel || ligada;
            c.nome.disabled = c.zona.disabled = !disponivel;
        }
        $('ligar-todas').disabled = !disponivel || todas;
        $('desligar-todas').disabled = !disponivel || !alguma;
    }

    function vazio(c, chave, ...nos) {
        if (c.vazio.dataset.chave === chave) return;
        c.vazio.dataset.chave = chave;
        c.vazio.replaceChildren(...nos);
    }

    function texto(conteudo, classe) {
        const p = document.createElement('p');
        p.textContent = conteudo;
        if (classe) p.className = classe;
        return p;
    }

    function mostrarPrevia(c, camera) {
        const aoVivo = camera.estado === 'online';
        if (aoVivo && visivel()) {
            if (!c.img.hasAttribute('src')) c.img.src = `${servico}/api/cameras/${c.id}/video?t=${Date.now()}`;
            c.img.alt = `Imagem ao vivo de ${camera.nome} com as pessoas detectadas`;
            c.img.hidden = false;
            c.vazio.hidden = true;
            return;
        }
        c.img.hidden = true;
        c.img.removeAttribute('src');
        c.vazio.hidden = false;
        if (camera.link) {
            const chave = 'qr ' + camera.link + camera.estado;
            if (c.vazio.dataset.chave === chave) return;
            const qr = new Image();
            qr.crossOrigin = 'anonymous';
            qr.src = `${servico}/api/cameras/${c.id}/qr.svg?t=${Date.now()}`;
            qr.alt = 'QR code para conectar o celular';
            const link = document.createElement('a');
            link.href = link.textContent = camera.link;
            vazio(c, chave, qr, texto(camera.estado === 'sem_sinal' ? 'O celular parou de enviar. Abra a página de novo.' : 'Leia com o celular, na mesma rede.'),
                texto('O navegador avisa que o certificado é local: toque em Avançado e continue.', 'menor'), link);
        } else if (camera.estado === 'desligada') {
            vazio(c, 'desligada', texto('Câmera desligada'));
        } else {
            vazio(c, 'esp' + camera.erro, texto(camera.erro || 'Aguardando a imagem…'));
        }
    }

    function mostrar(dados) {
        for (const camera of dados.cameras) {
            const c = cartoes.get(camera.id) || criar(camera);
            c.estado = camera.estado;
            c.chip.textContent = estados[camera.estado];
            c.chip.dataset.estado = camera.estado;
            const aoVivo = camera.estado === 'online';
            c.pessoas.textContent = aoVivo ? camera.pessoas : '—';
            c.fps.textContent = aoVivo ? camera.fps.toLocaleString('pt-BR') : '—';
            if (document.activeElement !== c.nome && !c.ocupado) c.nome.value = camera.nome;
            if (document.activeElement !== c.zona && !c.ocupado) c.zona.value = camera.zona;
            c.msg.textContent = c.erro;
            mostrarPrevia(c, camera);
        }
        $('cam-aviso').hidden = dados.mqtt;
        if (!dados.mqtt) $('cam-aviso').textContent = 'A detecção funciona, mas o broker MQTT está fora do ar. As passagens não estão sendo somadas.';
    }

    function mostrarRanking(dados) {
        const cameras = dados.cameras;
        $('cam-simulado').hidden = !dados.simulado;
        for (const camera of cameras) {
            const c = cartoes.get(camera.id);
            if (c) c.passagens.textContent = camera.passagensHoje;
        }
        const maximo = Math.max(1, ...cameras.map(c => c.passagensHoje));
        const ordem = [...cameras].sort((a, b) => b.passagensHoje - a.passagensHoje || a.id - b.id);
        $('ranking').replaceChildren(...ordem.map(camera => {
            const linha = document.createElement('li');
            const nome = document.createElement('span');
            nome.textContent = camera.nome;
            const trilho = document.createElement('div');
            trilho.className = 'trilho';
            const barra = document.createElement('i');
            barra.style.width = camera.passagensHoje / maximo * 100 + '%';
            if (camera.passagensHoje) trilho.append(barra);
            const valor = document.createElement('strong');
            valor.textContent = camera.passagensHoje;
            linha.append(nome, trilho, valor);
            linha.title = camera.permanenciaS === null ? `${camera.passagensHoje} passagens` :
                `${camera.passagensHoje} passagens · permanência média de ${camera.permanenciaS.toLocaleString('pt-BR')} s`;
            return linha;
        }));
        const [primeiro, segundo] = ordem;
        const frase = !primeiro || !primeiro.passagensHoje ? 'Nenhuma passagem registrada hoje.' :
            segundo && segundo.passagensHoje === primeiro.passagensHoje ? `${primeiro.nome} e ${segundo.nome} estão empatados no maior movimento.` :
                `${primeiro.nome} tem o maior movimento.`;
        if ($('ranking-destaque').textContent !== frase) $('ranking-destaque').textContent = frase;
    }

    function indisponivel() {
        $('cam-aviso').hidden = false;
        $('cam-aviso').textContent = 'O módulo de visão está desligado. No computador, execute visao\\iniciar.ps1 (Windows) ou visao/iniciar.sh e aguarde.';
        for (const c of cartoes.values()) {
            c.estado = 'fora';
            c.chip.textContent = estados.fora;
            c.chip.dataset.estado = 'fora';
            c.pessoas.textContent = c.fps.textContent = '—';
            c.img.hidden = true;
            c.img.removeAttribute('src');
            c.vazio.hidden = false;
            vazio(c, 'fora', texto('Módulo de visão desligado'));
        }
    }

    async function consultar() {
        try {
            const dados = await pedir('/api/cameras');
            disponivel = true;
            mostrar(dados);
        } catch {
            disponivel = false;
            indisponivel();
        }
        pintarBotoes();
    }

    async function ciclo() {
        if (visivel()) {
            await consultar();
            try {
                const resposta = await fetch('/api/fluxo', { cache: 'no-store', signal: AbortSignal.timeout(3000) });
                if (resposta.ok) mostrarRanking(await resposta.json());
            } catch { /* o aviso do painel já cobre a falha */ }
        } else {
            for (const c of cartoes.values()) c.img.removeAttribute('src');
        }
        setTimeout(ciclo, 1000);
    }

    $('ligar-todas').addEventListener('click', async () => {
        for (const c of cartoes.values()) if (c.estado === 'desligada') await ligar(c);
    });
    $('desligar-todas').addEventListener('click', async () => {
        for (const c of cartoes.values()) if (c.estado !== 'desligada') await enviar(c, 'desligar', {});
    });
    document.addEventListener('aba', evento => { aba = evento.detail; });
    ciclo();
})();
