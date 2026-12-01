# Firmware do ESP32

Responsável — João Cláudio Cavalcanti Beltrão Filho (@jocla3).

O ESP32 controla três LEDs, um por câmera: corredor 1 no GPIO25, corredor 2 no GPIO26 e corredor 3 no GPIO27. No automático, o LED acende quando a câmera vê alguém e apaga 10 segundos depois da última detecção (ajustável por `POST /api/config`). O OLED é opcional.

## Configurar e gravar

1. No Arduino IDE, instale o pacote de placas **esp32** da Espressif e as bibliotecas **PubSubClient**, **ArduinoJson 7**, **Adafruit SSD1306** e **Adafruit GFX**.
2. Copie `iluminacao/configuracao.exemplo.h` para `iluminacao/configuracao.h`. Preencha o nome e a senha da rede Wi-Fi de 2,4 GHz e o IPv4 do computador que executa o Docker. O arquivo local com as credenciais está no `.gitignore`.
3. Abra `iluminacao/iluminacao.ino`, selecione **ESP32 Dev Module**, escolha a porta e grave pelo USB.
4. Abra o monitor serial a **115200 baud** e confira se a fonte muda para `camera` quando uma câmera é ligada no painel.
5. Abra o [painel](http://localhost:1880/painel/) e confira a telemetria e o acionamento pelo navegador.

Sem câmera por mais de 5 segundos, nenhum LED volta a acender no automático: use os modos manuais. Sem o OLED, o firmware segue e avisa no serial.

As luzes dependem da rede: com a configuração vazia, sem Wi-Fi ou sem o broker, os LEDs apagam ao fim do tempo no automático e mantêm o estado nos modos manuais. O modo automático volta ao reiniciar a placa. A placa tenta se reconectar sem interromper o controle dos LEDs.

Se o LED não responder, confira polaridade, resistor, GPIO e o GND comum.

[Roteiro de testes](../docs/testes/firmware.md) · [Contrato MQTT](../docs/PROTOCOLO_MQTT.md)
