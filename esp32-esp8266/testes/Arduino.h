#pragma once
#include <stdint.h>

constexpr int INPUT = 0;
constexpr int OUTPUT = 1;
constexpr int INPUT_PULLUP = 5;
constexpr int LOW = 0;
constexpr int HIGH = 1;

struct SerialSimulado {
    void begin(int) {}
    void printf(const char*, ...) {}
    void println(const char*) {}
};
inline SerialSimulado Serial;
inline uint32_t tempoSimulado = 0;
inline int saidas[40] = {};
inline int niveis[40] = {};  // nível lido em cada entrada simulada

inline void pinMode(int, int) {}
inline void digitalWrite(int pino, int valor) { saidas[pino] = valor; }
inline int digitalRead(int pino) { return niveis[pino]; }
inline uint32_t millis() { return tempoSimulado; }
inline void delay(int ms) { tempoSimulado += ms; }
