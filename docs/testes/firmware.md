# Testes do firmware

Responsável — João (@jocla3).

## Verificação da lógica em computador

Execute da raiz, com um compilador C++17 instalado:

```sh
c++ -std=c++17 -I esp32-esp8266/testes esp32-esp8266/testes/teste_logica.cpp -o /tmp/teste-iluminacao
/tmp/teste-iluminacao
```

O teste usa o firmware real com chamadas Arduino simuladas. Confere o LED de cada câmera, o tempo para apagar, a queda de uma ou de todas as câmeras, os modos manuais e o retorno ao automático. Não valida eletrônica, compilação para ESP32 ou conectividade.

Em 12/11/2026, o sketch compilou para ESP32 Dev Module com o core Espressif 3.3.12, incluindo Wi-Fi e MQTT. O build com configuração de rede ocupou 915.400 bytes (69% da partição de aplicação).

Em 01/12/2026, a versão com um LED por câmera, sem sensores, compilou no PlatformIO com o core Arduino 2.0.17, sem avisos (792.893 bytes de flash, 60,5%).

Em 03/12/2026, a versão com o sensor infravermelho da porta compilou com o arduino-cli 1.6.0 e o core Espressif 3.3.12 para ESP32 Dev Module, sem avisos (`--warnings all`). Com configuração de rede preenchida, usou 951.004 bytes de flash (72% de 1.310.720) e 49.296 bytes de RAM global (15%). O teste acima passou a cobrir o plano B do sensor, a contagem só com câmera ativa, o filtro de disparos repetidos e o ruído. Falta gravar na placa; até lá, a [simulação no Wokwi](../../esp32-esp8266/simulacao/README.md) substitui as peças.

## Testes na placa

| Teste | Resultado esperado | Registro |
| --- | --- | --- |
| Inicialização | LEDs começam desligados e o serial inicia | A executar e registrar |
| Pessoa na câmera 1, 2 e 3 | Só o LED correspondente acende | A executar e registrar |
| Corredor vazio | LED apaga após 10 s | A executar e registrar |
| Fechar a página de um celular | Só o LED dele deixa de responder | A executar e registrar |
| Fechar o módulo de visão | LEDs apagam ao fim do tempo e a fonte vira `sensor` | A executar e registrar |
| Passar a mão no sensor sem câmera | Os três LEDs acendem por 10 s e `Porta` sobe 1 no serial | A executar e registrar |
| Passar a mão no sensor com câmera | `Porta` sobe 1 e os LEDs seguem só as câmeras | A executar e registrar |
| Manter a mão parada no sensor | Conta uma passagem só | A executar e registrar |
| Forçar ligada e forçar desligada | Os três LEDs obedecem, com ou sem pessoas | A executar e registrar |
| Voltar ao automático | LEDs voltam a responder às câmeras | A executar e registrar |
| Reiniciar a placa em modo manual | Placa retorna ao automático | A executar e registrar |
| Interromper e retomar o Wi-Fi | Placa reconecta e volta a receber as contagens | A executar e registrar |
| Ligar sem o OLED | Firmware segue e avisa no serial | A executar e registrar |

Para cada execução, anote data, responsável, versão do firmware, leituras observadas e resultado. O grupo informou que executou o código inicial; as evidências detalhadas ainda precisam ser reunidas.
