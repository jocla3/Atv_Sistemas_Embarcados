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

Em 01/12/2026, a versão com um LED por câmera, sem sensores, compilou no PlatformIO com o core Arduino 2.0.17, sem avisos (792.893 bytes de flash, 60,5%). Falta repetir no core 3.3.12 e gravar na placa.

## Testes na placa

| Teste | Resultado esperado | Registro |
| --- | --- | --- |
| Inicialização | LEDs começam desligados e o serial inicia | A executar e registrar |
| Pessoa na câmera 1, 2 e 3 | Só o LED correspondente acende | A executar e registrar |
| Corredor vazio | LED apaga após 10 s | A executar e registrar |
| Fechar a página de um celular | Só o LED dele deixa de responder | A executar e registrar |
| Fechar o módulo de visão | LEDs apagam ao fim do tempo e a fonte vira `nenhuma` | A executar e registrar |
| Forçar ligada e forçar desligada | Os três LEDs obedecem, com ou sem pessoas | A executar e registrar |
| Voltar ao automático | LEDs voltam a responder às câmeras | A executar e registrar |
| Reiniciar a placa em modo manual | Placa retorna ao automático | A executar e registrar |
| Interromper e retomar o Wi-Fi | Placa reconecta e volta a receber as contagens | A executar e registrar |
| Ligar sem o OLED | Firmware segue e avisa no serial | A executar e registrar |

Para cada execução, anote data, responsável, versão do firmware, leituras observadas e resultado. O grupo informou que executou o código inicial; as evidências detalhadas ainda precisam ser reunidas.
