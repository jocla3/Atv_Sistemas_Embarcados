# Testes do módulo de visão

## Verificações em computador

Em 01/12/2026, num Ryzen 7 250, só com CPU, `yolo26n.pt` e entrada de 480 px:

| Verificação | Resultado |
| --- | --- |
| `pytest visao/tests` | 41 testes passaram |
| Três navegadores Chrome no lugar dos celulares, ao mesmo tempo | Cerca de 8,7 quadros por segundo em cada câmera |
| "Celular" 2 fechado durante o uso | Só a zona dele saiu da ocupação, e o painel mostrou "Sem sinal" |
| Câmeras desligadas no painel | As páginas pararam de transmitir e o fluxo saiu do ar |
| Três vídeos em tempo real, notebook com pouca carga | 6 de 6, 11 de 12 e 0 de 0 passagens, a cerca de 11 quadros por segundo |
| Os mesmos vídeos, notebook sobrecarregado (CPU em 94%) | 3 de 6, 5 de 12 e 0 de 0: feche outros programas na apresentação |
| Código de rede do ESP32, compilado no computador, com mensagens reais do módulo de visão e do Node-RED | Aceitou todas e recusou as inválidas |
| Webcam do notebook, uma pessoa | Detectada nos 13 quadros processados |

Contagem com recortes de fotos movidos sobre um fundo liso, a 8 quadros por segundo. **Não substitui o teste com pessoas reais.**

| Travessia do quadro | Pessoas | Passagens contadas |
| --- | --- | --- |
| 5 s | 8 | 8 |
| 5 s, duas ao mesmo tempo | 16 | 16 |
| 5 s, a 4 quadros por segundo | 8 | 8 |
| 2,5 s | 8 | 8 |
| 1,75 s | 8 | 5 |
| 1,2 s | 8 | 0 |

## Bancada

| Teste | Como medir | Data | Responsável | Resultado |
| --- | --- | --- | --- | --- |
| Conexão de três celulares reais | Android e iPhone, pelo QR code | | | A executar |
| Acurácia com 1 pessoa por zona | 10 passagens em cada corredor | | | A executar |
| Acurácia com 2 pessoas por zona | 10 passagens em cada corredor | | | A executar |
| Acurácia com 3 pessoas por zona | 10 passagens em cada corredor | | | A executar |
| Latência entre pessoa e LED | Vídeo em câmera lenta, 5 medições | | | A executar |
| Quadros por segundo | Valor do painel após 5 minutos | | | A executar |
| Queda do módulo de visão | Fechar o módulo e cronometrar até os LEDs apagarem | | | A executar |
| Queda de um só celular | Só o LED dele deixa de responder | | | A executar |
| Painel sem internet | Desligar a internet e manter a rede local | | | A executar |
