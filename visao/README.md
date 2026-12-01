# Módulo de visão

Responsável — Caio Sena (@Caiosenas2101).

Transforma até três celulares em câmeras de corredor. O YOLO detecta as pessoas, o ByteTrack acompanha cada uma e o módulo publica as contagens no MQTT.

## Executar no Windows

Com o Docker Desktop aberto e o Python 3.12 instalado:

```powershell
powershell -ExecutionPolicy Bypass -File visao\iniciar.ps1
```

Na primeira vez, o script baixa cerca de 1,2 GB de dependências e o modelo `yolo26n.pt`. Faça isso antes de ir para um lugar sem internet. Opções: `-Simular` (pessoas fictícias), `-ComPlaca` (abre o broker para o ESP32) e `-Ip` (quando o QR code mostrar o endereço errado).

No Linux ou no macOS, use `bash visao/iniciar.sh`. Ele abre o broker na rede local; defina `GRUPO3_MQTT_BIND=127.0.0.1` para usar sem a placa.

## Conectar os celulares

1. Deixe o computador e os celulares **na mesma rede**.
2. No painel, abra **Câmeras** e clique em **Ligar todas**. Cada cartão mostra um QR code.
3. Leia um QR code com cada celular. O navegador avisa que o certificado é local: toque em **Avançado** e continue.
4. Toque em **Transmitir** e permita a câmera. Deixe a página aberta.

Cada QR code vale até a câmera ser desligada. Edite o nome do corredor no próprio cartão.

**Se o celular não abrir a página:**

- **Firewall.** O Windows pode bloquear a porta 8443. Como administrador, libere só para a rede local:
  `New-NetFirewallRule -DisplayName "Grupo 3 cameras" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8443 -RemoteAddress LocalSubnet`
  Para desfazer: `Remove-NetFirewallRule -DisplayName "Grupo 3 cameras"`.
- **Rede isolada.** Redes de faculdade costumam impedir a comunicação entre aparelhos. Use um roteador próprio ou o ponto de acesso de um celular, em 2,4 GHz por causa do ESP32.
- **IP errado.** Com VPN ligada, passe o IP do Wi-Fi em `-Ip`.

## Outras fontes

- **IP Webcam (Android).** Em 640×480, toque em *Iniciar servidor* e informe `http://IP-DO-CELULAR:8080/video`. A transmissão não é criptografada.
- **Webcam, DroidCam ou Câmera de Continuidade.** Escolha *Webcam* e informe o número (0, 1, 2).
- **Vídeo gravado.** `python main.py --fonte loja.mp4`. Repita `--fonte` para até três câmeras.

## Zonas e linha da porta

Por padrão, cada câmera cobre uma zona inteira. Para dividir o quadro ou contar entradas e saídas, rode `python calibrar_zonas.py --camera 1` (com `--fonte` para webcam ou arquivo). O ajuste fica em `config.local.yaml`, fora do repositório. Na linha da porta, olhando do primeiro ponto para o segundo, passar da esquerda para a direita conta como entrada.

## Como a contagem funciona

- **Passagem** é uma pessoa acompanhada por pelo menos 1 segundo. Quem passa em dois corredores conta uma vez em cada um.
- A posição é o centro da borda de baixo da caixa, onde a pessoa pisa.
- Quem sai da imagem e volta conta de novo. Quem atravessa muito rápido pode não ser contado.

Posicione o celular fixo, alto e inclinado cerca de 45°, com o corpo inteiro das pessoas visível. Miniaturas podem não ser reconhecidas como pessoas.

## Testes

```sh
pip install -r requirements.txt
pytest tests
```

Não usam câmera nem modelo. O roteiro de bancada está em [visao.md](../docs/testes/visao.md).
