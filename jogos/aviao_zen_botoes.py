# ==========================================
#   AVIAO ZEN — Jogo para ESP32 + OLED
#   MicroPython / Thonny
#   UP = GPIO 32   |   DOWN = GPIO 33
#   Buzzer = GPIO 26
#   Display: SCL=22, SDA=21
# ==========================================
import machine
import time
import ssd1306
import random

# ---------------- HARDWARE ----------------
i2c = machine.SoftI2C(scl=machine.Pin(22), sda=machine.Pin(21))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

btn_up   = machine.Pin(32, machine.Pin.IN, machine.Pin.PULL_UP)
btn_down = machine.Pin(33, machine.Pin.IN, machine.Pin.PULL_UP)

buzzer = machine.PWM(machine.Pin(26), freq=440, duty=0)

# ---------------- SONS ----------------
def beep(freq, dur_ms, duty=400):
    buzzer.freq(freq)
    buzzer.duty(duty)
    time.sleep_ms(dur_ms)
    buzzer.duty(0)

def som_inicio():
    for f in (523, 659, 784, 1047):
        beep(f, 80)
        time.sleep_ms(20)

def som_ponto():
    beep(1500, 40)

def som_gameover():
    for f in (784, 659, 523, 392, 262):
        beep(f, 100)
        time.sleep_ms(15)

NOTAS_FUNDO = [523, 587, 659, 523, 587, 659, 784, 659]

# ---------------- SPRITE NOVO ----------------
# Avião caça 16x8, bico apontando para a DIREITA (col 15, linha 5)
AVIAO = [
    # 0         1
    # 0123456789012345
    [0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0],  # 0: ponta da cauda
    [0,0,1,1,1,1,0,0,0,0,0,0,0,0,0,0],  # 1: cauda
    [0,0,1,1,1,1,0,0,0,0,0,0,1,1,0,0],  # 2: cauda + cockpit
    [0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0],  # 3: corpo + cockpit base
    [0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0],  # 4: corpo
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],  # 5: corpo + BICO (ponta direita)
    [0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0],  # 6: corpo inferior
    [0,0,0,0,1,1,1,1,1,1,1,1,1,0,0,0],  # 7: barriga
]
LARG_AVIAO = len(AVIAO[0])   # 16
ALT_AVIAO  = len(AVIAO)      # 8

def desenhar_sprite(sprite, x, y):
    for li, linha in enumerate(sprite):
        for ci, px in enumerate(linha):
            if px:
                xx, yy = int(x + ci), int(y + li)
                if 0 <= xx < 128 and 0 <= yy < 64:
                    oled.pixel(xx, yy, 1)

# ---------------- TELA INICIAL ----------------
def tela_inicio():
    oled.fill(0)
    oled.text("AVIAO ZEN", 30, 8)
    oled.text("UP  = sobe", 12, 26)
    oled.text("DOWN= desce", 12, 38)
    oled.text("Aperte UP", 20, 52)
    oled.show()
    while btn_up.value() == 1:
        time.sleep(0.05)
    while btn_up.value() == 0:
        time.sleep(0.02)

# ---------------- JOGO ----------------
def jogar():
    aviao_x = 15
    aviao_y = 28              # com 8 de altura, centro em 32
    vel_aviao = 3

    obstaculos = []
    larg_obs = 10
    espaco_vao = 24
    velocidade = 3
    spawn_dist = 70

    score = 0
    game_over = False

    idx_fundo = 0
    ultima_nota = time.ticks_ms()

    tela_inicio()
    som_inicio()

    while True:
        oled.fill(0)

        if not game_over:
            # ---------- Movimento do avião ----------
            if btn_up.value() == 0:
                aviao_y -= vel_aviao
            if btn_down.value() == 0:
                aviao_y += vel_aviao
            if aviao_y < 0:
                aviao_y = 0
            if aviao_y > 64 - ALT_AVIAO:
                aviao_y = 64 - ALT_AVIAO

            # ---------- Spawn de obstáculos ----------
            if not obstaculos or obstaculos[-1][0] < 128 - spawn_dist:
                g_top = random.randint(4, 64 - espaco_vao - 4)
                obstaculos.append([128, g_top, g_top + espaco_vao, False])

            # ---------- Move obstáculos ----------
            for obs in obstaculos:
                obs[0] -= velocidade
            obstaculos = [o for o in obstaculos if o[0] > -larg_obs]

            # ---------- Colisão e pontuação ----------
            a_dir = aviao_x + LARG_AVIAO
            a_bx  = aviao_x
            a_top = aviao_y
            a_bot = aviao_y + ALT_AVIAO

            for obs in obstaculos:
                ox, g_top, g_bot = obs[0], obs[1], obs[2]
                ox_dir = ox + larg_obs

                if a_dir > ox and a_bx < ox_dir:
                    if a_top < g_top or a_bot > g_bot:
                        game_over = True
                        som_gameover()
                        break

                if not obs[3] and a_bx > ox_dir:
                    obs[3] = True
                    score += 1
                    som_ponto()
                    if score % 5 == 0 and velocidade < 6:
                        velocidade += 1

            # ---------- Desenha obstáculos ----------
            for obs in obstaculos:
                ox, g_top, g_bot = obs[0], obs[1], obs[2]
                if ox < 128 and ox + larg_obs > 0:
                    for y in range(0, g_top):
                        for x in range(ox, ox + larg_obs):
                            if 0 <= x < 128:
                                oled.pixel(x, y, 1)
                    for y in range(g_bot, 64):
                        for x in range(ox, ox + larg_obs):
                            if 0 <= x < 128:
                                oled.pixel(x, y, 1)

            # ---------- Avião e pontuação ----------
            desenhar_sprite(AVIAO, aviao_x, aviao_y)
            oled.text("Pts: " + str(score), 0, 0)

            # ---------- Música de fundo ----------
            agora = time.ticks_ms()
            if time.ticks_diff(agora, ultima_nota) > 500:
                beep(NOTAS_FUNDO[idx_fundo], 40, duty=180)
                idx_fundo = (idx_fundo + 1) % len(NOTAS_FUNDO)
                ultima_nota = agora

        else:
            # ---------- Tela de Game Over ----------
            oled.text("GAME OVER", 28, 15)
            oled.text("Pontos: " + str(score), 28, 30)
            oled.text("Aperte UP", 20, 48)

            if btn_up.value() == 0:
                while btn_up.value() == 0:
                    time.sleep(0.02)
                aviao_y = 28
                obstaculos = []
                score = 0
                velocidade = 3
                game_over = False
                idx_fundo = 0
                som_inicio()

        oled.show()
        time.sleep_ms(30)

# Inicia o jogo
jogar()
