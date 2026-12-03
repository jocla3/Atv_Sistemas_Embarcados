#pragma once
#include "controle.h"

struct Comando {
  Modo modo;
  char id[33];
};

struct Estado {
  Modo modo;
  bool zonas[NUM_ZONAS];
  int pessoas;
  Fonte fonte;
  uint32_t porta;  // passagens pela porta desde que a placa ligou
  char confirmacao[33];
};

void iniciarRede();
bool receberComando(Comando &comando);
bool receberFluxo(Ocupacao &ocupacao, bool &cameraOnline, int &tempoApagarS);
void registrarEstado(const Estado &estado, const char *confirmacao);
bool wifiConectado();
bool mqttConectado();
const char *nomeModo(Modo modo);
