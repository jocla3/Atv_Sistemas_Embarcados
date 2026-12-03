#include <Arduino.h>
#include <atomic>
#include "controle.h"

#ifdef ARDUINO_ARCH_ESP32
#include "display.h"
#include "rede.h"
#endif

bool luzes[NUM_ZONAS] = {};
int pessoas = 0;
uint32_t passagensPorta = 0;
Modo modoAtual = Modo::Automatico;
Fonte fonteAtual = Fonte::Sensor;
Ocupacao ocupacaoAtual = {{SEM_CAMERA, SEM_CAMERA, SEM_CAMERA}, 0, 0, false};
bool cameraOnline = false;
int tempoApagarAtual = TEMPO_APAGAR_PADRAO;
Presenca presencas[NUM_ZONAS] = {};

// Escrito pela task do sensor e lido pelo laço principal.
std::atomic<uint32_t> disparosPendentes{0};
FiltroDisparo filtroPorta{};  // só a task do sensor usa

#ifdef ARDUINO_ARCH_ESP32
Comando comandoPendente{};
TaskHandle_t tarefaSensor = nullptr;
#endif

// Corpo da task do sensor, fora dela para ser testado no computador.
// Confirma que a saída continua baixa e descarta disparos repetidos.
void confirmarDisparo(uint32_t agora) {
  if (digitalRead(PINO_SENSOR_PORTA) == LOW && aceitarDisparo(filtroPorta, agora)) {
    disparosPendentes.fetch_add(1);
  }
}

#ifdef ARDUINO_ARCH_ESP32
// A ISR fica na IRAM e só acorda a task: nada de Serial, malloc ou espera aqui.
void IRAM_ATTR aoDetectarPorta() {
  BaseType_t acordou = pdFALSE;
  vTaskNotifyGiveFromISR(tarefaSensor, &acordou);
  portYIELD_FROM_ISR(acordou);
}

void executarSensor(void *) {
  while (true) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    vTaskDelay(pdMS_TO_TICKS(ESPERA_CONFIRMAR_DISPARO));
    confirmarDisparo(millis());
  }
}

void iniciarSensor() {
  pinMode(PINO_SENSOR_PORTA, INPUT_PULLUP);
  // A task nasce antes da interrupção, então a ISR nunca notifica um handle nulo.
  if (xTaskCreate(executarSensor, "sensor", 2048, nullptr, 2, &tarefaSensor) != pdPASS) {
    Serial.println("Sem memória para a task do sensor. A porta não será contada.");
    return;
  }
  attachInterrupt(digitalPinToInterrupt(PINO_SENSOR_PORTA), aoDetectarPorta, FALLING);
}
#endif

void setup() {
  Serial.begin(115200);
  for (const int pino : PINOS_ZONAS) {
    pinMode(pino, OUTPUT);
    digitalWrite(pino, LOW);
  }

#ifdef ARDUINO_ARCH_ESP32
  iniciarSensor();
  iniciarDisplay();
  iniciarRede();
#endif
}

void controlar(uint32_t agora, bool disparoPorta) {
  fonteAtual = escolherFonte(agora, ocupacaoAtual, cameraOnline);
  pessoas = fonteAtual == Fonte::Camera ? ocupacaoAtual.total : 0;

  for (int i = 0; i < NUM_ZONAS; i++) {
    const bool detectada = detectarPresenca(fonteAtual, ocupacaoAtual.zonas[i], disparoPorta);
    const bool ocupada = zonaOcupada(presencas[i], detectada, agora, tempoApagarAtual);
    luzes[i] = calcularLuzZona(modoAtual, ocupada);
    digitalWrite(PINOS_ZONAS[i], luzes[i] ? HIGH : LOW);
  }
}

void loop() {
  static uint32_t ultimoControle = 0;
  static bool imediato = true;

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

  const uint32_t disparos = disparosPendentes.exchange(0);
  if (disparos > 0) {
    passagensPorta += disparos;
    imediato = true;
  }

  // Lido depois de receber a ocupação, que a task de rede marca com millis().
  const uint32_t agora = millis();

  if (imediato || agora - ultimoControle >= INTERVALO_CONTROLE) {
    imediato = false;
    ultimoControle = agora;
    controlar(agora, disparos > 0);

#ifdef ARDUINO_ARCH_ESP32
    Estado estado{modoAtual, {}, pessoas, fonteAtual, passagensPorta, {}};
    for (int i = 0; i < NUM_ZONAS; i++) {
      estado.zonas[i] = luzes[i];
    }
    registrarEstado(estado, comandoPendente.id);
    comandoPendente = {};
    atualizarDisplay(agora, estado);
#endif

    Serial.printf("LEDs: %d%d%d | fonte: %s | pessoas: %d | Porta: %u\n", luzes[0], luzes[1], luzes[2],
                  nomeFonte(fonteAtual), pessoas, static_cast<unsigned>(passagensPorta));
  }

  delay(10);
}
