#ifdef ARDUINO_ARCH_ESP32
#include "display.h"

#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Arduino.h>
#include <Wire.h>

namespace {
Adafruit_SSD1306 tela(128, 64, &Wire, -1);
bool disponivel = false;

// begin() não confere se o display respondeu: a varredura do endereço confere.
bool responde(uint8_t endereco) {
  Wire.beginTransmission(endereco);
  return Wire.endTransmission() == 0;
}
}

void iniciarDisplay() {
  Wire.begin(PINO_SDA, PINO_SCL);
  for (const uint8_t endereco : {0x3C, 0x3D}) {
    if (responde(endereco) && tela.begin(SSD1306_SWITCHCAPVCC, endereco, true, false)) {
      disponivel = true;
      tela.setTextColor(SSD1306_WHITE);
      tela.clearDisplay();
      tela.display();
      return;
    }
  }
  Serial.println("Display OLED não encontrado. Seguindo sem ele.");
}

void atualizarDisplay(uint32_t agora, const Estado &estado) {
  static uint32_t ultima = 0;
  if (!disponivel || agora - ultima < INTERVALO_DISPLAY) {
    return;
  }
  ultima = agora;

  tela.clearDisplay();
  tela.setCursor(0, 0);
  tela.setTextSize(1);
  tela.print("Pessoas na loja");
  tela.setCursor(0, 12);
  tela.setTextSize(3);
  if (estado.fonte == Fonte::Camera) {
    tela.print(estado.pessoas);
  } else {
    tela.print("--");
  }
  tela.setTextSize(1);
  tela.setCursor(0, 40);
  tela.printf("%s  Porta: %u", estado.fonte == Fonte::Camera ? "Camera" : "Sensor",
              static_cast<unsigned>(estado.porta));
  tela.setCursor(0, 48);
  tela.printf("Modo: %s", nomeModo(estado.modo));
  tela.setCursor(0, 56);
  tela.printf("WiFi %s  MQTT %s", wifiConectado() ? "ok" : "--", mqttConectado() ? "ok" : "--");
  tela.display();
}
#endif
