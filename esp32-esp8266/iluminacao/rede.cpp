#include "rede.h"

#include <Arduino.h>
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <atomic>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>
#include <initializer_list>

#if __has_include("configuracao.h")
#include "configuracao.h"
#else
#include "configuracao.exemplo.h"
#endif

namespace {
constexpr char TOPICO_TELEMETRIA[] = "grupo3/iluminacao/telemetria";
constexpr char TOPICO_COMANDO[] = "grupo3/iluminacao/comando";
constexpr char TOPICO_STATUS[] = "grupo3/iluminacao/status";
constexpr char TOPICO_CONFIG[] = "grupo3/iluminacao/config";
constexpr char TOPICO_OCUPACAO[] = "grupo3/fluxo/ocupacao";
constexpr char TOPICO_CAMERAS[] = "grupo3/fluxo/status";
constexpr uint32_t INTERVALO_TELEMETRIA = 2000;
constexpr uint32_t INTERVALO_RECONEXAO = 5000;
constexpr size_t TAMANHO_RECEBIDO = 256;
constexpr size_t TAMANHO_TELEMETRIA = 320;
constexpr uint16_t BUFFER_MQTT = 512;

WiFiClient wifi;
PubSubClient mqtt(wifi);
QueueHandle_t comandos = nullptr;
QueueHandle_t ultimoEstado = nullptr;
QueueHandle_t confirmacoes = nullptr;
QueueHandle_t ultimaOcupacao = nullptr;
QueueHandle_t ultimoStatus = nullptr;
QueueHandle_t ultimaConfiguracao = nullptr;
std::atomic<bool> mqttAtivo{false};

bool lerModo(const char *nome, Modo &modo) {
  for (const auto candidato : {Modo::Automatico, Modo::Ligada, Modo::Desligada}) {
    if (strcmp(nome, nomeModo(candidato)) == 0) {
      modo = candidato;
      return true;
    }
  }
  return false;
}

bool lerInteiro(JsonVariantConst valor, int minimo, int maximo, int &saida) {
  if (!valor.is<int>()) {
    return false;
  }
  saida = valor.as<int>();
  return saida >= minimo && saida <= maximo;
}

void tratarComando(const char *texto, size_t tamanho) {
  Comando comando{};
  if (texto[0] == '{') {
    JsonDocument json;
    if (deserializeJson(json, texto, tamanho)) {
      return;
    }
    const char *id = json["id"] | "";
    const size_t comprimento = strlen(id);
    if (comprimento == 0 || comprimento >= sizeof(comando.id) ||
        strspn(id, "0123456789abcdef") != comprimento ||
        !lerModo(json["modo"] | "", comando.modo)) {
      return;
    }
    memcpy(comando.id, id, comprimento + 1);
  } else if (!lerModo(texto, comando.modo)) {
    return;
  }
  xQueueSend(comandos, &comando, 0);
}

void tratarOcupacao(const char *texto, size_t tamanho) {
  JsonDocument json;
  if (deserializeJson(json, texto, tamanho)) {
    return;
  }
  Ocupacao ocupacao{};
  if (!lerInteiro(json["total"], 0, MAX_PESSOAS, ocupacao.total)) {
    return;
  }
  const JsonObjectConst zonas = json["zonas"];
  size_t conhecidas = 0;
  for (int i = 0; i < NUM_ZONAS; i++) {
    ocupacao.zonas[i] = SEM_CAMERA;
    const JsonVariantConst valor = zonas[NOMES_ZONAS[i]];
    if (valor.isNull()) {
      continue;
    }
    if (!lerInteiro(valor, 0, MAX_PESSOAS, ocupacao.zonas[i])) {
      return;
    }
    conhecidas++;
  }
  if (conhecidas == 0 || conhecidas != zonas.size()) {
    return;
  }
  ocupacao.recebidaEm = millis();
  ocupacao.valida = true;
  xQueueOverwrite(ultimaOcupacao, &ocupacao);
}

void tratarConfiguracao(const char *texto, size_t tamanho) {
  JsonDocument json;
  int tempoApagarS = 0;
  if (deserializeJson(json, texto, tamanho) ||
      !lerInteiro(json["tempoApagarS"], TEMPO_APAGAR_MINIMO, TEMPO_APAGAR_MAXIMO, tempoApagarS)) {
    return;
  }
  xQueueOverwrite(ultimaConfiguracao, &tempoApagarS);
}

void aoReceber(char *topico, byte *dados, unsigned int tamanho) {
  if (tamanho == 0 || tamanho >= TAMANHO_RECEBIDO || memchr(dados, '\0', tamanho)) {
    return;
  }

  char texto[TAMANHO_RECEBIDO];
  memcpy(texto, dados, tamanho);
  texto[tamanho] = '\0';

  if (strcmp(topico, TOPICO_COMANDO) == 0) {
    tratarComando(texto, tamanho);
  } else if (strcmp(topico, TOPICO_OCUPACAO) == 0) {
    tratarOcupacao(texto, tamanho);
  } else if (strcmp(topico, TOPICO_CONFIG) == 0) {
    tratarConfiguracao(texto, tamanho);
  } else if (strcmp(topico, TOPICO_CAMERAS) == 0) {
    const bool online = strcmp(texto, "online") == 0;
    if (online || strcmp(texto, "offline") == 0) {
      xQueueOverwrite(ultimoStatus, &online);
    }
  }
}

bool algumaZona(const Estado &estado) {
  for (const bool zona : estado.zonas) {
    if (zona) {
      return true;
    }
  }
  return false;
}

bool mudou(const Estado &a, const Estado &b) {
  return a.modo != b.modo || a.fonte != b.fonte || a.pessoas != b.pessoas || a.porta != b.porta ||
         memcmp(a.zonas, b.zonas, sizeof(a.zonas)) != 0;
}

bool publicar(const Estado &estado) {
  JsonDocument json;
  json["luz"] = algumaZona(estado);
  json["modo"] = nomeModo(estado.modo);
  for (int i = 0; i < NUM_ZONAS; i++) {
    json["zonas"][NOMES_ZONAS[i]] = estado.zonas[i];
  }
  json["pessoas"] = estado.pessoas;
  json["fonte"] = nomeFonte(estado.fonte);
  json["porta"] = estado.porta;
  if (estado.confirmacao[0] != '\0') {
    json["confirmacao"] = estado.confirmacao;
  }

  char mensagem[TAMANHO_TELEMETRIA];
  if (json.overflowed() || measureJson(json) >= sizeof(mensagem)) {
    Serial.println("Telemetria maior que o buffer. Mensagem descartada.");
    return true;  // repetir não resolveria e travaria a fila
  }
  const size_t tamanho = serializeJson(json, mensagem, sizeof(mensagem));
  return mqtt.publish(TOPICO_TELEMETRIA, reinterpret_cast<const uint8_t *>(mensagem), tamanho);
}

bool assinarTopicos() {
  for (const char *topico : {TOPICO_COMANDO, TOPICO_OCUPACAO, TOPICO_CAMERAS, TOPICO_CONFIG}) {
    if (!mqtt.subscribe(topico)) {
      return false;
    }
  }
  return true;
}

void executarRede(void *) {
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_SENHA);

