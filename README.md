# Jogos clássicos para ESP32 em MicroPython

Jogos no estilo dos clássicos, escritos em MicroPython para o ESP32 com display OLED de 128 × 64 pixels. Cada jogo é um único arquivo, e todos usam o mesmo driver de display.

| Jacaré | Avião Zen |
|:---:|:---:|
| ![Jacaré](imagens/jacare.png) | ![Avião Zen](imagens/aviao_zen.png) |
| **Brick Breaker** | **Invasão Alien** |
| ![Brick Breaker](imagens/brick_breaker.png) | ![Invasão Alien](imagens/invasao_alien.png) |

*Telas geradas por simulação, com o mesmo código dos jogos.*

## Jogos

| Arquivo | Como se joga | Controle | Som |
|---|---|---|:---:|
| [`jacare.py`](jogos/jacare.py) | Pule os cactos, no estilo do jogo do dinossauro do Chrome | 1 botão | não |
| [`jacare_com_musica.py`](jogos/jacare_com_musica.py) | O mesmo jogo, com melodia e efeitos sonoros | 1 botão | sim |
| [`aviao_zen_botoes.py`](jogos/aviao_zen_botoes.py) | Passe pelos vãos dos obstáculos, no estilo Flappy Bird | 2 botões | sim |
| [`aviao_zen_encoder.py`](jogos/aviao_zen_encoder.py) | O mesmo jogo, controlado por encoder | Encoder | sim |
| [`brick_breaker.py`](jogos/brick_breaker.py) | Quebre todos os tijolos com a bola, no estilo Breakout | Encoder | sim |
| [`invasao_alien.py`](jogos/invasao_alien.py) | Destrua os alienígenas antes que desçam, no estilo Space Invaders | Encoder | sim |

## Material

- Placa ESP32 clássica (por exemplo, ESP32-WROOM DevKit). Outros modelos, como o C3 e o S3, podem exigir outros pinos.
- Display OLED SSD1306, 128 × 64, I2C, endereço `0x3C`
- Buzzer passivo
- Encoder rotativo com botão (HY40 ou similar) ou botões simples, conforme o jogo

## Circuitos

Escolha o circuito pelo jogo:

| Jogo | Circuito |
|---|---|
| `aviao_zen_encoder.py`, `brick_breaker.py`, `invasao_alien.py` | [Encoder](#circuito-com-encoder) |
| `aviao_zen_botoes.py` | [Dois botões](#circuito-com-dois-botões) |
| `jacare.py` | [Um botão](#circuito-com-um-botão) |
| `jacare_com_musica.py` | [Um botão e buzzer](#circuito-com-um-botão-e-buzzer) |

Antes de montar:

- **Siga o nome impresso ao lado do pino, não a posição.** Os desenhos usam a placa de 38 pinos; na de 30 pinos a ordem muda. O GPIO 32, por exemplo, pode aparecer como `32`, `D32` ou `IO32`.
- **Confira a ordem dos pinos no seu display.** Muitos módulos trazem GND antes de VCC.
- **Use 3,3 V no display e no encoder, não 5 V.** Os GPIOs do ESP32 não toleram 5 V.
- **Todos os GND são interligados.** Qualquer pino GND da placa serve.
- **Os botões não precisam de resistor.** O código ativa o pull-up interno do ESP32.
- **O buzzer do desenho é piezoelétrico passivo.** Um buzzer magnético, de baixa impedância, pode exigir mais corrente do que o GPIO fornece: use um transistor ou um módulo com driver.

### Circuito com encoder

![Esquemático do circuito com encoder](esquematicos/circuito_encoder.svg)

| Componente | Pino | ESP32 |
|---|---|---|
| Display OLED | VCC | 3V3 |
| | GND | GND |
| | SCL | GPIO 22 |
| | SDA | GPIO 21 |
| Encoder | + | 3V3 |
| | GND | GND |
| | CLK | GPIO 32 |
| | DT | GPIO 33 |
| | SW | GPIO 25 |
| Buzzer | + | GPIO 26 |
| | − | GND |

### Circuito com dois botões

![Esquemático do circuito com dois botões](esquematicos/circuito_dois_botoes.svg)

| Componente | Pino | ESP32 |
|---|---|---|
| Display OLED | VCC, GND, SCL, SDA | 3V3, GND, GPIO 22, GPIO 21 |
| Botão SOBE | um lado / outro lado | GPIO 32 / GND |
| Botão DESCE | um lado / outro lado | GPIO 33 / GND |
| Buzzer | + / − | GPIO 26 / GND |

### Circuito com um botão

![Esquemático do circuito com um botão](esquematicos/circuito_um_botao.svg)

| Componente | Pino | ESP32 |
|---|---|---|
| Display OLED | VCC, GND, SCL, SDA | 3V3, GND, GPIO 22, GPIO 21 |
| Botão PULO | um lado / outro lado | GPIO 15 / GND |

### Circuito com um botão e buzzer

![Esquemático do circuito com um botão e buzzer](esquematicos/circuito_um_botao_buzzer.svg)

| Componente | Pino | ESP32 |
|---|---|---|
| Display OLED | VCC, GND, SCL, SDA | 3V3, GND, GPIO 22, GPIO 21 |
| Botão PULO | um lado / outro lado | GPIO 25 / GND |
| Buzzer | + / − | GPIO 18 / GND |

### Um só circuito para quase todos os jogos

O circuito com encoder também serve para os dois jogos do jacaré, usando o botão do encoder para pular. Basta trocar os pinos no código:

- `jacare_com_musica.py`: `BUZZER_PIN = 26`
- `jacare.py`: `btn = machine.Pin(25, machine.Pin.IN, machine.Pin.PULL_UP)`

## Como usar

### Pelo Thonny

1. Grave o [firmware MicroPython para ESP32](https://micropython.org/download/ESP32_GENERIC/) na placa.
2. Abra `lib/ssd1306.py` e salve-o na placa com o nome `ssd1306.py`.
3. Abra um jogo da pasta `jogos/` e clique em **Executar**.
4. Para o jogo iniciar ao ligar a placa, salve-o nela com o nome `main.py`.

### Pelo terminal

```bash
pip install mpremote
mpremote cp lib/ssd1306.py :ssd1306.py
mpremote run jogos/brick_breaker.py          # testa sem gravar
mpremote cp jogos/brick_breaker.py :main.py  # inicia ao ligar a placa
```

## Problemas comuns

- **`ImportError: no module named 'ssd1306'`**: o driver ainda não foi salvo na placa.
- **`OSError` ao iniciar o display**: confira SDA, SCL e alimentação. Se o endereço do módulo for `0x3D`, use `ssd1306.SSD1306_I2C(128, 64, i2c, addr=0x3D)`.
- **Encoder com sentido invertido**: troque os fios CLK e DT.

## Estrutura

```
jogos/          um arquivo por jogo
lib/            driver do display SSD1306
esquematicos/   circuitos de ligação (SVG)
imagens/        telas usadas neste README
```

## Autor

Everson Mattos

O driver `lib/ssd1306.py` vem do projeto [micropython-lib](https://github.com/micropython/micropython-lib) (licença MIT).
