# ==========================================
#   AVIAO ZEN — versão com ENCODER ROTATIVO HY40
#   ESP32 + MicroPython / Thonny
#   CLK = GPIO 32 | DT = GPIO 33 | SW = GPIO 25
#   Buzzer = GPIO 26 | Display: SCL=22, SDA=21
# ==========================================
import machine
import time
import ssd1306
import random

# ---------------- HARDWARE ----------------
i2c = machine.SoftI2C(scl=machine.Pin(22), sda=machine.Pin(21))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# Encoder rotativo HY40
enc_clk = machine.Pin(32, machine.Pin.IN, machine.Pin.PULL_UP)
enc_dt  = machine.Pin(33, machine.Pin.IN, machine.Pin.PULL_UP)
enc_sw  = machine.Pin(25, machine.Pin.IN, machine.Pin.PULL_UP)

buzzer = machine.PWM(machine.Pin(26), freq=440, duty=0)

# ---------------- VARIÁVEIS DO ENCODER ----------------
pos_encoder = 0          # posição bruta (cada detente = ~4 unidades)
ultimo_pos  = 0          # último valor lido no loop
sw_flag     = False      # flag de botão pressionado (setada na ISR)
ultimo_sw_tempo = 0

# Tabela de quadratura (decodifica a direção do encoder)
# índice = (prev<<2) | now  =>  -1, 0, +1
quad_table = (
     0, -1, +1,  0,
    +1,  0,  0, -1,
    -1,  0,  0, +1,
     0, +1, -1,  0
)

def ler_ab():
    """Retorna o estado combinado de A (CLK) e B (DT). A=bit0, B=bit1."""
    a = enc_clk.value() & 1
    b = enc_dt.value() & 1
    return (b << 1) | a

prev_ab = ler_ab()

def encoder_isr(pin):
    """Interrupção comum para CLK e DT: atualiza a posição do encoder."""
    global pos_encoder, prev_ab
    now_ab = ler_ab()
    idx = ((prev_ab << 2) | now_ab) & 0x0F
    step = quad_table[idx]
    pos_encoder += step
    prev_ab = now_ab

# Anexa interrupções em ambos os pinos (borda de subida e descida)
enc_clk.irq(trigger=machine.Pin.IRQ_RISING | machine.Pin.IRQ_FALLING, handler=encoder_isr)
enc_dt.irq(trigger=machine.Pin.IRQ_RISING | machine.Pin.IRQ_FALLING, handler=encoder_isr)

def sw_isr(pin):
    """Interrupção do botão do encoder com debounce simples."""
    global sw_flag, ultimo_sw_tempo
    agora = time.ticks_ms()
    if time.ticks_diff(agora, ultimo_sw_tempo) < 200:
        return
    ultimo_sw_tempo = agora
    sw_flag = True

enc_sw.irq(trigger=machine.Pin.IRQ_FALLING, handler=sw_isr)

def consumir_sw():
    """Retorna True uma única vez quando o botão foi pressionado."""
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
        beep(f, 80)
        time.sleep_ms(20)

def som_ponto():
    beep(1500, 40)

def som_gameover():
    for f in (784, 659, 523, 392, 262):
        beep(f, 100)
        time.sleep_ms(15)

NOTAS_FUNDO = [523, 587, 659, 523, 587, 659, 784, 659]

# ---------------- SPRITE DO AVIÃO ----------------
AVIAO = [
    [0,0,1,1,0,0,0,0,0,0,0,0,0,0,0,0],
    [0,0,1,1,1,1,0,0,0,0,0,0,0,0,0,0],
    [0,0,1,1,1,1,0,0,0,0,0,0,1,1,0,0],
    [0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0],
    [0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,0],
    [0,0,0,0,1,1,1,1,1,1,1,1,1,0,0,0],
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
    oled.text("Gire p/ mover", 8, 26)
    oled.text("Aperte p/ jogar", 4, 38)
    oled.text("(encoder)", 30, 52)
    oled.show()
    # Espera o clique do botão do encoder
    while not consumir_sw():
        time.sleep(0.05)

# ---------------- JOGO ----------------
def jogar():
    global pos_encoder, ultimo_pos

    aviao_x = 15
    aviao_y = 28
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

    # Zera a referência do encoder no início de cada partida
    ultimo_pos = pos_encoder

    tela_inicio()
    som_inicio()

    while True:
        oled.fill(0)

        if not game_over:
            # ---------- Controle pelo encoder ----------
            # Cada 4 pulsos = 1 detente ≈ 1 "clique" do encoder.
            # A diferença positiva (girar para um lado) sobe; negativa desce.
            delta = pos_encoder - ultimo_pos
            detentes = int(delta / 4)   # trunca em direção a zero (// erra nos negativos)

            if detentes != 0:
                aviao_y -= detentes * vel_aviao
                ultimo_pos += detentes * 4   # consome os detentes já usados

            # Se girar muito rápido, evita acumular diferença absurda
            if abs(pos_encoder - ultimo_pos) > 40:
                ultimo_pos = pos_encoder

            # Limites da tela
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
                        consumir_sw()   # descarta cliques feitos durante a partida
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
            oled.text("Aperte p/ jogar", 4, 48)

            if consumir_sw():
                # Reset
                aviao_y = 28
                obstaculos = []
                score = 0
                velocidade = 3
                game_over = False
                idx_fundo = 0
                ultimo_pos = pos_encoder   # re-sincroniza o encoder
                som_inicio()

        oled.show()
        time.sleep_ms(30)

# Inicia o jogo
jogar()
