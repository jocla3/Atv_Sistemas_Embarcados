# Montagem do circuito

Responsável — Rafael Fernandes (@rafaelcf29).

Consulte `circuito.svg` e `circuito.txt`. O desenho representa as conexões elétricas, sem fixar posições na protoboard.

| Componente | Ligação |
| --- | --- |
| ESP32 DevKit | Alimentação por USB |
| LED do corredor 1, com 220 Ω ou 330 Ω | GPIO25 (D25) → resistor → ânodo |
| LED do corredor 2, com 220 Ω ou 330 Ω | GPIO26 (D26) → resistor → ânodo |
| LED do corredor 3, com 220 Ω ou 330 Ω | GPIO27 (D27) → resistor → ânodo |
| Cátodos dos LEDs | GND |
| Sensor infravermelho de obstáculo (porta) | VCC no 3V3, GND no GND, OUT no GPIO33 (D33), nível baixo ao detectar |
| OLED SSD1306 I²C (opcional) | VCC no 3V3, GND no GND, SDA no GPIO21, SCL no GPIO22 |

Monte com a placa desconectada. Confira o valor dos resistores antes de energizar. Verifique o ânodo e o cátodo do LED; normalmente a perna longa indica o ânodo e o lado chato indica o cátodo. Alimente o sensor em 3V3, para que a saída possa ir direto ao GPIO33.

Faça os testes de `docs/testes/hardware.md` e inclua uma foto real da montagem após a verificação.

Referência de GPIO — https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-reference/peripherals/gpio.html
