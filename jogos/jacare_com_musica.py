import machine
import ssd1306
import time
import random

# --- Configuração de Hardware ---
i2c = machine.I2C(0, scl=machine.Pin(22), sda=machine.Pin(21))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# Botão ligado entre o pino 15 e o GND
#btn = machine.Pin(15, machine.Pin.IN, machine.Pin.PULL_UP)
btn = machine.Pin(25, machine.Pin.IN, machine.Pin.PULL_UP)
# --- Buzzer ---
BUZZER_PIN = 18
buzzer = machine.PWM(machine.Pin(BUZZER_PIN))
buzzer.duty(0)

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

# --- Notas musicais ---
NOTAS = {
    'C4': 262, 'Cs4': 277, 'D4': 294, 'Ds4': 311, 'E4': 330,
    'F4': 349, 'Fs4': 370, 'G4': 392, 'Gs4': 415, 'A4': 440,
    'As4': 466, 'B4': 494,
    'C5': 523, 'Cs5': 554, 'D5': 587, 'Ds5': 622, 'E5': 659,
    'F5': 698, 'Fs5': 740, 'G5': 784, 'Gs5': 831, 'A5': 880,
    'B5': 988, 'C6': 1047,
    'R': 0
}

MELODIA = [
    ('A4', 0.12), ('C5', 0.12), ('E5', 0.12), ('A5', 0.24),
    ('G5', 0.12), ('E5', 0.12), ('C5', 0.24), ('R', 0.06),
    ('A4', 0.12), ('C5', 0.12), ('E5', 0.12), ('A5', 0.24),
    ('B5', 0.12), ('A5', 0.12), ('G5', 0.24), ('R', 0.06),
    ('F5', 0.12), ('E5', 0.12), ('D5', 0.12), ('C5', 0.24),
    ('D5', 0.12), ('E5', 0.12), ('C5', 0.24), ('R', 0.06),
    ('A4', 0.12), ('C5', 0.12), ('E5', 0.12), ('A5', 0.24),
    ('G5', 0.12), ('E5', 0.12), ('A5', 0.24), ('R', 0.10),
]

EFEITO_PULO = [('E5', 0.04), ('A5', 0.06)]
EFEITO_PONTO = [('C6', 0.03), ('R', 0.02)]
EFEITO_GAMEOVER = [
    ('A4', 0.12), ('G4', 0.12), ('F4', 0.12),
    ('E4', 0.15), ('D4', 0.15), ('C4', 0.35), ('R', 0.05)
]

class Musica:
    def __init__(self):
        self.fila = []
        self.indice = 0
        self.proxima_troca = 0
        self.tocando = False
        self.loop = False
        self.fundo = None       # melodia que volta depois de um efeito
        self.pos_fundo = 0

    def tocar(self, lista, loop=False):
        if loop:
            self.fundo = lista
            self.pos_fundo = 0
        elif self.loop:
            self.pos_fundo = self.indice   # guarda onde a melodia parou
        self.fila = list(lista)
        self.indice = 0
        self.proxima_troca = 0
        self.tocando = True
        self.loop = loop

    def parar(self):
        self.tocando = False
        self.loop = False
        self.fundo = None
        buzzer.duty(0)

    def atualizar(self):
        if not self.tocando:
            return
        agora = time.ticks_ms()
        if time.ticks_diff(agora, self.proxima_troca) < 0:
            return
        if self.indice >= len(self.fila):
            if self.loop:
                self.indice = 0
            elif self.fundo:
                # Fim do efeito: retoma a melodia de fundo
                self.fila = list(self.fundo)
                self.indice = self.pos_fundo % len(self.fila)
                self.loop = True
            else:
                self.parar()
                return
        nota, dur = self.fila[self.indice]
        freq = NOTAS.get(nota, 0)
        if freq == 0:
            buzzer.duty(0)
        else:
            buzzer.freq(freq)
            buzzer.duty(512)
        self.indice += 1
        self.proxima_troca = time.ticks_add(agora, int(dur * 1000))

musica = Musica()


def desenhar_sprite(sprite, x, y):
    for linha_idx, linha in enumerate(sprite):
        for col_idx, pixel in enumerate(linha):
            if pixel:
                px = int(x + col_idx)
                py = int(y + linha_idx)
                if 0 <= px < 128 and 0 <= py < 64:
                    oled.pixel(px, py, 1)


def jogar():
    dino_x   = 15
    chao_y   = 56
    dino_y   = chao_y - ALTURA_JACARE
    vel_y    = 0
    gravidade   = 1.0
    forca_pulo  = -8.5
    no_chao  = True

    cacto_x = 128
    cacto_y = chao_y - ALTURA_CACTO
    velocidade_jogo = 4.0
    score = 0
    game_over = False

    musica.tocar(MELODIA, loop=True)

    while True:
        oled.fill(0)
        musica.atualizar()

        if not game_over:
            if btn.value() == 0 and no_chao:
                vel_y = forca_pulo
                no_chao = False
                musica.tocar(EFEITO_PULO, loop=False)

            dino_y += vel_y
            vel_y += gravidade

            if dino_y >= chao_y - ALTURA_JACARE:
                dino_y = chao_y - ALTURA_JACARE
                vel_y = 0
                no_chao = True

            cacto_x -= velocidade_jogo
            if cacto_x < -LARGURA_CACTO:
                cacto_x = 128 + random.randint(0, 35)
                score += 1
                if score % 5 == 0 and velocidade_jogo < 9:
                    velocidade_jogo += 0.5
                if score % 3 == 0:
                    musica.tocar(EFEITO_PONTO, loop=False)

            jacare_direita = dino_x + LARGURA_JACARE
            jacare_baixo   = dino_y + ALTURA_JACARE
            if (jacare_direita - 2 > cacto_x + 2 and
                dino_x + 2 < cacto_x + LARGURA_CACTO - 2 and
                jacare_baixo - 2 > cacto_y + 2):
                game_over = True
                musica.parar()   # a melodia não volta no fim de jogo
                musica.tocar(EFEITO_GAMEOVER, loop=False)

            oled.hline(0, chao_y, 128, 1)
            desenhar_sprite(JACARE, dino_x, dino_y)
            desenhar_sprite(CACTO,  cacto_x, cacto_y)
            oled.text("Pts: " + str(score), 65, 2)

        else:
            oled.text("GAME OVER", 28, 18)
            oled.text("Pontos: " + str(score), 28, 32)
            oled.text("Aperte p/ jogar", 4, 48)

            if btn.value() == 0:
                while btn.value() == 0:
                    time.sleep(0.02)
                dino_y   = chao_y - ALTURA_JACARE
                vel_y    = 0
                no_chao  = True
                cacto_x  = 128
                velocidade_jogo = 4.0
                score    = 0
                game_over = False
                musica.tocar(MELODIA, loop=True)

        oled.show()
        time.sleep(0.03)


jogar()
