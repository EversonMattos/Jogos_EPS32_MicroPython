# ==========================================
#   INVASÃO ALIEN — ESP32 / MicroPython
#   Mesmo hardware do AVIAO ZEN:
#   CLK=32 | DT=33 | SW=25 | Buzzer=26
#   OLED: SCL=22, SDA=21
# ==========================================
import machine
import time
import ssd1306
import random

# ---------------- HARDWARE ----------------
i2c = machine.SoftI2C(scl=machine.Pin(22), sda=machine.Pin(21))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

enc_clk = machine.Pin(32, machine.Pin.IN, machine.Pin.PULL_UP)
enc_dt  = machine.Pin(33, machine.Pin.IN, machine.Pin.PULL_UP)
enc_sw  = machine.Pin(25, machine.Pin.IN, machine.Pin.PULL_UP)

buzzer = machine.PWM(machine.Pin(26), freq=440, duty=0)

# ---------------- ENCODER ----------------
pos_encoder = 0
ultimo_pos  = 0
sw_flag     = False
ultimo_sw   = 0

quad_table = (
     0, -1, +1,  0,
    +1,  0,  0, -1,
    -1,  0,  0, +1,
     0, +1, -1,  0
)

def ler_ab():
    a = enc_clk.value() & 1
    b = enc_dt.value() & 1
    return (b << 1) | a

prev_ab = ler_ab()

def encoder_isr(pin):
    global pos_encoder, prev_ab
    now = ler_ab()
    idx = ((prev_ab << 2) | now) & 0x0F
    pos_encoder += quad_table[idx]
    prev_ab = now

enc_clk.irq(trigger=machine.Pin.IRQ_RISING | machine.Pin.IRQ_FALLING, handler=encoder_isr)
enc_dt.irq (trigger=machine.Pin.IRQ_RISING | machine.Pin.IRQ_FALLING, handler=encoder_isr)

def sw_isr(pin):
    global sw_flag, ultimo_sw
    agora = time.ticks_ms()
    if time.ticks_diff(agora, ultimo_sw) < 180:
        return
    ultimo_sw = agora
    sw_flag = True

enc_sw.irq(trigger=machine.Pin.IRQ_FALLING, handler=sw_isr)

def consumir_sw():
    global sw_flag
    if sw_flag:
        sw_flag = False
        return True
    return False

# ---------------- SONS ----------------
def beep(freq, dur_ms, duty=400):
    buzzer.freq(freq)
    buzzer.duty(duty)
    time.sleep_ms(dur_ms)
    buzzer.duty(0)

def som_inicio():
    for f in (523, 659, 784, 1047):
        beep(f, 80); time.sleep_ms(20)

def som_tiro():
    beep(1800, 15, duty=200)

def som_alien_morto():
    beep(900, 30); time.sleep_ms(10)
    beep(1300, 30)

def som_hit_player():
    for f in (392, 262, 196):
        beep(f, 60); time.sleep_ms(10)

def som_gameover():
    for f in (523, 440, 349, 262, 196):
        beep(f, 100); time.sleep_ms(20)

def som_vitoria():
    for f in (523, 659, 784, 1047, 1319):
        beep(f, 70); time.sleep_ms(15)

# ---------------- SPRITES ----------------
PLAYER_W, PLAYER_H = 8, 4
PLAYER_Y = 58
PLAYER_SPRITE = [
    [0,0,1,1,1,1,0,0],
    [0,1,1,1,1,1,1,0],
    [1,1,0,1,1,0,1,1],
    [1,1,1,1,1,1,1,1],
]

ALIEN_W, ALIEN_H = 6, 4
ALIEN_SPRITE = [
    [0,1,1,1,1,0],
    [1,0,1,1,0,1],
    [1,1,1,1,1,1],
    [0,1,0,0,1,0],
]

def desenhar_sprite(sprite, x, y):
    for li, linha in enumerate(sprite):
        for ci, px in enumerate(linha):
            if px:
                xx, yy = int(x + ci), int(y + li)
                if 0 <= xx < 128 and 0 <= yy < 64:
                    oled.pixel(xx, yy, 1)

# ---------------- CONFIG DO JOGO ----------------
ALIEN_COLS  = 6
ALIEN_ROWS  = 3
ALIEN_GAP_X = 4
ALIEN_GAP_Y = 4
ALIEN_X0    = 12
ALIEN_Y0    = 12
BULLET_H    = 3
ALIEN_STEP  = 3         # px por "batida"
ALIEN_BASE_MS = 300     # intervalo base entre batidas

def criar_aliens():
    aliens = []
    for r in range(ALIEN_ROWS):
        for c in range(ALIEN_COLS):
            aliens.append({
                "x": ALIEN_X0 + c * (ALIEN_W + ALIEN_GAP_X),
                "y": ALIEN_Y0 + r * (ALIEN_H + ALIEN_GAP_Y),
                "alive": True,
            })
    return aliens

# ---------------- TELA INICIAL ----------------
def tela_inicio():
    oled.fill(0)
    oled.text("INVASAO ALIEN", 8, 8)
    oled.text("Gire p/ mover", 8, 26)
    oled.text("Aperte p/ atirar", 0, 40)
    oled.text("(encoder)", 30, 54)
    oled.show()
    while not consumir_sw():
        time.sleep_ms(50)