  char id[32];
  snprintf(id, sizeof(id), "grupo3-%012llx", static_cast<unsigned long long>(ESP.getEfuseMac()));
  mqtt.setServer(MQTT_HOST, MQTT_PORTA);
  mqtt.setCallback(aoReceber);
  mqtt.setSocketTimeout(2);
  mqtt.setKeepAlive(10);
  mqtt.setBufferSize(BUFFER_MQTT);

  uint32_t ultimaTentativa = millis() - INTERVALO_RECONEXAO;
  uint32_t ultimaPublicacao = 0;
  Estado publicado{};
  bool precisaPublicar = true;

  while (true) {
    const uint32_t agora = millis();
    if (WiFi.status() != WL_CONNECTED) {
      wifi.stop();
    } else if (!mqtt.connected()) {
      if (agora - ultimaTentativa >= INTERVALO_RECONEXAO) {
        ultimaTentativa = agora;
        if (mqtt.connect(id, TOPICO_STATUS, 1, true, "offline")) {
          if (!assinarTopicos() || !mqtt.publish(TOPICO_STATUS, "online", true)) {
            wifi.stop();
          }
          precisaPublicar = true;
        }
      }
    } else if (mqtt.loop()) {
      Estado estado{};
      while (xQueuePeek(confirmacoes, &estado, 0) == pdTRUE) {
        if (!publicar(estado)) {
          break;
        }
        xQueueReceive(confirmacoes, &estado, 0);
        precisaPublicar = true;
      }

      if (xQueuePeek(ultimoEstado, &estado, 0) == pdTRUE &&
          (precisaPublicar || mudou(estado, publicado) ||
           agora - ultimaPublicacao >= INTERVALO_TELEMETRIA) &&
          publicar(estado)) {
        publicado = estado;
        ultimaPublicacao = agora;
        precisaPublicar = false;
      }
    }

    mqttAtivo = WiFi.status() == WL_CONNECTED && mqtt.connected();
    vTaskDelay(pdMS_TO_TICKS(25));
  }
}
}

