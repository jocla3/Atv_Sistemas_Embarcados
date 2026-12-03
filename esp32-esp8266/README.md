# Firmware do ESP32

Responsável — João Cláudio Cavalcanti Beltrão Filho (@jocla3).

O ESP32 controla três LEDs, um por câmera: corredor 1 no GPIO25, corredor 2 no GPIO26 e corredor 3 no GPIO27. No automático, o LED acende quando a câmera vê alguém e apaga 10 segundos depois da última detecção (ajustável por `POST /api/config`). O sensor infravermelho da porta, no GPIO33, conta as entradas; sem câmera, cada passagem acende os três LEDs. O OLED é opcional.

## Configurar e gravar

1. No Arduino IDE, instale o pacote de placas **esp32** da Espressif e as bibliotecas **PubSubClient**, **ArduinoJson 7**, **Adafruit SSD1306** e **Adafruit GFX**.
2. Copie `iluminacao/configuracao.exemplo.h` para `iluminacao/configuracao.h`. Preencha o nome e a senha da rede Wi-Fi de 2,4 GHz e o IPv4 do computador que executa o Docker. O arquivo local com as credenciais está no `.gitignore`.
3. Abra `iluminacao/iluminacao.ino`, selecione **ESP32 Dev Module**, escolha a porta e grave pelo USB.
4. Abra o monitor serial a **115200 baud**. Passe a mão em frente ao sensor da porta e confira se o contador `Porta` sobe. Confira também se a fonte muda de `sensor` para `camera` quando uma câmera é ligada no painel.
5. Abra o [painel](http://localhost:1880/painel/) e confira a telemetria e o acionamento pelo navegador.

Sem câmera por mais de 5 segundos, a fonte passa a ser o sensor da porta. A interrupção do GPIO33 notifica uma task do FreeRTOS, que confirma a leitura após 20 ms e ignora disparos com menos de 500 ms de intervalo. Sem o OLED, o firmware segue e avisa no serial.

Com a configuração vazia, sem Wi-Fi ou sem o broker, o sensor da porta continua acendendo os LEDs no automático, e os modos manuais mantêm o estado. O modo automático volta ao reiniciar a placa. A placa tenta se reconectar sem interromper o controle dos LEDs.

Se o LED não responder, confira polaridade, resistor, GPIO e o GND comum. Se a porta não contar, confira a alimentação do sensor em 3V3 e ajuste o potenciômetro dele até o LED do módulo acender com a mão a poucos centímetros.

A pasta [simulacao](simulacao/README.md) tem o circuito no Wokwi, com o firmware real.

[Roteiro de testes](../docs/testes/firmware.md) · [Contrato MQTT](../docs/PROTOCOLO_MQTT.md)
