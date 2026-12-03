# Iluminação Inteligente com Análise de Fluxo de Pessoas

Projeto do Grupo 3 de Sistemas Embarcados da CESAR School. Até três celulares funcionam como câmeras de corredores de um mercado. Uma IA no computador conta as pessoas, e o painel mostra por qual corredor passa mais gente. O ESP32 tem um LED por corredor e acende o LED quando a câmera daquele corredor vê alguém. Um sensor infravermelho na porta da loja conta as entradas e serve de plano B: sem câmera ativa, cada passagem pela porta acende os três LEDs.

| Integrante | GitHub | Responsabilidade |
| --- | --- | --- |
| João Cláudio Cavalcanti Beltrão Filho | [jocla3](https://github.com/jocla3) | Firmware do ESP32, integração geral e representação |
| Raul Vila Nova | [raulvnc](https://github.com/raulvnc) | Broker MQTT, back-end e comunicação |
| Caio Sena | [Caiosenas2101](https://github.com/Caiosenas2101) | Interface do painel, idealização do uso das câmeras, integração dos celulares e detecção de pessoas |
| Rafael Fernandes | [rafaelcf29](https://github.com/rafaelcf29) | Circuito, testes de hardware, protótipo inicial da interface, documentação e apresentação |

## Executar

1. Monte o circuito do [esquemático](schematics/README.md).
2. Com o Docker aberto, execute `visao/iniciar.ps1` (Windows) ou `visao/iniciar.sh`. Use `-ComPlaca` no Windows quando o ESP32 for participar. Veja o [guia do módulo de visão](visao/README.md).
3. Configure o Wi-Fi e o endereço do broker no [firmware](esp32-esp8266/README.md). Grave o sketch no ESP32 e conecte a placa à mesma rede do computador.
4. Abra [o painel](http://localhost:1880/painel/) no computador que executa o Docker. Na aba Câmeras, clique em **Ligar todas** e leia cada QR code com um celular na mesma rede.
5. Quando o ESP32 ficar online, ande em frente às câmeras, observe os LEDs e teste os três modos na aba Iluminação.
6. Passe a mão em frente ao sensor da porta. O card **Entradas pela porta**, na aba Fluxo, e o contador `Porta` do monitor serial sobem a cada passagem. Com as câmeras desligadas, a passagem acende os três LEDs.

O broker usa a porta 1883 e aceita conexões anônimas para a bancada. Use uma rede local confiável. O painel e o editor do Node-RED ficam disponíveis no computador que executa o Docker.

## Demonstração sem a placa

O [roteiro de demonstração](applications/README.md#demonstração-sem-o-esp32) mostra como repetir o fluxo com um cliente MQTT de teste, inclusive se o Colima apresentar problemas de acesso ao painel.

## Privacidade e LGPD

- **Processamento local.** A imagem vai do celular ao computador do grupo por HTTPS, na rede local. O aplicativo IP Webcam, alternativa opcional, transmite sem criptografia.
- **Sem gravação.** Os quadros ficam na memória até serem processados e são descartados. O vídeo do painel só abre no próprio computador.
- **Sem identificação.** Não há reconhecimento facial. Os números do rastreamento são temporários, valem dentro de uma câmera e não são gravados.
- **Só agregados.** Pelo MQTT passam contagens e uma grade numérica. O histórico guarda médias por minuto durante 24 horas.
- **Transparência.** Avise as pessoas antes de filmar. Numa loja real, haveria aviso visível de monitoramento.

O módulo usa a biblioteca Ultralytics, com licença AGPL-3.0.

## Documentação

- [Arquitetura](docs/ARQUITETURA.md) e [contrato MQTT](docs/PROTOCOLO_MQTT.md)
- [Serviços](applications/README.md), [firmware](esp32-esp8266/README.md) e [painel](applications/frontend/README.md) e [módulo de visão](visao/README.md)
- Roteiros de testes de [hardware](docs/testes/hardware.md), [firmware](docs/testes/firmware.md), [MQTT](docs/testes/mqtt.md), [visão](docs/testes/visao.md) e [interface](docs/testes/interface.md)
- [Contribuições do checkpoint](docs/CONTRIBUICOES.md) e [relatório](docs/Relatorio_CheckPoint_Grupo_3.docx)