const char *nomeModo(Modo modo) {
  switch (modo) {
    case Modo::Ligada: return "ligada";
    case Modo::Desligada: return "desligada";
    case Modo::Automatico: return "automatico";
  }
  return "automatico";
}

void iniciarRede() {
  if (WIFI_SSID[0] == '\0' || MQTT_HOST[0] == '\0') {
    Serial.println("Wi-Fi/MQTT sem configuração. Só o sensor da porta acende as luzes.");
    return;
  }

  comandos = xQueueCreate(8, sizeof(Comando));
  ultimoEstado = xQueueCreate(1, sizeof(Estado));
  confirmacoes = xQueueCreate(8, sizeof(Estado));
  ultimaOcupacao = xQueueCreate(1, sizeof(Ocupacao));
  ultimoStatus = xQueueCreate(1, sizeof(bool));
  ultimaConfiguracao = xQueueCreate(1, sizeof(int));
  if (comandos && ultimoEstado && confirmacoes && ultimaOcupacao && ultimoStatus && ultimaConfiguracao &&
      xTaskCreate(executarRede, "rede", 8192, nullptr, 1, nullptr) == pdPASS) {
    return;
  }

  for (QueueHandle_t *fila : {&comandos, &ultimoEstado, &confirmacoes, &ultimaOcupacao, &ultimoStatus,
                              &ultimaConfiguracao}) {
    if (*fila) {
      vQueueDelete(*fila);
      *fila = nullptr;
    }
  }
  Serial.println("Rede indisponível. Só o sensor da porta acende as luzes.");
}

bool receberComando(Comando &comando) {
  return comandos && xQueueReceive(comandos, &comando, 0) == pdTRUE;
}

bool receberFluxo(Ocupacao &ocupacao, bool &cameraOnline, int &tempoApagarS) {
  if (!ultimaOcupacao) {
    return false;
  }
  bool recebeu = xQueueReceive(ultimaOcupacao, &ocupacao, 0) == pdTRUE;
  recebeu |= xQueueReceive(ultimoStatus, &cameraOnline, 0) == pdTRUE;
  recebeu |= xQueueReceive(ultimaConfiguracao, &tempoApagarS, 0) == pdTRUE;
  return recebeu;
}

void registrarEstado(const Estado &estado, const char *confirmacao) {
  if (!ultimoEstado) {
    return;
  }

  Estado copia = estado;
  copia.confirmacao[0] = '\0';
  xQueueOverwrite(ultimoEstado, &copia);
  if (confirmacao[0] != '\0') {
    strlcpy(copia.confirmacao, confirmacao, sizeof(copia.confirmacao));
    xQueueSend(confirmacoes, &copia, 0);
  }
}

bool wifiConectado() {
  return WiFi.status() == WL_CONNECTED;
}

bool mqttConectado() {
  return mqttAtivo;
}
