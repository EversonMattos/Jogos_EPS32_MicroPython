# ==========================================
#   BRICK BREAKER — ESP32 / MicroPython
#   Mesmo hardware do AVIAO ZEN:
#   CLK=32 | DT=33 | SW=25 | Buzzer=26
#   OLED: SCL=22, SDA=21
# ==========================================
import machine
import time
import ssd1306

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
    if time.ticks_diff(agora, ultimo_sw) < 200:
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

def som_brick():
    beep(1200, 20)

def som_paddle():
    beep(700, 20)

def som_perdeu():
    for f in (392, 262, 196):
        beep(f, 80); time.sleep_ms(10)

def som_vitoria():
    for f in (523, 659, 784, 1047, 1319, 1568):
        beep(f, 70); time.sleep_ms(15)

# ---------------- CONSTANTES ----------------
PADDLE_W  = 22
PADDLE_H  = 3
PADDLE_Y  = 58
BALL_SZ   = 2
BRICK_W   = 10
BRICK_H   = 5
BRICK_COLS = 10
BRICK_ROWS = 4
BRICK_GAP_X = 12
BRICK_GAP_Y = 7
BRICK_X0   = 4
BRICK_Y0   = 12

# ---------------- ESTADO ----------------
def criar_bricks():
    bricks = []
    for r in range(BRICK_ROWS):
        for c in range(BRICK_COLS):
            bricks.append([BRICK_X0 + c*BRICK_GAP_X,
                           BRICK_Y0 + r*BRICK_GAP_Y,
                           True])
    return bricks

def reset_estado():
    return {
        "paddle_x": 53,
        "ball_x":   63.0,
        "ball_y":   40.0,
        "ball_dx":  0.4,
        "ball_dy": -0.7,
        "bricks":   criar_bricks(),
        "score":    0,
        "lives":    3,
    }

# ---------------- TELA INICIAL ----------------
def tela_inicio():
    oled.fill(0)
    oled.text("BRICK BREAKER", 4, 8)
    oled.text("Gire p/ mover", 8, 26)
    oled.text("Aperte p/ jogar", 4, 40)
    oled.text("(encoder)", 30, 54)
    oled.show()
    while not consumir_sw():
        time.sleep_ms(50)

# ---------------- JOGO ----------------
def jogar():
    global ultimo_pos

    estado = reset_estado()
    tela_inicio()
    som_inicio()

    ultimo_pos = pos_encoder
    game_over  = False
    vitoria    = False

    while True:
        oled.fill(0)

        # ---------- Tela Game Over ----------
        if game_over:
            oled.text("GAME OVER", 28, 18)
            oled.text("Pontos: " + str(estado["score"]), 28, 34)
            oled.text("Aperte p/ jogar", 4, 50)
            if consumir_sw():
                estado = reset_estado()
                ultimo_pos = pos_encoder
                game_over = False
                som_inicio()
            oled.show()
            time.sleep_ms(50)
            continue

        # ---------- Tela Vitória ----------
        if vitoria:
            oled.text("VOCE VENCEU!", 15, 18)
            oled.text("Pontos: " + str(estado["score"]), 28, 34)
            oled.text("Aperte p/ jogar", 4, 50)
            if consumir_sw():
                estado = reset_estado()
                ultimo_pos = pos_encoder
                vitoria = False
                som_inicio()
            oled.show()
            time.sleep_ms(50)
            continue

        # ---------- Controle pelo encoder (raquete) ----------
        delta = pos_encoder - ultimo_pos
        detentes = int(delta / 4)      # truncamento correto p/ negativos
        if detentes != 0:
            estado["paddle_x"] += detentes * 5
            ultimo_pos += detentes * 4
        if abs(pos_encoder - ultimo_pos) > 40:
            ultimo_pos = pos_encoder

        if estado["paddle_x"] < 0:
            estado["paddle_x"] = 0
        if estado["paddle_x"] > 128 - PADDLE_W:
            estado["paddle_x"] = 128 - PADDLE_W

        # ---------- Física da bola (sub-passos p/ precisão) ----------
        SUBSTEPS = 3
        for _ in range(SUBSTEPS):
            estado["ball_x"] += estado["ball_dx"]
            estado["ball_y"] += estado["ball_dy"]

            bx = estado["ball_x"]
            by = estado["ball_y"]

            # Paredes
            if bx <= 0:
                estado["ball_x"] = 0
                estado["ball_dx"] = -estado["ball_dx"]
            if bx >= 128 - BALL_SZ:
                estado["ball_x"] = 128 - BALL_SZ
                estado["ball_dx"] = -estado["ball_dx"]
            if by <= 0:
                estado["ball_y"] = 0
                estado["ball_dy"] = -estado["ball_dy"]

            # Raquete
            if by + BALL_SZ >= PADDLE_Y and by < PADDLE_Y + PADDLE_H:
                px = estado["paddle_x"]
                if bx + BALL_SZ >= px and bx <= px + PADDLE_W:
                    if estado["ball_dy"] > 0:
                        estado["ball_y"] = PADDLE_Y - BALL_SZ
                        estado["ball_dy"] = -estado["ball_dy"]
                        hit = (bx + BALL_SZ/2 - (px + PADDLE_W/2)) / (PADDLE_W/2)
                        estado["ball_dx"] = hit * 0.6
                        som_paddle()

            # Tijolos
            for b in estado["bricks"]:
                if not b[2]:
                    continue
                brx, bry = b[0], b[1]
                if (bx + BALL_SZ > brx and bx < brx + BRICK_W and
                    by + BALL_SZ > bry and by < bry + BRICK_H):
                    b[2] = False
                    estado["score"] += 10
                    som_brick()
                    bcx = brx + BRICK_W / 2
                    bcy = bry + BRICK_H / 2
                    dx_ov = abs((bx + BALL_SZ/2) - bcx)
                    dy_ov = abs((by + BALL_SZ/2) - bcy)
                    if dx_ov > dy_ov:
                        estado["ball_dx"] = -estado["ball_dx"]
                    else:
                        estado["ball_dy"] = -estado["ball_dy"]
                    break

            # Bola saiu por baixo
            if estado["ball_y"] > 62:
                break

        # ---------- Perdeu vida ----------
        if estado["ball_y"] > 62:
            estado["lives"] -= 1
            som_perdeu()
            if estado["lives"] <= 0:
                game_over = True
                consumir_sw()   # descarta cliques feitos durante a partida
            else:
                estado["ball_x"] = 63.0
                estado["ball_y"] = 40.0
                estado["ball_dx"] = 0.4
                estado["ball_dy"] = -0.7
                time.sleep_ms(400)

        # ---------- Vitória ----------
        if not game_over and all(not b[2] for b in estado["bricks"]):
            vitoria = True
            som_vitoria()
            consumir_sw()   # descarta cliques feitos durante a partida

        # ---------- Desenha tijolos ----------
        for b in estado["bricks"]:
            if b[2]:
                oled.fill_rect(b[0], b[1], BRICK_W, BRICK_H, 1)

        # ---------- Desenha raquete ----------
        oled.fill_rect(int(estado["paddle_x"]), PADDLE_Y, PADDLE_W, PADDLE_H, 1)

        # ---------- Desenha bola ----------
        oled.fill_rect(int(estado["ball_x"]), int(estado["ball_y"]),
                       BALL_SZ, BALL_SZ, 1)

        # ---------- HUD ----------
        oled.text(str(estado["score"]), 0, 0)
        oled.text("x" + str(estado["lives"]), 110, 0)

        oled.show()
        time.sleep_ms(15)

# Inicia
jogar()