# ---------------- JOGO ----------------
def jogar():
    global ultimo_pos
    tela_inicio()
    som_inicio()

    while True:
        # -------- Reset de estado --------
        player_x = 60
        aliens = criar_aliens()
        alien_dir = 1
        player_bullets = []   # [x, y]
        alien_bullets  = []   # [x, y]
        score = 0
        lives = 3
        game_over = False
        vitoria   = False

        ultimo_pos        = pos_encoder
        ultimo_tiro_alien = time.ticks_ms()
        alien_move_timer  = time.ticks_ms()

        # -------- Loop da partida --------
        while True:
            oled.fill(0)

            # ===== Telas de fim =====
            if game_over:
                oled.text("GAME OVER", 28, 18)
                oled.text("Pontos: " + str(score), 28, 34)
                oled.text("Aperte p/ jogar", 4, 50)
                if consumir_sw():
                    break          # volta ao laço externo (novo jogo)
                oled.show()
                time.sleep_ms(50)
                continue

            if vitoria:
                oled.text("VOCE VENCEU!", 15, 18)
                oled.text("Pontos: " + str(score), 28, 34)
                oled.text("Aperte p/ jogar", 4, 50)
                if consumir_sw():
                    break
                oled.show()
                time.sleep_ms(50)
                continue

            # ===== Controle pelo encoder =====
            delta = pos_encoder - ultimo_pos
            detentes = int(delta / 4)
            if detentes != 0:
                player_x += detentes * 4
                ultimo_pos += detentes * 4
            if abs(pos_encoder - ultimo_pos) > 40:
                ultimo_pos = pos_encoder
            if player_x < 0:                player_x = 0
            if player_x > 128 - PLAYER_W:   player_x = 128 - PLAYER_W

            # ===== Tiro (botão) =====
            if consumir_sw() and len(player_bullets) < 3:
                player_bullets.append([player_x + PLAYER_W // 2, PLAYER_Y - BULLET_H - 1])
                som_tiro()

            # ===== Formação dos aliens =====
            agora = time.ticks_ms()
            vivos = sum(1 for a in aliens if a["alive"])

            # acelera conforme morrem
            speed_factor = 1 + ((ALIEN_ROWS * ALIEN_COLS) - vivos) * 0.20
            interval = max(70, int(ALIEN_BASE_MS / speed_factor))

            if time.ticks_diff(agora, alien_move_timer) > interval:
                alien_move_timer = agora
                hit_edge = False
                for a in aliens:
                    if not a["alive"]:
                        continue
                    if alien_dir > 0 and a["x"] + ALIEN_W + ALIEN_STEP > 127:
                        hit_edge = True; break
                    if alien_dir < 0 and a["x"] - ALIEN_STEP < 0:
                        hit_edge = True; break

                if hit_edge:
                    alien_dir = -alien_dir
                    for a in aliens:
                        if a["alive"]:
                            a["y"] += ALIEN_STEP
                            if a["y"] + ALIEN_H >= PLAYER_Y:
                                game_over = True
                else:
                    for a in aliens:
                        if a["alive"]:
                            a["x"] += alien_dir * ALIEN_STEP

            # ===== Aliens atiram =====
            if time.ticks_diff(agora, ultimo_tiro_alien) > 800:
                ultimo_tiro_alien = agora
                candidatos = [a for a in aliens if a["alive"]]
                if candidatos:
                    alvo = random.choice(candidatos)
                    alien_bullets.append([alvo["x"] + ALIEN_W // 2,
                                          alvo["y"] + ALIEN_H])

            # ===== Atualiza tiros do jogador =====
            restantes = []
            for bx, by in player_bullets:
                by -= 3
                if by < -BULLET_H:
                    continue
                acertou = False
                for a in aliens:
                    if not a["alive"]:
                        continue
                    if (bx >= a["x"] and bx < a["x"] + ALIEN_W and
                        by < a["y"] + ALIEN_H and by + BULLET_H > a["y"]):
                        a["alive"] = False
                        score += 10
                        acertou = True
                        som_alien_morto()
                        break
                if not acertou:
                    restantes.append([bx, by])
            player_bullets = restantes

            # ===== Atualiza tiros dos aliens =====
            restantes_ab = []
            for bx, by in alien_bullets:
                by += 2
                if by > 64:
                    continue
                if (bx >= player_x and bx < player_x + PLAYER_W and
                    by + 2 >= PLAYER_Y and by < PLAYER_Y + PLAYER_H):
                    lives -= 1
                    som_hit_player()
                    if lives <= 0:
                        game_over = True
                        som_gameover()
                        consumir_sw()   # descarta cliques feitos durante a partida
                    continue
                restantes_ab.append([bx, by])
            alien_bullets = restantes_ab

            # ===== Vitória =====
            if not any(a["alive"] for a in aliens):
                vitoria = True
                som_vitoria()
                consumir_sw()   # descarta cliques feitos durante a partida

            # ===== Desenho =====
            for a in aliens:
                if a["alive"]:
                    desenhar_sprite(ALIEN_SPRITE, a["x"], a["y"])

            desenhar_sprite(PLAYER_SPRITE, player_x, PLAYER_Y)

            for bx, by in player_bullets:
                oled.fill_rect(int(bx), int(by), 1, BULLET_H, 1)
            for bx, by in alien_bullets:
                oled.fill_rect(int(bx), int(by), 1, 2, 1)

            # HUD
            oled.text(str(score), 0, 0)
            oled.text("x" + str(lives), 112, 0)

            oled.show()
            time.sleep_ms(15)

# Inicia
jogar()
