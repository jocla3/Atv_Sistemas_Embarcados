#undef NDEBUG
#include <cassert>
#include <iostream>
#include "../iluminacao/iluminacao.ino"

// Executa o laço principal até completar o tempo pedido.
void avancar(uint32_t ms) {
    const uint32_t fim = tempoSimulado + ms;
    while (tempoSimulado < fim) loop();
}

void receberOcupacao(int um, int dois, int tres, int total) {
    ocupacaoAtual = {{um, dois, tres}, total, tempoSimulado, true};
    cameraOnline = true;
}

// Mantém a câmera publicando, como o módulo de visão faz a cada 500 ms.
void avancarComCamera(uint32_t ms, int um, int dois, int tres, int total) {
    for (uint32_t passado = 0; passado < ms; passado += 500) {
        receberOcupacao(um, dois, tres, total);
        avancar(500);
    }
}

void verificarLeds(int um, int dois, int tres) {
    assert(saidas[25] == um);
    assert(saidas[26] == dois);
    assert(saidas[27] == tres);
}

// Simula uma passagem: a saída do sensor cai, a task espera 20 ms, confirma e a saída volta.
void passarNaPorta() {
    niveis[PINO_SENSOR_PORTA] = LOW;
    avancar(ESPERA_CONFIRMAR_DISPARO);
    confirmarDisparo(millis());
    niveis[PINO_SENSOR_PORTA] = HIGH;
    avancar(10);  // o laço principal consome o disparo
}

void limpar() {
    modoAtual = Modo::Automatico;
    tempoApagarAtual = TEMPO_APAGAR_PADRAO;
    ocupacaoAtual.valida = false;
    cameraOnline = false;
    avancar(13000);
    verificarLeds(LOW, LOW, LOW);
}

void testarCadaCameraAcendeSeuLed() {
    limpar();
    avancarComCamera(1000, 0, 0, 0, 0);
    verificarLeds(LOW, LOW, LOW);
    avancarComCamera(500, 1, 0, 0, 1);
    verificarLeds(HIGH, LOW, LOW);
    limpar();
    avancarComCamera(500, 0, 2, 0, 2);
    verificarLeds(LOW, HIGH, LOW);
    limpar();
    avancarComCamera(500, 0, 0, 1, 1);
    verificarLeds(LOW, LOW, HIGH);
    avancarComCamera(500, 1, 1, 1, 3);
    verificarLeds(HIGH, HIGH, HIGH);
    assert(pessoas == 3);
}

void testarTempoParaApagar() {
    limpar();
    tempoApagarAtual = 4;
    avancarComCamera(1000, 0, 1, 0, 1);
    avancarComCamera(3500, 0, 0, 0, 0);
    verificarLeds(LOW, HIGH, LOW);
    avancarComCamera(1000, 0, 0, 0, 0);
    verificarLeds(LOW, LOW, LOW);
}

void testarPessoaRenovaOTempo() {
    limpar();
    tempoApagarAtual = 2;
    avancarComCamera(10000, 1, 0, 0, 1);
    verificarLeds(HIGH, LOW, LOW);
}

void testarCameraParada() {
    limpar();
    tempoApagarAtual = 2;
    avancarComCamera(1000, 1, 0, 0, 1);
    assert(fonteAtual == Fonte::Camera);
    avancar(4000);
    assert(fonteAtual == Fonte::Camera);
    avancar(1500);  // mais de 5 s sem dados
    assert(fonteAtual == Fonte::Sensor && pessoas == 0);
    avancar(2500);
    verificarLeds(LOW, LOW, LOW);
    avancarComCamera(500, 0, 0, 1, 1);  // a câmera volta
    assert(fonteAtual == Fonte::Camera);
    verificarLeds(LOW, LOW, HIGH);
    cameraOnline = false;  // status offline vale na hora, sem esperar 5 s
    avancar(300);
    assert(fonteAtual == Fonte::Sensor);
}

void testarUmaCameraCai() {
    limpar();
    tempoApagarAtual = 2;
    avancarComCamera(1000, 1, 1, 0, 2);
    avancarComCamera(3000, SEM_CAMERA, 1, 0, 1);
    verificarLeds(LOW, HIGH, LOW);
}

