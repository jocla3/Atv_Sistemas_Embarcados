# Arquitetura do projeto

```mermaid
flowchart LR
    CEL[Até 3 celulares] -->|HTTPS na rede local| VIS[Módulo de visão]
    VIS -->|contagens| MQTT
    VIS -->|vídeo só em localhost| UI
    ESP[ESP32] --> LED[3 LEDs, um por corredor]
    ESP <-->|MQTT via Wi-Fi| MQTT[Mosquitto]
    MQTT <-->|MQTT| NR[Node-RED]
    NR <-->|HTTP| UI[Painel web]
```

Cada celular filma um corredor. O módulo de visão, em Python, recebe os quadros, detecta e acompanha as pessoas e publica contagens no MQTT. Ele também serve o vídeo com as detecções ao painel, só neste computador. Os quadros ficam na memória até serem processados e são descartados.

Cada câmera controla um LED. No modo automático, o LED acende quando a câmera vê alguém e apaga 10 segundos depois da última detecção. Não há sensor físico: sem câmera ativa há mais de 5 segundos, ou com o status `offline`, as luzes apagam ao fim desse tempo e só voltam com a câmera ou pelos modos manuais. Se só uma câmera cair, apenas o LED dela é afetado. A tarefa de rede do ESP32 roda separada do controle dos LEDs.

O ESP32 publica telemetria periodicamente e após aplicar um comando do painel. O Node-RED entrega ao painel o último estado recebido, verifica se ele ainda é recente e encaminha comandos. O painel aguarda a confirmação do firmware antes de marcar o comando como aplicado.

O modo manual permanece até o retorno ao automático ou a reinicialização do ESP32. Os comandos são publicados sem retenção. Ao reconectar, a placa publica o status e o estado atual.

O Node-RED guarda em memória as últimas 20 mudanças de contagem, luz ou modo. O histórico de ocupação por minuto (24 horas), as passagens do dia e a configuração ficam em arquivo e resistem à reinicialização. Dados simulados e reais são guardados em separado.
