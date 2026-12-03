# Contrato MQTT

Responsável — Raul Vila Nova (@raulvnc).

O firmware, o Node-RED e o painel seguem os tópicos abaixo.

Broker local Mosquitto na porta 1883. No Node-RED em Docker, configure o host `mqtt`. No ESP32, use o endereço IPv4 do computador na mesma rede Wi-Fi. Cada cliente deve ter um identificador diferente.

| Tópico | Publicador | Assinante | Conteúdo |
| --- | --- | --- | --- |
| grupo3/iluminacao/telemetria | ESP32 | Node-RED | JSON com luz, modo, zonas, pessoas, fonte e porta |
| grupo3/iluminacao/comando | Node-RED | ESP32 | Modo em texto ou JSON com modo e id |
| grupo3/iluminacao/status | ESP32/broker | Node-RED | online ou offline |
| grupo3/iluminacao/config | Node-RED | ESP32 | JSON com lotacaoMax e tempoApagarS |
| grupo3/fluxo/ocupacao | visão | ESP32, Node-RED | JSON com pessoas por zona |
| grupo3/fluxo/eventos | visão | Node-RED | JSON de passagem, entrada ou saída |
| grupo3/fluxo/cameras | visão | Node-RED | JSON com o estado de cada câmera, a cada 1 s |
| grupo3/fluxo/heatmap/N | visão | Node-RED | JSON com a grade da câmera N, a cada 10 s |
| grupo3/fluxo/status | visão/broker | todos | online ou offline |

Exemplo de telemetria:

```json
{"luz":true,"modo":"automatico","zonas":{"corredorA":true,"corredorB":false,"caixa":false},"pessoas":2,"fonte":"camera","porta":7}
```

`pessoas` é inteiro entre 0 e 50. `luz` é booleano. `modo` assume `automatico`, `ligada` ou `desligada`. `luz` indica que alguma zona está acesa. `fonte` assume `camera` ou `sensor`: sem ocupação válida há mais de 5 s, ou com `grupo3/fluxo/status` em `offline`, a fonte é o sensor infravermelho da porta, e cada passagem acende os três LEDs pelo tempo para apagar. `porta` é inteiro a partir de 0 e conta as passagens pela porta desde que a placa ligou, com qualquer fonte. O Node-RED ainda aceita `nenhuma`, de firmwares anteriores, e a trata como `sensor`. O dispositivo deve enviar telemetria periodicamente e após aplicar um comando válido.

Comandos usam QoS 0 e `retain=false`. O ESP32 deve ignorar mensagens desconhecidas. Repetir um comando válido deve manter o mesmo estado. O status deve usar retenção e Last Will `offline`. Ao conectar, o dispositivo publica `online` e seu estado atual.

Os botões de diagnóstico do Node-RED enviam os modos em texto. O painel envia um comando identificado, como `{"modo":"ligada","id":"e81d3f17cfc387a8"}`. Depois de atualizar o GPIO, o ESP32 inclui o campo `confirmacao` com esse identificador na próxima telemetria do comando. O painel aguarda o identificador recebido para informar que o firmware aplicou o comando.

O Node-RED fornece `GET /api/estado` e `POST /api/comando`. Para enviar um comando, use o tipo `application/json` e o campo `modo`. A API responde com HTTP 202 e um identificador quando encaminha o comando ao broker. Sem telemetria recente ou conexão ativa, responde com HTTP 503.

O cliente da demonstração usa o campo opcional `simulado: true` na telemetria e simula uma passagem pela porta a cada 8 s (`GRUPO3_DEMO_PORTA_S`, 0 desliga). Assim, o painel identifica as leituras e confirmações do teste.

## Fluxo de pessoas

```json
{"zonas":{"corredorA":1,"corredorB":2},"total":3,"ts":1796130191}
```

A ocupação é publicada a cada 500 ms e quando muda (QoS 0, sem retenção). Os nomes possíveis são `corredorA`, `corredorB` e `caixa`, um para cada LED, com valores de 0 a 50. **Uma zona sem câmera ativa não aparece na mensagem**, e o LED dela não acende no automático. `total` é a soma das zonas.

`status` é `online` enquanto ao menos uma câmera entrega quadros (QoS 1, retido, Last Will `offline`). Se todas param por 2 segundos, o módulo publica `offline` e deixa de enviar ocupação, mesmo com o programa aberto.

Os eventos usam QoS 1, sem retenção: `{"tipo":"passagem","camera":2,"ts":1796130191}`. `passagem` é uma pessoa acompanhada por pelo menos 1 segundo. `entrada` e `saida` dependem da linha da porta, que é opcional.

O mapa de calor usa QoS 0 com retenção: `{"camera":1,"cols":32,"linhas":18,"valores":[...]}`, com valores de 0 a 1, linha por linha. A escala é de cada câmera.

A configuração usa QoS 1 com retenção: `{"lotacaoMax":5,"tempoApagarS":10}`, com faixas de 1 a 50 e de 2 a 120. O ESP32 usa só `tempoApagarS`. O painel usa `lotacaoMax` no alerta. O Mosquitto não grava em disco, então o Node-RED guarda o valor e publica de novo ao reconectar.

No modo de simulação, as mensagens levam `simulado: true`.

## API do Node-RED

| Rota | Conteúdo |
| --- | --- |
| `GET /api/fluxo` | Zonas, câmeras, passagens do dia, estado da placa e configuração |
| `GET /api/fluxo/historico?minutos=60` | Média e máximo por minuto em cada zona, de 1 a 1440 minutos |
| `GET /api/fluxo/heatmap` | Última grade de cada câmera |
| `POST /api/reiniciar` | Com `{"confirmar":true}`, zera passagens, histórico, mapas e o dia. Responde 200, 400 ou 415 |
| `POST /api/config` | Valida e publica a configuração. Responde 202, 400 ou 415 |
