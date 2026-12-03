# Arquitetura do projeto

```mermaid
flowchart LR
    CEL[Até 3 celulares] -->|HTTPS na rede local| VIS[Módulo de visão]
    VIS -->|contagens| MQTT
    VIS -->|vídeo só em localhost| UI
    IR[Sensor infravermelho da porta] -->|interrupção no GPIO33| ESP
    ESP[ESP32] --> LED[3 LEDs, um por corredor]
    ESP <-->|MQTT via Wi-Fi| MQTT[Mosquitto]
    MQTT <-->|MQTT| NR[Node-RED]
    NR <-->|HTTP| UI[Painel web]
```

Cada celular filma um corredor. O módulo de visão, em Python, recebe os quadros, detecta e acompanha as pessoas e publica contagens no MQTT. Ele também serve o vídeo com as detecções ao painel, só neste computador. Os quadros ficam na memória até serem processados e são descartados.

Cada câmera controla um LED. No modo automático, o LED acende quando a câmera vê alguém e apaga 10 segundos depois da última detecção. Se só uma câmera cair, apenas o LED dela é afetado. Sem câmera ativa há mais de 5 segundos, ou com o status `offline`, a fonte passa a ser o sensor infravermelho da porta: cada passagem acende os três LEDs pelo mesmo tempo. Com câmera ativa, o sensor apenas conta as entradas.

No firmware, a interrupção do GPIO33 só notifica a task do sensor, que confirma o nível baixo após 20 ms e descarta disparos com menos de 500 ms de intervalo. A tarefa de rede roda separada, e o laço principal é o único que escreve nos LEDs.

O ESP32 publica telemetria periodicamente e após aplicar um comando do painel. O Node-RED entrega ao painel o último estado recebido, verifica se ele ainda é recente e encaminha comandos. O painel aguarda a confirmação do firmware antes de marcar o comando como aplicado.

O modo manual permanece até o retorno ao automático ou a reinicialização do ESP32. Os comandos são publicados sem retenção. Ao reconectar, a placa publica o status e o estado atual.

O Node-RED guarda em memória as últimas 20 mudanças de contagem, luz ou modo. O histórico de ocupação por minuto (24 horas), as passagens do dia e a configuração ficam em arquivo e resistem à reinicialização. Dados simulados e reais são guardados em separado.
