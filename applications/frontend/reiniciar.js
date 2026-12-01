'use strict';

(() => {
    const $ = id => document.getElementById(id);
    const janela = $('reiniciar-janela');
    const confirmar = $('reiniciar-confirmar');
    const aviso = $('reiniciar-aviso');

    async function pedir(url) {
        const resposta = await fetch(url, {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ confirmar: true }), signal: AbortSignal.timeout(5000)
        });
        if (!resposta.ok) throw new Error();
    }

    $('reiniciar').addEventListener('click', () => {
        aviso.textContent = '';
        janela.showModal();
    });
    $('reiniciar-cancelar').addEventListener('click', () => janela.close());
    // Clique fora da caixa cancela.
    janela.addEventListener('click', evento => { if (evento.target === janela) janela.close(); });

    confirmar.addEventListener('click', async () => {
        confirmar.disabled = true;
        // A visão vem primeiro: senão ela publicaria de novo o mapa antigo.
        let visao = true;
        try {
            await pedir(`http://${location.hostname}:8090/api/reiniciar`);
        } catch {
            visao = false;
        }
        try {
            await pedir('/api/reiniciar');
            aviso.textContent = visao ? 'Cenário reiniciado.' : 'Cenário reiniciado no painel. O módulo de visão não respondeu.';
            document.dispatchEvent(new CustomEvent('reiniciado'));
        } catch {
            aviso.textContent = 'Não foi possível reiniciar. Verifique se o servidor está no ar e tente de novo.';
        }
        confirmar.disabled = false;
        janela.close();
    });
})();
