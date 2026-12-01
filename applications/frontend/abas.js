'use strict';

(() => {
    const abas = [...document.querySelectorAll('[role=tab]')];

    function abrir(aba, focar) {
        for (const item of abas) {
            const ativa = item === aba;
            item.setAttribute('aria-selected', String(ativa));
            item.tabIndex = ativa ? 0 : -1;
            document.getElementById(item.getAttribute('aria-controls')).hidden = !ativa;
        }
        if (focar) aba.focus();
        history.replaceState(null, '', '#' + aba.id.slice(4));
        document.dispatchEvent(new CustomEvent('aba', { detail: aba.id.slice(4) }));
    }

    for (const [i, aba] of abas.entries()) {
        aba.addEventListener('click', () => abrir(aba));
        aba.addEventListener('keydown', evento => {
            const passo = { ArrowRight: 1, ArrowLeft: -1 }[evento.key];
            if (passo) abrir(abas[(i + passo + abas.length) % abas.length], true);
        });
    }

    // Espera os outros scripts registrarem seus eventos.
    addEventListener('DOMContentLoaded', () => {
        abrir(abas.find(a => a.id === 'tab-' + location.hash.slice(1)) || abas[0]);
    });
})();