void testarModosManuais() {
    limpar();
    modoAtual = Modo::Ligada;
    avancar(500);
    verificarLeds(HIGH, HIGH, HIGH);
    modoAtual = Modo::Desligada;
    avancarComCamera(500, 3, 3, 3, 9);
    verificarLeds(LOW, LOW, LOW);
    modoAtual = Modo::Automatico;
    avancarComCamera(500, 0, 3, 0, 3);
    assert(saidas[26] == HIGH);
}

void testarViradaDoRelogio() {
    // millis() volta a zero depois de 49 dias.
    const Ocupacao antes = {{1, 0, 0}, 1, 0xFFFFFF00u, true};
    assert(escolherFonte(100, antes, true) == Fonte::Camera);
    assert(escolherFonte(6000, antes, true) == Fonte::Sensor);

    // A presença expirada não pode "renascer" quando o contador dá a volta.
    Presenca p{};
    assert(zonaOcupada(p, true, 1000, 2));
    assert(!zonaOcupada(p, false, 4000, 2));
    assert(!zonaOcupada(p, false, 1500, 2));
}

void testarPlanoBSensorAcendeTodos() {
    limpar();
    tempoApagarAtual = 3;
    const uint32_t antes = passagensPorta;
    passarNaPorta();
    assert(fonteAtual == Fonte::Sensor);
    assert(passagensPorta == antes + 1);
    verificarLeds(HIGH, HIGH, HIGH);
    avancar(2500);
    verificarLeds(HIGH, HIGH, HIGH);
    avancar(600);
    verificarLeds(LOW, LOW, LOW);
}

void testarComCameraSensorSoConta() {
    limpar();
    avancarComCamera(500, 0, 0, 0, 0);
    const uint32_t antes = passagensPorta;
    receberOcupacao(0, 0, 0, 0);
    passarNaPorta();
    assert(fonteAtual == Fonte::Camera);
    assert(passagensPorta == antes + 1);
    verificarLeds(LOW, LOW, LOW);
}

void testarFiltroDeDisparos() {
    limpar();
    const uint32_t antes = passagensPorta;
    passarNaPorta();
    avancar(100);
    passarNaPorta();  // menos de 500 ms depois: mesma passagem
    assert(passagensPorta == antes + 1);
    avancar(600);
    passarNaPorta();
    assert(passagensPorta == antes + 2);

    // Ruído: a saída já voltou ao nível alto quando a task confere.
    niveis[PINO_SENSOR_PORTA] = HIGH;
    avancar(600);
    confirmarDisparo(millis());
    avancar(10);
    assert(passagensPorta == antes + 2);

    FiltroDisparo f{};
    assert(aceitarDisparo(f, 1000));
    assert(!aceitarDisparo(f, 1499));
    assert(aceitarDisparo(f, 1500));
    FiltroDisparo virada{0xFFFFFF00u, true};  // millis() dando a volta
    assert(!aceitarDisparo(virada, 100));
    assert(aceitarDisparo(virada, 300));
}

void testarSensorRespeitaModoManual() {
    limpar();
    modoAtual = Modo::Desligada;
    const uint32_t antes = passagensPorta;
    passarNaPorta();
    assert(passagensPorta == antes + 1);
    verificarLeds(LOW, LOW, LOW);
    modoAtual = Modo::Automatico;
}

int main() {
    niveis[PINO_SENSOR_PORTA] = HIGH;  // sem obstáculo, a saída fica alta
    setup();
    verificarLeds(LOW, LOW, LOW);
    testarCadaCameraAcendeSeuLed();
    testarTempoParaApagar();
    testarPessoaRenovaOTempo();
    testarCameraParada();
    testarUmaCameraCai();
    testarModosManuais();
    testarViradaDoRelogio();
    testarPlanoBSensorAcendeTodos();
    testarComCameraSensorSoConta();
    testarFiltroDeDisparos();
    testarSensorRespeitaModoManual();
    std::cout << "LED por câmera, tempo para apagar, queda de câmera, modos, plano B do sensor e filtro de disparos verificados.\n";
}
