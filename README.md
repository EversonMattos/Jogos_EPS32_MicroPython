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

## Ligações

**Display (todos os jogos):** SCL no GPIO 22, SDA no GPIO 21, VCC em 3,3 V e GND no GND.

| Jogo | Controle | Buzzer |
|---|---|---|
| `jacare.py` | Botão: GPIO 15 | — |
| `jacare_com_musica.py` | Botão: GPIO 25 | GPIO 18 |
| `aviao_zen_botoes.py` | Sobe: GPIO 32, desce: GPIO 33 | GPIO 26 |
| `aviao_zen_encoder.py` | CLK: GPIO 32, DT: GPIO 33, SW: GPIO 25 | GPIO 26 |
| `brick_breaker.py` | CLK: GPIO 32, DT: GPIO 33, SW: GPIO 25 | GPIO 26 |
| `invasao_alien.py` | CLK: GPIO 32, DT: GPIO 33, SW: GPIO 25 | GPIO 26 |

Os botões ligam o pino ao GND; o código já ativa o pull-up interno. Alimente o encoder com 3,3 V, não com 5 V.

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
jogos/     um arquivo por jogo
lib/       driver do display SSD1306
imagens/   telas usadas neste README
```

## Autor

Everson Mattos

O driver `lib/ssd1306.py` vem do projeto [micropython-lib](https://github.com/micropython/micropython-lib) (licença MIT).
