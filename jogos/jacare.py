import machine
import ssd1306
import time
import random

# --- Configuração de Hardware ---
i2c = machine.I2C(0, scl=machine.Pin(22), sda=machine.Pin(21))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# Botão ligado entre o pino 15 e o GND
btn = machine.Pin(15, machine.Pin.IN, machine.Pin.PULL_UP)

# --- Sprites (Desenhos em Matriz) ---
# Jacaré (14 x 10 pixels) virado para a direita
JACARE = [
    [0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0,0,0,0,1,1,1],
    [0,0,0,0,0,0,0,1,1,1,1,1,1,1],
    [0,0,0,0,0,0,1,1,0,1,1,1,0,1],
    [0,0,0,0,0,1,1,1,1,1,1,1,1,1],
    [0,0,0,1,1,1,1,1,1,1,1,0,0,0],
    [0,1,1,1,1,1,1,1,1,0,0,0,0,0],
    [1,1,1,1,1,1,1,1,0,0,0,0,0,0],
    [0,0,0,1,0,0,1,1,0,0,0,0,0,0],
    [0,0,0,0,0,0,0,0,0,0,0,0,0,0],
]

# Cacto (8 x 12 pixels)
CACTO = [
    [0,0,1,1,0,0,0,0],
    [0,1,1,1,1,0,0,0],
    [0,1,0,1,1,0,0,0],
    [1,1,0,1,1,0,0,0],
    [1,1,0,1,1,0,1,1],
    [1,1,0,1,1,0,1,1],
    [0,1,0,1,1,1,1,1],
    [0,1,1,1,1,0,1,1],
    [0,0,0,1,1,0,0,0],
    [0,0,0,1,1,0,0,0],
    [0,0,0,1,1,0,0,0],
    [0,0,0,1,1,0,0,0],
]

LARGURA_JACARE = len(JACARE[0])
ALTURA_JACARE  = len(JACARE)
LARGURA_CACTO  = len(CACTO[0])
ALTURA_CACTO   = len(CACTO)

def desenhar_sprite(sprite, x, y):
    for linha_idx, linha in enumerate(sprite):
        for col_idx, pixel in enumerate(linha):
            if pixel:
                px = int(x + col_idx)
                py = int(y + linha_idx)
                if 0 <= px < 128 and 0 <= py < 64:
                    oled.pixel(px, py, 1)

def jogar():
    # --- Variáveis do Jacaré ---
    dino_x   = 15
    chao_y   = 56
    dino_y   = chao_y - ALTURA_JACARE
    vel_y    = 0
    gravidade   = 1.0
    forca_pulo  = -8.5
    no_chao  = True

    # --- Variáveis do Cacto e Jogo ---
    cacto_x = 128
    cacto_y = chao_y - ALTURA_CACTO
    velocidade_jogo = 4.0
    score = 0
    game_over = False

    while True:
        oled.fill(0)

        if not game_over:
            # --- Controles e Física do Pulo ---
            if btn.value() == 0 and no_chao:
                vel_y = forca_pulo
                no_chao = False

            dino_y += vel_y
            vel_y += gravidade

            if dino_y >= chao_y - ALTURA_JACARE:
                dino_y = chao_y - ALTURA_JACARE
                vel_y = 0
                no_chao = True

            # --- Movimento do Cacto ---
            cacto_x -= velocidade_jogo
            if cacto_x < -LARGURA_CACTO:
                cacto_x = 128 + random.randint(0, 35)
                score += 1
                if score % 5 == 0 and velocidade_jogo < 9:
                    velocidade_jogo += 0.5

            # --- Detecção de Colisão (margem de 2px para hitbox justo) ---
            jacare_direita = dino_x + LARGURA_JACARE
            jacare_baixo   = dino_y + ALTURA_JACARE
            if (jacare_direita - 2 > cacto_x + 2 and
                dino_x + 2 < cacto_x + LARGURA_CACTO - 2 and
                jacare_baixo - 2 > cacto_y + 2):
                game_over = True

            # --- Desenho na Tela ---
            oled.hline(0, chao_y, 128, 1)  # Linha do chão
            desenhar_sprite(JACARE, dino_x, dino_y)
            desenhar_sprite(CACTO,  cacto_x, cacto_y)
            oled.text("Pts: " + str(score), 65, 2)

        else:
            # --- Tela de Game Over ---
            oled.text("GAME OVER", 28, 18)
            oled.text("Pontos: " + str(score), 28, 32)
            oled.text("Aperte p/ jogar", 4, 48)

            if btn.value() == 0:
                # Espera o usuário SOLTAR o botão (evita reinício/pulo instantâneo)
                while btn.value() == 0:
                    time.sleep(0.02)

                # Reset do estado (sem recursão)
                dino_y   = chao_y - ALTURA_JACARE
                vel_y    = 0
                no_chao  = True
                cacto_x  = 128
                velocidade_jogo = 4.0
                score    = 0
                game_over = False

        oled.show()
        time.sleep(0.03)  # ~33 FPS

# Inicia o jogo
jogar()
