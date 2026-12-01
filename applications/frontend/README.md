# Painel de iluminação

Responsável — Caio Sena (@Caiosenas2101). Protótipo inicial — Rafael Fernandes (@rafaelcf29).

Inicie os serviços conforme [o guia do Docker](../README.md) e abra http://localhost:1880/painel/.

A aba **Câmeras** liga até três celulares, mostra o vídeo com as detecções e compara os corredores. Ela conversa com o [módulo de visão](../../visao/README.md) na porta 8090 deste computador. A aba **Fluxo** mostra a planta, o mapa de calor e a ocupação da última hora.

No rodapé, **Reiniciar cenário** pede confirmação e zera passagens, gráfico, mapa de calor e histórico, sem desligar as câmeras.

A aba **Iluminação** mostra as pessoas na loja, o estado das luzes, o modo de operação e a disponibilidade do ESP32. Os botões ficam disponíveis quando há telemetria recente. A confirmação do comando aparece depois que o firmware informa que o aplicou. O histórico mostra as últimas 20 mudanças de contagem, luz ou modo e fica na memória do Node-RED até o serviço reiniciar.

O [roteiro da interface](../../docs/testes/interface.md) descreve os cenários de teste.
