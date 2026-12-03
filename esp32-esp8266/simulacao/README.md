# Simulação do circuito no Wokwi

O [Wokwi](https://wokwi.com) simula a placa com o firmware real, sem precisar montar o circuito. O botão azul faz o papel do sensor infravermelho da porta: como o sensor, ele leva o GPIO33 ao GND ao ser acionado. O botão tem trepidação simulada, o que exercita o filtro do firmware.

| Peça simulada | Ligação |
| --- | --- |
| LEDs vermelho, amarelo e verde, com 220 Ω | GPIO25, GPIO26 e GPIO27 |
| Botão no lugar do sensor IR | GPIO33 e GND |
| OLED SSD1306 | SDA no GPIO21, SCL no GPIO22, 3V3 e GND |

## Executar

Compile a partir da raiz do repositório, com o core esp32 3.3.x e as bibliotecas do [firmware](../README.md):

```sh
arduino-cli compile -b esp32:esp32:esp32 --output-dir esp32-esp8266/simulacao/build esp32-esp8266/iluminacao
```

Abra esta pasta no VS Code com a extensão Wokwi Simulator e escolha **Wokwi: Start Simulator**. Sem `configuracao.h`, a placa fica sem rede, então a fonte é o sensor: cada toque no botão acende os três LEDs por 10 s e soma uma passagem. O monitor serial mostra `fonte: sensor` e `Porta: N`, e o OLED mostra `Sensor  Porta: N`.

Para o fluxo completo, com câmera, MQTT e painel, use o [cliente de teste](../../applications/README.md#demonstração-sem-o-esp32), que simula a placa e uma passagem pela porta a cada 8 s (`GRUPO3_DEMO_PORTA_S`).
