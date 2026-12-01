#pragma once

#include <stdint.h>

// Lógica pura: nenhuma chamada do Arduino. O tempo entra como parâmetro, em ms.

enum class Modo { Automatico, Ligada, Desligada };
enum class Fonte { Camera, Nenhuma };

// Um LED por câmera: corredor 1, corredor 2 e corredor 3.
constexpr int NUM_ZONAS = 3;
constexpr const char *NOMES_ZONAS[NUM_ZONAS] = {"corredorA", "corredorB", "caixa"};
constexpr int PINOS_ZONAS[NUM_ZONAS] = {25, 26, 27};

constexpr int PINO_SDA = 21;
constexpr int PINO_SCL = 22;

constexpr int MAX_PESSOAS = 50;
constexpr int TEMPO_APAGAR_PADRAO = 10;
constexpr int TEMPO_APAGAR_MINIMO = 2;
constexpr int TEMPO_APAGAR_MAXIMO = 120;

constexpr uint32_t VALIDADE_OCUPACAO = 5000;
constexpr uint32_t INTERVALO_CONTROLE = 250;
constexpr uint32_t INTERVALO_DISPLAY = 500;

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
  const bool recente = ocupacao.valida && agora - ocupacao.recebidaEm <= VALIDADE_OCUPACAO;
  return cameraOnline && recente ? Fonte::Camera : Fonte::Nenhuma;
}

inline bool detectarPresenca(Fonte fonte, int pessoasNaZona) {
  return fonte == Fonte::Camera && pessoasNaZona > 0;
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
