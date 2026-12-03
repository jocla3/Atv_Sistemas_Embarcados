#pragma once

#include <stdint.h>

// Lógica pura: nenhuma chamada do Arduino. O tempo entra como parâmetro, em ms.

enum class Modo { Automatico, Ligada, Desligada };
// Câmera quando a visão publica contagens recentes; senão, o sensor infravermelho da porta.
enum class Fonte { Camera, Sensor };

// Um LED por câmera: corredor 1, corredor 2 e corredor 3.
constexpr int NUM_ZONAS = 3;
constexpr const char *NOMES_ZONAS[NUM_ZONAS] = {"corredorA", "corredorB", "caixa"};
constexpr int PINOS_ZONAS[NUM_ZONAS] = {25, 26, 27};

// Sensor infravermelho de obstáculo na porta: saída em nível baixo ao detectar.
constexpr int PINO_SENSOR_PORTA = 33;

constexpr int PINO_SDA = 21;
constexpr int PINO_SCL = 22;

constexpr int MAX_PESSOAS = 50;
constexpr int TEMPO_APAGAR_PADRAO = 10;
constexpr int TEMPO_APAGAR_MINIMO = 2;
constexpr int TEMPO_APAGAR_MAXIMO = 120;

constexpr uint32_t VALIDADE_OCUPACAO = 5000;
constexpr uint32_t INTERVALO_CONTROLE = 250;
constexpr uint32_t INTERVALO_DISPLAY = 500;
constexpr uint32_t ESPERA_CONFIRMAR_DISPARO = 20;  // ms após a borda, para filtrar ruído
constexpr uint32_t INTERVALO_MIN_DISPARO = 500;    // disparos mais próximos contam uma vez

constexpr int SEM_CAMERA = -1;

struct Ocupacao {
  int zonas[NUM_ZONAS];  // SEM_CAMERA quando nenhuma câmera ativa cobre a zona
  int total;
  uint32_t recebidaEm;
  bool valida;
};

struct Presenca {
  uint32_t ultima;
  bool houve;
};

inline Fonte escolherFonte(uint32_t agora, const Ocupacao &ocupacao, bool cameraOnline) {
  // `agora` deve ser lido depois de receber a ocupação, senão a diferença dá a volta.
  const bool recente = ocupacao.valida && agora - ocupacao.recebidaEm <= VALIDADE_OCUPACAO;
  return cameraOnline && recente ? Fonte::Camera : Fonte::Sensor;
}

// Com câmera, vale a contagem do corredor. Plano B: cada passagem na porta acende todos.
inline bool detectarPresenca(Fonte fonte, int pessoasNaZona, bool disparoPorta) {
  return fonte == Fonte::Camera ? pessoasNaZona > 0 : disparoPorta;
}

struct FiltroDisparo {
  uint32_t ultimo;
  bool houve;
};

// Aceita um disparo confirmado se o anterior aceito foi há pelo menos INTERVALO_MIN_DISPARO.
inline bool aceitarDisparo(FiltroDisparo &filtro, uint32_t agora) {
  if (filtro.houve && agora - filtro.ultimo < INTERVALO_MIN_DISPARO) {
    return false;
  }
  filtro = {agora, true};
  return true;
}

inline const char *nomeFonte(Fonte fonte) {
  return fonte == Fonte::Camera ? "camera" : "sensor";
}

// A luz espera `tempoApagarS` depois da última detecção, inclusive se a câmera cair.
inline bool zonaOcupada(Presenca &presenca, bool detectada, uint32_t agora, int tempoApagarS) {
  if (detectada) {
    presenca = {agora, true};
  } else if (presenca.houve && agora - presenca.ultima >= static_cast<uint32_t>(tempoApagarS) * 1000) {
    presenca.houve = false;
  }
  return presenca.houve;
}

inline bool calcularLuzZona(Modo modo, bool ocupada) {
  if (modo != Modo::Automatico) {
    return modo == Modo::Ligada;
  }
  return ocupada;
}
