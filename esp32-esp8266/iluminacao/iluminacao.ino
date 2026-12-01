#include <Arduino.h>
#include "controle.h"

#ifdef ARDUINO_ARCH_ESP32
#include "display.h"
#include "rede.h"
#endif

bool luzes[NUM_ZONAS] = {};
int pessoas = 0;
Modo modoAtual = Modo::Automatico;
Fonte fonteAtual = Fonte::Nenhuma;
Ocupacao ocupacaoAtual = {{SEM_CAMERA, SEM_CAMERA, SEM_CAMERA}, 0, 0, false};
bool cameraOnline = false;
int tempoApagarAtual = TEMPO_APAGAR_PADRAO;
Presenca presencas[NUM_ZONAS] = {};

#ifdef ARDUINO_ARCH_ESP32
Comando comandoPendente{};
#endif

void setup() {
  Serial.begin(115200);
  for (const int pino : PINOS_ZONAS) {
    pinMode(pino, OUTPUT);
    digitalWrite(pino, LOW);
  }

#ifdef ARDUINO_ARCH_ESP32
  iniciarDisplay();
  iniciarRede();
#endif
}

void controlar(uint32_t agora) {
  fonteAtual = escolherFonte(agora, ocupacaoAtual, cameraOnline);
  pessoas = fonteAtual == Fonte::Camera ? ocupacaoAtual.total : 0;

  for (int i = 0; i < NUM_ZONAS; i++) {
    const bool detectada = detectarPresenca(fonteAtual, ocupacaoAtual.zonas[i]);
    const bool ocupada = zonaOcupada(presencas[i], detectada, agora, tempoApagarAtual);
    luzes[i] = calcularLuzZona(modoAtual, ocupada);
    digitalWrite(PINOS_ZONAS[i], luzes[i] ? HIGH : LOW);
  }
}

void loop() {
  static uint32_t ultimoControle = 0;
  static bool imediato = true;
  const uint32_t agora = millis();

#ifdef ARDUINO_ARCH_ESP32
  // Um comando por vez: a confirmação sai depois de atualizar os LEDs.
  if (receberComando(comandoPendente)) {
    modoAtual = comandoPendente.modo;
    imediato = true;
  }
  if (receberFluxo(ocupacaoAtual, cameraOnline, tempoApagarAtual)) {
    imediato = true;
  }
#endif

  if (imediato || agora - ultimoControle >= INTERVALO_CONTROLE) {
    imediato = false;
    ultimoControle = agora;
    controlar(agora);

#ifdef ARDUINO_ARCH_ESP32
    Estado estado{modoAtual, {}, pessoas, fonteAtual, {}};
    for (int i = 0; i < NUM_ZONAS; i++) {
      estado.zonas[i] = luzes[i];
    }
    registrarEstado(estado, comandoPendente.id);
    comandoPendente = {};
    atualizarDisplay(agora, estado);
#endif

    Serial.printf("LEDs: %d%d%d | fonte: %s | pessoas: %d\n", luzes[0], luzes[1], luzes[2],
                  fonteAtual == Fonte::Camera ? "camera" : "nenhuma", pessoas);
  }

  delay(10);
}
