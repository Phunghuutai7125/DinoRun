import pygame
import cv2
import mediapipe as mp
import threading
import random
import math
import os

# ═══════════════════════════════
#  gTTS - Giọng đọc tiếng Việt
# ═══════════════════════════════
STORY_TEXT = (
    "65 triệu năm trước, một ánh sáng xuất hiện trên bầu trời. "
    "Rex, chiến binh cuối cùng của tộc khủng long, nhìn lên bầu trời tối sầm. "
    "Những cỗ máy kẻ thù đang tràn tới từ phía chân trời. "
    "Không ai có thể giúp Rex. Chỉ có đôi tay của ngươi. "
    "Hãy chiến đấu. Hãy sinh tồn. Đây là... Dino Run!"
)

def generate_tts():
    """Tạo file TTS tiếng Việt bằng gTTS, lưu cache"""
    cache_path = "assest/sounds/story_tts.mp3"
    os.makedirs("assest/sounds", exist_ok=True)
    if not os.path.exists(cache_path):
        try:
            from gtts import gTTS
            tts = gTTS(text=STORY_TEXT, lang='vi', slow=False)
            tts.save(cache_path)
            print("TTS generated!")
        except Exception as e:
            print(f"TTS generate error: {e}")
    return cache_path

tts_ready  = False
tts_path   = None

def prepare_tts_thread():
    global tts_ready, tts_path
    tts_path  = generate_tts()
    tts_ready = True

threading.Thread(target=prepare_tts_thread, daemon=True).start()

# ═══════════════════════════════
#  GESTURE DETECTION — 2 tay độc lập
# ═══════════════════════════════
mp_hands = mp.solutions.hands
mp_draw  = mp.solutions.drawing_utils

# 2 tay xử lý độc lập
left_action  = "IDLE"
right_action = "IDLE"
both_open    = False
cam_frame    = None

def count_fingers(hand_landmarks):
    """Đếm số ngón tay mở, cải tiến để nhận nắm đấm dễ hơn (tay xuôi hoặc ngược đều được)"""
    tips = [8, 12, 16, 20]   # đầu các ngón giữa, áp út, út
    count = 0

    # Đếm các ngón tay giữa, áp út, út (ngón cái xử lý riêng)
    for tip in tips:
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[tip - 2].y:
            count += 1

    # === SỬA Ở ĐÂY ===
    # Ngón cái: Cho phép cả hai hướng (xuôi hoặc ngược) đều tính là nắm đấm khi các ngón khác cụp
    thumb_tip = hand_landmarks.landmark[4]
    thumb_ip  = hand_landmarks.landmark[3]   # khớp giữa của ngón cái

    # Nếu các ngón khác đều cụp (count == 0), thì coi là nắm đấm dù ngón cái hướng nào
    if count == 0:
        return 0   # Nắm đấm (0 ngón) - tay xuôi hoặc ngược đều được

    # Nếu có ngón mở, thì kiểm tra ngón cái bình thường (giữ logic cũ)
    if thumb_tip.x < thumb_ip.x:   # ngón cái qua trái (hướng cũ)
        count += 1

    return count
    
def get_left_action(n):
    if n == 0:   return "SHIELD"
    elif n >= 2: return "JUMP"
    return "IDLE"

def get_right_action(n):
    if n >= 5:   return "LASER"
    elif n >= 4: return "THUNDER"
    elif n >= 3: return "FIREBALL"
    return "IDLE"

def camera_thread():
    global left_action, right_action, both_open, cam_frame
    import time
    time.sleep(1)
    try:
        cap   = cv2.VideoCapture(0)
        hands = mp_hands.Hands(max_num_hands=2,
                               min_detection_confidence=0.5,
                               min_tracking_confidence=0.3)
        while True:
            ret, frame = cap.read()
            if not ret: break
            frame  = cv2.flip(frame, 1)
            rgb    = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb)

            la = "IDLE"; ra = "IDLE"
            lf = 0;      rf = 0

            if result.multi_hand_landmarks and result.multi_handedness:
                for i, hand in enumerate(result.multi_hand_landmarks):
                    mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                    side = result.multi_handedness[i].classification[0].label
                    n    = count_fingers(hand)
                    if side == "Left":
                        la = get_left_action(n); lf = n
                    else:
                        ra = get_right_action(n); rf = n

            left_action  = la
            right_action = ra
            both_open    = (lf >= 5 and rf >= 5)
            cam_frame    = frame.copy()
        cap.release()
    except Exception as e:
        print(f"Camera error: {e}")

threading.Thread(target=camera_thread, daemon=True).start()

# ═══════════════════════════════
#  PYGAME SETUP
# ═══════════════════════════════
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

SCREEN_W, SCREEN_H = 1100, 620
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("DINO RUN")
clock  = pygame.time.Clock()

WHITE  = (255, 255, 255)
BLACK  = (0,   0,   0)
GREEN  = (50,  220, 80)
DGREEN = (20,  140, 40)
RED    = (230, 50,  50)
YELLOW = (255, 220, 0)
GRAY   = (160, 160, 160)
LGRAY  = (210, 210, 210)
PURPLE = (180, 50,  255)
CYAN   = (0,   210, 255)
ORANGE = (255, 140, 0)
GOLD   = (255, 200, 0)
PINK   = (255, 100, 180)

try:
    font_big   = pygame.font.SysFont("segoeui", 64, bold=True)
    font_mid   = pygame.font.SysFont("segoeui", 38, bold=True)
    font       = pygame.font.SysFont("segoeui", 26, bold=True)
    font_small = pygame.font.SysFont("segoeui", 19)
    font_tiny  = pygame.font.SysFont("segoeui", 15)
except:
    font_big   = pygame.font.SysFont("Arial", 64, bold=True)
    font_mid   = pygame.font.SysFont("Arial", 38, bold=True)
    font       = pygame.font.SysFont("Arial", 26, bold=True)
    font_small = pygame.font.SysFont("Arial", 19)
    font_tiny  = pygame.font.SysFont("Arial", 15)

# ── Nhạc nền ──
def load_bgm():
    try:
        if os.path.exists("assest/sounds/bgm.mp3"):
            pygame.mixer.music.load("assest/sounds/bgm.mp3")
            pygame.mixer.music.set_volume(0.45)
            pygame.mixer.music.play(-1)
    except Exception as e:
        print(f"BGM error: {e}")

load_bgm()

# ── Sound effects ──
def make_sfx(freq, dur_ms, wtype="sine", vol=0.35):
    try:
        import numpy as np
        sr = 44100
        t  = np.linspace(0, dur_ms/1000, int(sr*dur_ms/1000))
        if wtype == "sine":   w = np.sin(2*np.pi*freq*t)
        elif wtype == "square": w = np.sign(np.sin(2*np.pi*freq*t))
        else:                 w = np.random.uniform(-1,1,len(t))
        fade = np.linspace(1, 0, len(t))
        w    = (w * fade * vol * 32767).astype(np.int16)
        st   = np.column_stack([w, w])
        return pygame.sndarray.make_sound(st)
    except:
        return None

sfx_jump    = make_sfx(400,  120, "sine",   0.3)
sfx_fire    = make_sfx(600,  150, "square", 0.25)
sfx_thunder = make_sfx(150,  300, "noise",  0.5)
sfx_laser   = make_sfx(800,  500, "sine",   0.35)
sfx_hit     = make_sfx(200,  100, "noise",  0.4)
sfx_levelup = make_sfx(880,  400, "sine",   0.4)
sfx_pickup  = make_sfx(1200, 100, "sine",   0.3)

def play_sfx(sfx):
    try:
        if sfx: sfx.play()
    except: pass

# ── Sprites ──
def load_sprite(path, size):
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, size)
    except:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((100, 100, 200, 180))
        return surf

rex_img     = load_sprite("assest/images/rex_normal.png",   (90,  110))
rex_ult_img = load_sprite("assest/images/rex_ultimate.png", (90,  110))
enemy_img   = load_sprite("assest/images/enemy.png",        (65,  65))
boss_img    = load_sprite("assest/images/boss.png",         (140, 115))

fireball_surf = pygame.Surface((28, 14), pygame.SRCALPHA)
pygame.draw.ellipse(fireball_surf, ORANGE,          (0, 0, 28, 14))
pygame.draw.ellipse(fireball_surf, (255, 240, 100), (4, 3, 20, 8))

def make_heart(size=24, alpha=255):
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(s, RED, (size//3,   size//3), size//4)
    pygame.draw.circle(s, RED, (2*size//3, size//3), size//4)
    pygame.draw.polygon(s, RED, [(size//4, size//2),(3*size//4, size//2),(size//2, size-2)])
    s.set_alpha(alpha)
    return s

heart_full  = make_heart(24, 255)
heart_empty = make_heart(24, 50)

# ═══════════════════════════════
#  MAP CONFIG
# ═══════════════════════════════
MAP_CONFIG = {
    1: {"spawn_delay":110, "enemy_speed":4, "kill_target":12,
        "bg_top":(15,80,30),  "bg_bot":(10,55,20),
        "boss_hp":10, "boss_name":"Giant Fly",     "boss_color":(220,80,80)},
    2: {"spawn_delay":95,  "enemy_speed":5, "kill_target":16,
        "bg_top":(20,50,140), "bg_bot":(12,30,90),
        "boss_hp":15, "boss_name":"Snail Bot",     "boss_color":(80,180,255)},
    3: {"spawn_delay":80,  "enemy_speed":6, "kill_target":20,
        "bg_top":(100,60,20), "bg_bot":(65,38,12),
        "boss_hp":20, "boss_name":"Mech Scorpion", "boss_color":(255,160,0)},
    4: {"spawn_delay":62,  "enemy_speed":7, "kill_target":25,
        "bg_top":(30,30,50),  "bg_bot":(18,18,32),
        "boss_hp":26, "boss_name":"Spider Bot",    "boss_color":(180,0,255)},
    5: {"spawn_delay":45,  "enemy_speed":8, "kill_target":30,
        "bg_top":(60,20,80),  "bg_bot":(35,10,50),
        "boss_hp":35, "boss_name":"OMEGA REX",     "boss_color":(255,50,50)},
}

REX_LV_KILLS = {2: 10, 3: 25}

# ═══════════════════════════════
#  STATES
# ═══════════════════════════════
ST_STORY    = "story"
ST_TUTORIAL = "tutorial"
ST_PLAYING  = "playing"
ST_MAPCLEAR = "mapclear"
ST_GAMEOVER = "gameover"
ST_PAUSED   = "paused"

GROUND_Y = 420
MAX_MANA = 100

# ── Particles ──
particles = []
def add_particles(x, y, color, count=8, speed=3):
    for _ in range(count):
        a   = random.uniform(0, math.pi*2)
        spd = random.uniform(1, speed)
        particles.append({
            "x":x, "y":y,
            "vx":math.cos(a)*spd, "vy":math.sin(a)*spd,
            "life":random.randint(20,45),
            "color":color, "size":random.randint(2,5)
        })

def update_draw_particles():
    for p in particles[:]:
        p["x"] += p["vx"]; p["y"] += p["vy"]
        p["vy"] += 0.12;   p["life"] -= 1
        alpha = int(255 * p["life"] / 45)
        s = pygame.Surface((p["size"]*2, p["size"]*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*p["color"], alpha), (p["size"],p["size"]), p["size"])
        screen.blit(s, (int(p["x"]-p["size"]), int(p["y"]-p["size"])))
        if p["life"] <= 0: particles.remove(p)

# ── UI helpers ──
def draw_panel(x, y, w, h, color=(20,20,40), border=(80,80,120), alpha=200, radius=12):
    s = pygame.Surface((w,h), pygame.SRCALPHA)
    pygame.draw.rect(s, (*color, alpha), (0,0,w,h), border_radius=radius)
    pygame.draw.rect(s, (*border, 255),  (0,0,w,h), 2, border_radius=radius)
    screen.blit(s, (x,y))

def draw_bar(x, y, w, h, value, max_val, color, bg=(30,30,60), radius=6):
    pygame.draw.rect(screen, bg,    (x,y,w,h), border_radius=radius)
    fw = int(w * max(0,value) / max_val)
    if fw > 0:
        pygame.draw.rect(screen, color, (x,y,fw,h), border_radius=radius)
    pygame.draw.rect(screen, (100,100,150), (x,y,w,h), 1, border_radius=radius)

def draw_text_shadow(surf, text, x, y, color, font_obj, shadow=(0,0,0)):
    surf.blit(font_obj.render(text, True, shadow), (x+2, y+2))
    surf.blit(font_obj.render(text, True, color),  (x,   y))

def draw_gradient_bg(color_top, color_bot):
    for i in range(SCREEN_H):
        r = int(color_top[0] + (color_bot[0]-color_top[0]) * i/SCREEN_H)
        g = int(color_top[1] + (color_bot[1]-color_top[1]) * i/SCREEN_H)
        b = int(color_top[2] + (color_bot[2]-color_top[2]) * i/SCREEN_H)
        pygame.draw.line(screen, (r,g,b), (0,i), (SCREEN_W,i))

stars = [(random.randint(0,SCREEN_W), random.randint(0,300), random.random()) for _ in range(80)]

def draw_stars(ticks):
    for sx, sy, spd in stars:
        br = int(120 + 80*math.sin(ticks*0.002*spd + sx))
        pygame.draw.circle(screen, (br,br,br), (sx,sy), 1)

def make_boss(map_id):
    cfg = MAP_CONFIG[map_id]
    return {
        "x": SCREEN_W+50, "y": 230,
        "health": cfg["boss_hp"], "max_health": cfg["boss_hp"],
        "frame": 0, "phase": 1,
        "state": "enter",
        "retreat_timer": random.randint(150,220),
        "bullets": [], "map_id": map_id,
    }

# ═══════════════════════════════
#  GAME VARIABLES
# ═══════════════════════════════
def reset_game():
    global rex, rex_vel_y, is_jumping
    global enemies, projectiles, bosses, health_pickups, specials
    global spawn_timer, shoot_cooldown
    global score, map_score, current_hp, mana
    global kills_total, kills_this_map
    global rex_level, prev_left, prev_right
    global laser_active, laser_timer, thunder_bolts
    global combo, combo_timer, hit_flash, levelup_timer, sparkle_timer
    global current_map, boss_spawned, boss_dead
    global game_state, paused_prev
    global tutorial_tested, story_timer
    global tts_playing

    rex            = pygame.Rect(60, GROUND_Y, 90, 110)
    rex_vel_y      = 0
    is_jumping     = False
    enemies        = []
    projectiles    = []
    bosses         = []
    health_pickups = []
    specials       = []
    thunder_bolts  = []
    spawn_timer    = 0
    shoot_cooldown = 0
    score          = 0
    map_score      = 0
    current_hp     = 5
    mana           = 0.0
    kills_total    = 0
    kills_this_map = 0
    rex_level      = 1
    prev_left      = "IDLE"
    prev_right     = "IDLE"
    laser_active   = False
    laser_timer    = 0
    combo          = 0
    combo_timer    = 0
    hit_flash      = 0
    levelup_timer  = 0
    sparkle_timer  = 0
    current_map    = 1
    boss_spawned   = False
    boss_dead      = False
    game_state     = ST_STORY
    paused_prev    = ST_PLAYING
    tutorial_tested= set()
    story_timer    = 0
    tts_playing    = False

reset_game()

STORY_LINES = [
    "65 trieu nam truoc...",
    "Mot anh sang xuat hien tren bau troi.",
    "Rex — chien binh cuoi cung cua toc khung long —",
    "nhin len bau troi toi sam.",
    "Nhung co may ke thu dang tran toi.",
    "Khong ai co the giup Rex.",
    "Chi co doi tay cua nguoi.",
    "Hay chien dau. Hay sinh ton.",
    "Day la... DINO RUN!",
]

# Tutorial Rex demo
tut_rex     = pygame.Rect(550, GROUND_Y, 90, 110)
tut_vel_y   = 0
tut_jumping = False
tut_projs   = []
tut_frame   = 0
tut_shoot_cd= 0

# ═══════════════════════════════
#  MAIN LOOP
# ═══════════════════════════════
running        = True
prev_both_open = False

while running:
    clock.tick(60)
    ticks = pygame.time.get_ticks()

    # Combine cho tutorial check
    current_action = right_action if right_action != "IDLE" else left_action

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE: running = False
            if event.key in [pygame.K_SPACE, pygame.K_RETURN]:
                if game_state == ST_STORY:
                    game_state = ST_TUTORIAL
                elif game_state == ST_TUTORIAL and len(tutorial_tested) >= 4:
                    game_state = ST_PLAYING
                elif game_state == ST_MAPCLEAR:
                    if current_map < 5:
                        current_map += 1; kills_this_map = 0
                        boss_spawned = False; boss_dead = False; map_score = 0
                        enemies.clear(); bosses.clear(); projectiles.clear()
                        specials.clear(); thunder_bolts.clear(); spawn_timer = 0
                        game_state = ST_PLAYING
                    else: reset_game()
            if event.key == pygame.K_r and game_state == ST_GAMEOVER:
                reset_game()
        if event.type == pygame.MOUSEBUTTONDOWN:
            if game_state == ST_STORY:
                game_state = ST_TUTORIAL
            elif game_state == ST_TUTORIAL and len(tutorial_tested) >= 4:
                game_state = ST_PLAYING
            elif game_state == ST_MAPCLEAR:
                if current_map < 5:
                    current_map += 1; kills_this_map = 0
                    boss_spawned = False; boss_dead = False; map_score = 0
                    enemies.clear(); bosses.clear(); projectiles.clear()
                    specials.clear(); thunder_bolts.clear(); spawn_timer = 0
                    game_state = ST_PLAYING
                else: reset_game()
            elif game_state == ST_GAMEOVER:
                reset_game()

    # Pause
    if both_open and not prev_both_open:
        if game_state == ST_PLAYING:
            paused_prev = ST_PLAYING; game_state = ST_PAUSED
        elif game_state == ST_PAUSED:
            game_state = ST_PLAYING
    prev_both_open = both_open

    # Play TTS khi vào tutorial
    if game_state == ST_TUTORIAL and not tts_playing and tts_ready and tts_path:
        try:
            pygame.mixer.music.set_volume(0.2)  # Giảm nhạc nền khi đọc
            tts_channel = pygame.mixer.Channel(1)
            tts_sound   = pygame.mixer.Sound(tts_path)
            tts_sound.set_volume(0.9)
            tts_channel.play(tts_sound)
            tts_playing = True
        except Exception as e:
            print(f"TTS play error: {e}")
            tts_playing = True  # Đánh dấu đã thử, không thử lại

    # Khôi phục âm lượng nhạc nền sau TTS
    if tts_playing:
        try:
            ch = pygame.mixer.Channel(1)
            if not ch.get_busy():
                pygame.mixer.music.set_volume(0.45)
        except: pass

    # ════════════════════════════
    #  TUTORIAL LOGIC
    # ════════════════════════════
    if game_state == ST_TUTORIAL:
        if left_action  == "JUMP":     tutorial_tested.add("JUMP")
        if right_action == "FIREBALL": tutorial_tested.add("FIREBALL")
        if left_action  == "SHIELD":   tutorial_tested.add("SHIELD")
        if right_action == "THUNDER":  tutorial_tested.add("THUNDER")
        if right_action == "LASER":    tutorial_tested.add("LASER")

        # Tutorial Rex phản ứng thật
        tut_frame += 1
        if tut_shoot_cd > 0: tut_shoot_cd -= 1

        if left_action == "JUMP" and not tut_jumping:
            tut_vel_y = -16; tut_jumping = True; play_sfx(sfx_jump)
        if tut_jumping:
            tut_vel_y += 0.8; tut_rex.y += int(tut_vel_y)
            if tut_rex.y >= GROUND_Y:
                tut_rex.y = GROUND_Y; tut_jumping = False; tut_vel_y = 0

        if right_action == "FIREBALL" and tut_shoot_cd <= 0:
            tut_projs.append(pygame.Rect(tut_rex.x+90, tut_rex.y+45, 28, 14))
            tut_shoot_cd = 25; play_sfx(sfx_fire)
        for tp in tut_projs[:]:
            tp.x += 10
            if tp.x > SCREEN_W: tut_projs.remove(tp)

    # ════════════════════════════
    #  PLAYING LOGIC — 2 tay độc lập
    # ════════════════════════════
    elif game_state == ST_PLAYING:
        cfg = MAP_CONFIG[current_map]

        if hit_flash     > 0: hit_flash     -= 1
        if levelup_timer > 0: levelup_timer -= 1
        if sparkle_timer > 0: sparkle_timer -= 1
        if combo_timer   > 0: combo_timer   -= 1
        else:                 combo = 0

        mana = min(MAX_MANA, mana + 0.008)

        # ── TAY TRÁI: JUMP / SHIELD (độc lập) ──
        if left_action == "JUMP" and not is_jumping:
            rex_vel_y = -18; is_jumping = True; play_sfx(sfx_jump)

        # ── TAY PHẢI: FIREBALL / THUNDER / LASER (độc lập) ──
        if right_action == "FIREBALL" and shoot_cooldown <= 0:
            projectiles.append(pygame.Rect(rex.x+90, rex.y+45, 28, 14))
            shoot_cooldown = 25; play_sfx(sfx_fire)

        if right_action == "THUNDER" and prev_right != "THUNDER":
            if rex_level >= 2 and mana >= 30:
                mana -= 30
                for _ in range(random.randint(3,5)):
                    tx = random.randint(200, SCREEN_W-100)
                    thunder_bolts.append({
                        "x": tx, "timer": 35,
                        "segs": [(tx+random.randint(-12,12),
                                  40+i*38+random.randint(-12,12))
                                 for i in range(11)]
                    })
                play_sfx(sfx_thunder)

        if right_action == "LASER" and prev_right != "LASER":
            if rex_level >= 3 and mana >= 100:
                mana -= 100; laser_active = True
                laser_timer = 180; play_sfx(sfx_laser)

        if laser_timer > 0:
            laser_timer -= 1
            if laser_timer <= 0: laser_active = False

        if shoot_cooldown > 0: shoot_cooldown -= 1
        prev_left  = left_action
        prev_right = right_action

        # Gravity
        if is_jumping:
            rex_vel_y += 0.8; rex.y += int(rex_vel_y)
            if rex.y >= GROUND_Y:
                rex.y = GROUND_Y; is_jumping = False; rex_vel_y = 0

        # Thunder → diệt quái + boss
        for bolt in thunder_bolts[:]:
            bolt["timer"] -= 1
            if bolt["timer"] <= 0: thunder_bolts.remove(bolt); continue
            bx = bolt["x"]
            for enemy in enemies[:]:
                if abs(enemy.x+32 - bx) < 85:
                    add_particles(enemy.x+32, enemy.y+32, YELLOW, 10, 4)
                    enemies.remove(enemy)
                    kills_total += 1; kills_this_map += 1
                    score += 15; map_score += 15
                    mana = min(MAX_MANA, mana+5)
                    combo += 1; combo_timer = 120
            for s in specials[:]:
                if abs(s["x"]+32 - bx) < 85:
                    add_particles(s["x"]+32, s["y"]+32, GOLD, 12, 5)
                    specials.remove(s)
                    kills_total += 1; kills_this_map += 1
                    score += 30; map_score += 30
                    mana = min(MAX_MANA, mana+15)
                    combo += 1; combo_timer = 120
            for boss in bosses[:]:
                if abs(boss["x"]+70 - bx) < 100:
                    boss["health"] -= 2
                    add_particles(boss["x"]+70, boss["y"]+50, YELLOW, 8, 3)
                    if boss["health"] <= 0:
                        add_particles(boss["x"]+70, boss["y"]+50, RED, 20, 6)
                        bosses.remove(boss); boss_dead = True
                        score += 200; map_score += 200
                        health_pickups.append({"x":boss["x"]+50,"y":GROUND_Y,"frame":0})
                        if current_map < 5: game_state = ST_MAPCLEAR

        # Spawn
        if not boss_spawned and kills_this_map >= cfg["kill_target"]:
            bosses.append(make_boss(current_map))
            boss_spawned = True
            enemies.clear(); specials.clear(); spawn_timer = 9999

        if not boss_spawned:
            spawn_timer += 1
            if spawn_timer >= cfg["spawn_delay"]:
                spawn_timer = 0
                if random.random() < 0.12:
                    specials.append({"x":SCREEN_W,"y":random.choice([420,355,290]),"frame":0})
                else:
                    enemies.append(pygame.Rect(SCREEN_W, random.choice([420,355,290]), 65, 65))
                if random.random() < 0.06 and current_hp < 5:
                    health_pickups.append({"x":SCREEN_W,"y":random.choice([420,355,290]),"frame":0})

        # Boss update
        for boss in bosses[:]:
            boss["frame"] += 1
            if boss["health"]/boss["max_health"] <= 0.5 and boss["phase"] == 1:
                boss["phase"] = 2
            spd = cfg["enemy_speed"] + boss["phase"]
            if boss["state"] == "enter":
                boss["x"] -= spd
                if boss["x"] <= SCREEN_W-320: boss["state"] = "attack"; boss["retreat_timer"] = random.randint(130,200)
            elif boss["state"] == "attack":
                boss["y"] = 210 + int(65*math.sin(boss["frame"]*0.05))
                boss["retreat_timer"] -= 1
                if boss["phase"] == 2 and boss["frame"] % 55 == 0:
                    boss["bullets"].append({"x":boss["x"],"y":boss["y"]+55,"spd":6+boss["phase"]})
                if boss["retreat_timer"] <= 0: boss["state"] = "retreat"
            elif boss["state"] == "retreat":
                boss["x"] += spd+2
                if boss["x"] > SCREEN_W+60:
                    boss["state"] = "enter"; boss["x"] = SCREEN_W+10
                    boss["retreat_timer"] = random.randint(130,200)

            for bul in boss["bullets"][:]:
                bul["x"] -= bul["spd"]
                if bul["x"] < -20: boss["bullets"].remove(bul); continue
                if rex.colliderect(pygame.Rect(bul["x"],bul["y"],16,16)) and left_action != "SHIELD":
                    current_hp -= 1; hit_flash = 25; play_sfx(sfx_hit)
                    add_particles(rex.x+45, rex.y+50, RED, 10, 3)
                    if current_hp <= 0: game_state = ST_GAMEOVER
                    if bul in boss["bullets"]: boss["bullets"].remove(bul)

            if rex.colliderect(pygame.Rect(boss["x"],boss["y"],140,115)) and left_action != "SHIELD":
                current_hp -= 1; hit_flash = 25; play_sfx(sfx_hit)
                if current_hp <= 0: game_state = ST_GAMEOVER
                if boss in bosses: bosses.remove(boss)
            if boss["x"] < -200 and boss in bosses: bosses.remove(boss)

        # Enemies
        for enemy in enemies[:]:
            enemy.x -= cfg["enemy_speed"]
            if enemy.x < -80: enemies.remove(enemy); continue
            if rex.colliderect(enemy) and left_action != "SHIELD":
                current_hp -= 1; hit_flash = 25; play_sfx(sfx_hit)
                add_particles(rex.x+45, rex.y+50, RED, 8, 3)
                if current_hp <= 0: game_state = ST_GAMEOVER
                if enemy in enemies: enemies.remove(enemy)

        # Specials
        for s in specials[:]:
            s["x"] -= cfg["enemy_speed"]+2; s["frame"] += 1
            if s["x"] < -80: specials.remove(s); continue
            if rex.colliderect(pygame.Rect(s["x"],s["y"],65,65)) and left_action != "SHIELD":
                current_hp -= 1; hit_flash = 25; play_sfx(sfx_hit)
                if current_hp <= 0: game_state = ST_GAMEOVER
                if s in specials: specials.remove(s)

        # Fireballs
        for proj in projectiles[:]:
            proj.x += 14
            if proj.x > SCREEN_W: projectiles.remove(proj); continue
            hit = False
            for boss in bosses[:]:
                if proj.colliderect(pygame.Rect(boss["x"],boss["y"],140,115)):
                    boss["health"] -= 1; mana = min(MAX_MANA, mana+8)
                    add_particles(proj.x, proj.y, ORANGE, 6, 3)
                    if proj in projectiles: projectiles.remove(proj)
                    if boss["health"] <= 0:
                        add_particles(boss["x"]+70, boss["y"]+55, RED, 25, 6)
                        bosses.remove(boss); boss_dead = True
                        score += 200; map_score += 200
                        health_pickups.append({"x":boss["x"]+50,"y":GROUND_Y,"frame":0})
                        if current_map < 5: game_state = ST_MAPCLEAR
                    hit = True; break
            if not hit and proj in projectiles:
                for s in specials[:]:
                    if proj.colliderect(pygame.Rect(s["x"],s["y"],65,65)):
                        add_particles(s["x"]+32, s["y"]+32, GOLD, 12, 5)
                        specials.remove(s)
                        if proj in projectiles: projectiles.remove(proj)
                        kills_total += 1; kills_this_map += 1
                        score += 30; map_score += 30
                        mana = min(MAX_MANA, mana+15)
                        combo += 1; combo_timer = 120
                        hit = True; break
                if not hit and proj in projectiles:
                    for enemy in enemies[:]:
                        if proj.colliderect(enemy):
                            add_particles(enemy.x+32, enemy.y+32, ORANGE, 8, 4)
                            enemies.remove(enemy)
                            if proj in projectiles: projectiles.remove(proj)
                            kills_total += 1; kills_this_map += 1
                            pts = 10 * max(1, combo//3+1)
                            score += pts; map_score += pts
                            mana = min(MAX_MANA, mana+5)
                            combo += 1; combo_timer = 120
                            break

        # Laser hits
                # Laser hits - Va chạm với laser to + chếch lên
        if laser_active:
            start_x = rex.x + 85
            start_y = rex.y + 48
            thickness = 55          # vùng va chạm rộng (to)

            # Enemy thường
            for enemy in enemies[:]:
                ex = enemy.x + 32
                ey = enemy.y + 32
                dx = ex - start_x
                if dx > 0:
                    # Tính vị trí Y theo đường laser chếch lên
                    expected_y = start_y - dx * 0.14   # 0.14 ≈ góc 8 độ
                    if abs(ey - expected_y) < thickness // 2 + 20:
                        add_particles(ex, ey, RED, 7, 4)
                        enemies.remove(enemy)
                        kills_total += 1
                        kills_this_map += 1
                        score += 12
                        map_score += 12
                        mana = min(MAX_MANA, mana + 4)

            # Special enemy (vàng)
            for s in specials[:]:
                sx = s["x"] + 32
                sy = s["y"] + 32
                dx = sx - start_x
                if dx > 0:
                    expected_y = start_y - dx * 0.14
                    if abs(sy - expected_y) < thickness // 2 + 28:
                        add_particles(sx, sy, GOLD, 12, 5)
                        specials.remove(s)
                        kills_total += 1
                        kills_this_map += 1
                        score += 35
                        map_score += 35
                        mana = min(MAX_MANA, mana + 18)

            # Boss
            for boss in bosses[:]:
                bx = boss["x"] + 70
                by = boss["y"] + 55
                dx = bx - start_x
                if dx > 0:
                    expected_y = start_y - dx * 0.14
                    if abs(by - expected_y) < thickness // 2 + 40:
                        boss["health"] -= 0.5   # tăng sát thương một chút
                        mana = min(MAX_MANA, mana + 1.0)
                        if boss["health"] <= 0:
                            add_particles(bx, by, RED, 30, 8)
                            bosses.remove(boss)
                            boss_dead = True
                            score += 200
                            map_score += 200
                            health_pickups.append({"x": boss["x"]+50, "y": GROUND_Y, "frame":0})
                            if current_map < 5:
                                game_state = ST_MAPCLEAR
        # Health pickups
        for p in health_pickups[:]:
            p["x"] -= cfg["enemy_speed"]; p["frame"] += 1
            if p["x"] < -50: health_pickups.remove(p); continue
            if rex.colliderect(pygame.Rect(p["x"],p["y"],40,40)):
                current_hp = min(5, current_hp+1)
                play_sfx(sfx_pickup)
                add_particles(p["x"]+20, p["y"]+20, RED, 10, 3)
                if p in health_pickups: health_pickups.remove(p)

        # Rex level up
        new_rl = 3 if kills_total >= 25 else 2 if kills_total >= 10 else 1
        if new_rl > rex_level:
            rex_level = new_rl; levelup_timer = 220; sparkle_timer = 220
            play_sfx(sfx_levelup)
            add_particles(rex.x+45, rex.y+50, YELLOW, 25, 6)

    # ════════════════════════════════════════
    #  DRAW
    # ════════════════════════════════════════

    # ── STORY ──
    if game_state == ST_STORY:
        draw_gradient_bg((8,8,20),(20,10,40))
        draw_stars(ticks)
        story_timer += 1

        title = font_big.render("DINO RUN", True, YELLOW)
        screen.blit(title, (SCREEN_W//2 - title.get_width()//2, 50))

        line_idx = min(story_timer//75, len(STORY_LINES)-1)
        for i, line in enumerate(STORY_LINES[:line_idx]):
            alpha = min(255, (story_timer - i*75) * 6)
            s = font_small.render(line, True, LGRAY)
            s.set_alpha(alpha)
            screen.blit(s, (SCREEN_W//2 - s.get_width()//2, 165 + i*42))

        if line_idx < len(STORY_LINES):
            ci   = min((story_timer % 75)*3, len(STORY_LINES[line_idx]))
            cur  = STORY_LINES[line_idx][:ci] + ("_" if ticks%600<300 else "")
            s    = font_small.render(cur, True, WHITE)
            screen.blit(s, (SCREEN_W//2 - font_small.size(STORY_LINES[line_idx])[0]//2, 165+line_idx*42))

        screen.blit(rex_img, (SCREEN_W//2-45, 535))

        if story_timer > 80:
            if ticks % 900 < 450:
                btn = font.render("[ CLICK hoac SPACE de bat dau ]", True, CYAN)
                screen.blit(btn, (SCREEN_W//2 - btn.get_width()//2, 588))

    # ── TUTORIAL ──
    elif game_state == ST_TUTORIAL:
        draw_gradient_bg((10,15,35),(5,25,15))
        draw_stars(ticks)
        pygame.draw.rect(screen, DGREEN, (0,458,SCREEN_W,162))
        pygame.draw.rect(screen, GREEN,  (0,458,SCREEN_W,6))

        # Tutorial Rex demo
        use_ult = "LASER" in tutorial_tested
        screen.blit(rex_ult_img if use_ult else rex_img, (tut_rex.x, tut_rex.y-10))
        if left_action == "SHIELD":
            pygame.draw.circle(screen, (80,160,255), (tut_rex.x+45, tut_rex.y+50), 65, 3)
        for tp in tut_projs:
            screen.blit(fireball_surf, (tp.x, tp.y))

        # Title
        draw_panel(18, 8, 440, 58, (10,10,30),(80,80,150))
        draw_text_shadow(screen, "HUONG DAN DIEU KHIEN", 28, 18, YELLOW, font)

        # Gesture cards — 2 cột tay trái / tay phải
        left_gestures = [
            ("TAY TRAI", "2+ ngon", "JUMP",   CYAN,   "JUMP"   in tutorial_tested),
            ("TAY TRAI", "0 ngon",  "SHIELD", GREEN,  "SHIELD" in tutorial_tested),
        ]
        right_gestures = [
            ("TAY PHAI", "3 ngon", "FIREBALL", ORANGE, "FIREBALL" in tutorial_tested),
            ("TAY PHAI", "4 ngon", "THUNDER",  YELLOW, "THUNDER"  in tutorial_tested),
            ("TAY PHAI", "5 ngon", "LASER",    PURPLE, "LASER"    in tutorial_tested),
        ]

        # Header cột
        draw_panel(18, 72, 240, 30, (0,40,20),(0,150,80))
        screen.blit(font_small.render("TAY TRAI", True, GREEN), (90, 79))
        draw_panel(268, 72, 240, 30, (40,20,0),(150,100,0))
        screen.blit(font_small.render("TAY PHAI", True, ORANGE), (338, 79))

        for i,(hand,fingers,action,col,tested) in enumerate(left_gestures):
            cx,cy,cw,ch = 18, 108+i*112, 240, 100
            draw_panel(cx,cy,cw,ch,
                       (20,40,20) if tested else (30,15,15),
                       (0,200,80) if tested else (60,60,60))
            screen.blit(font_tiny.render(fingers, True, LGRAY), (cx+8,cy+8))
            at = font.render(action, True, col)
            screen.blit(at, (cx+cw//2-at.get_width()//2, cy+38))
            st = font_small.render("✓ OK!" if tested else "Thu di!", True, GREEN if tested else RED)
            if not tested: st.set_alpha(180+int(60*math.sin(ticks*0.004)))
            screen.blit(st, (cx+cw//2-st.get_width()//2, cy+72))

        for i,(hand,fingers,action,col,tested) in enumerate(right_gestures):
            cx,cy,cw,ch = 268, 108+i*112, 240, 100
            draw_panel(cx,cy,cw,ch,
                       (20,40,20) if tested else (30,15,15),
                       (0,200,80) if tested else (60,60,60))
            screen.blit(font_tiny.render(fingers, True, LGRAY), (cx+8,cy+8))
            at = font.render(action, True, col)
            screen.blit(at, (cx+cw//2-at.get_width()//2, cy+38))
            st = font_small.render("✓ OK!" if tested else "Thu di!", True, GREEN if tested else RED)
            if not tested: st.set_alpha(180+int(60*math.sin(ticks*0.004+i)))
            screen.blit(st, (cx+cw//2-st.get_width()//2, cy+72))

        # Webcam
        if cam_frame is not None:
            cf  = cv2.resize(cam_frame, (330,248))
            cf  = cv2.cvtColor(cf, cv2.COLOR_BGR2RGB)
            cfs = pygame.surfarray.make_surface(cf.swapaxes(0,1))
            screen.blit(cfs, (SCREEN_W-350, 68))
            pygame.draw.rect(screen, CYAN, (SCREEN_W-350,68,330,248), 2, border_radius=6)
            screen.blit(font_small.render("CAMERA CUA BAN", True, CYAN), (SCREEN_W-290, 322))

        # Action status
        draw_panel(18, 448, 500, 36, (15,15,35),(60,60,120))
        la_col = {"JUMP":CYAN,"SHIELD":GREEN}.get(left_action, GRAY)
        ra_col = {"FIREBALL":ORANGE,"THUNDER":YELLOW,"LASER":PURPLE}.get(right_action, GRAY)
        screen.blit(font_small.render(f"Tay T: {left_action}", True, la_col), (28,456))
        screen.blit(font_small.render(f"Tay P: {right_action}", True, ra_col), (230,456))

        # Progress bar
        done = len(tutorial_tested)
        draw_panel(18, 490, 500, 26, (15,15,35),(60,60,120))
        draw_bar(22, 495, 492, 16, done, 5, GREEN)
        screen.blit(font_tiny.render(f"Da thu: {done}/5 gestures", True, WHITE), (28,496))

        # Nút bắt đầu
        if done >= 4:
            if ticks % 800 < 400:
                draw_panel(SCREEN_W//2-220,570,440,44,(0,60,0),(0,200,80))
                btn = font.render(">> CLICK DE VAO GAME <<", True, YELLOW)
                screen.blit(btn, (SCREEN_W//2-btn.get_width()//2, 579))
        else:
            screen.blit(font_small.render(f"Thu them {5-done} gesture nua...", True, GRAY),
                        (SCREEN_W//2-120, 580))

    # ── PLAYING / PAUSED ──
    elif game_state in [ST_PLAYING, ST_PAUSED]:
        cfg = MAP_CONFIG[current_map]
        draw_gradient_bg(cfg["bg_top"], cfg["bg_bot"])
        if current_map >= 4: draw_stars(ticks)

        pygame.draw.rect(screen, (34,85,34),  (0,456,SCREEN_W,164))
        pygame.draw.rect(screen, (28,140,28), (0,456,SCREEN_W,7))

        update_draw_particles()

        # Thunder
        for bolt in thunder_bolts:
            for i in range(len(bolt["segs"])-1):
                pygame.draw.line(screen, (180,180,255), bolt["segs"][i], bolt["segs"][i+1], 3)
                pygame.draw.line(screen, WHITE,         bolt["segs"][i], bolt["segs"][i+1], 1)
            fs = pygame.Surface((170,SCREEN_H), pygame.SRCALPHA)
            fs.fill((200,200,255, max(0,int(40*bolt["timer"]/35))))
            screen.blit(fs, (bolt["x"]-85,0))

        # Laser
                # Laser - Siêu to, dày, chếch lên trên
        if laser_active:
            start_x = rex.x + 85
            start_y = rex.y + 42

            laser_length = SCREEN_W - start_x + 150

            for thickness, color, alpha in [
                (92, (255, 15,  30),  175),   # lớp đỏ ngoài cực dày
                (68, (255, 80,  50),  155),   # lớp cam
                (46, (255, 170, 70),  145),   # lớp vàng
                (22, (255, 255, 255), 240)    # lõi trắng sáng chói
            ]:
                ls = pygame.Surface((laser_length, thickness), pygame.SRCALPHA)
                ls.fill((*color, alpha))

                # Xoay chếch lên (9 độ)
                rotated_ls = pygame.transform.rotate(ls, 9)
                rect = rotated_ls.get_rect(center=(start_x + laser_length//2 - 30, start_y - 12))

                screen.blit(rotated_ls, rect.topleft)

        # Rex
        use_ult = (rex_level==3 and mana>=80) or laser_active
        rs = rex_ult_img if use_ult else rex_img
        if sparkle_timer > 0 and ticks%80<40:
            bright = rs.copy()
            bright.fill((60,60,60,0), special_flags=pygame.BLEND_RGBA_ADD)
            screen.blit(bright, (rex.x, rex.y-10))
        else:
            screen.blit(rs, (rex.x, rex.y-10))

        # Shield
        if left_action == "SHIELD":
            r = 65+int(5*math.sin(ticks*0.006))
            pygame.draw.circle(screen, (80,160,255), (rex.x+45,rex.y+50), r, 3)
            ss = pygame.Surface((r*2+10,r*2+10), pygame.SRCALPHA)
            pygame.draw.circle(ss, (80,160,255,30), (r+5,r+5), r)
            screen.blit(ss, (rex.x+45-r-5, rex.y+50-r-5))

        # Boss bullets
        for boss in bosses:
            for bul in boss["bullets"]:
                pygame.draw.circle(screen, RED,    (int(bul["x"]),int(bul["y"])), 9)
                pygame.draw.circle(screen, YELLOW, (int(bul["x"]),int(bul["y"])), 5)

        # Boss
        for boss in bosses:
            screen.blit(boss_img, (boss["x"],boss["y"]))
            hw=150; hf=int(hw*max(0,boss["health"])/boss["max_health"])
            draw_panel(boss["x"]-5, boss["y"]-42, hw+10, 24, (20,0,0),(80,0,0))
            draw_bar(boss["x"], boss["y"]-38, hw, 16, boss["health"], boss["max_health"],
                     RED if boss["phase"]==2 else ORANGE)
            bc = MAP_CONFIG[boss["map_id"]]["boss_color"]
            screen.blit(font_tiny.render(MAP_CONFIG[boss["map_id"]]["boss_name"], True, bc),
                        (boss["x"], boss["y"]-56))
            if boss["phase"]==2:
                p2 = font_tiny.render("!! PHASE 2 !!", True, RED)
                p2.set_alpha(180+int(60*math.sin(ticks*0.008)))
                screen.blit(p2, (boss["x"]+hw//2-p2.get_width()//2, boss["y"]-70))

        for enemy in enemies: screen.blit(enemy_img, (enemy.x,enemy.y))

        for s in specials:
            t2 = enemy_img.copy()
            t2.fill((255,215,0,80), special_flags=pygame.BLEND_RGBA_ADD)
            screen.blit(t2, (s["x"],s["y"]))
            if ticks%500<250:
                pygame.draw.rect(screen, GOLD, (s["x"]-2,s["y"]-2,69,69), 2, border_radius=4)

        for p in health_pickups:
            rh = pygame.transform.rotate(heart_full, (p["frame"]*5)%360)
            rc = rh.get_rect(center=(p["x"]+20,p["y"]+20))
            screen.blit(rh, rc.topleft)

        for proj in projectiles: screen.blit(fireball_surf, (proj.x,proj.y))

        if hit_flash > 0:
            fl = pygame.Surface((SCREEN_W,SCREEN_H), pygame.SRCALPHA)
            fl.fill((220,30,30,int(100*hit_flash/25)))
            screen.blit(fl, (0,0))

        # ── UI Panel ──
        draw_panel(8,8,320,230,(10,10,25),(60,60,100))
        draw_text_shadow(screen, f"SCORE  {score:,}",      18,16,  YELLOW, font)
        draw_text_shadow(screen, f"MAP    {current_map}/5", 18,46,  GREEN,  font)
        rl_col = {1:WHITE,2:CYAN,3:PURPLE}[rex_level]
        draw_text_shadow(screen, f"REX LV.{rex_level}",    18,76,  rl_col, font)

        if not boss_spawned:
            screen.blit(font_small.render(
                f"KILLS  {kills_this_map}/{cfg['kill_target']}", True, GRAY),(18,108))

        screen.blit(font_tiny.render("HP", True, RED), (18,136))
        for i in range(5):
            screen.blit(heart_full if i<current_hp else heart_empty, (42+i*28,131))

        screen.blit(font_tiny.render("MANA", True, CYAN), (18,168))
        draw_bar(60,170,240,14,mana,MAX_MANA,(0,150,255))
        screen.blit(font_tiny.render(f"{int(mana)}/{MAX_MANA}", True, CYAN),(305,166))

        # Action 2 tay
        la_col = {"JUMP":CYAN,"SHIELD":GREEN}.get(left_action,GRAY)
        ra_col = {"FIREBALL":ORANGE,"THUNDER":YELLOW,"LASER":PURPLE}.get(right_action,GRAY)
        screen.blit(font_tiny.render(f"T: {left_action}",  True, la_col),(18,194))
        screen.blit(font_tiny.render(f"P: {right_action}", True, ra_col),(160,194))

        # Webcam
        if cam_frame is not None:
            cf  = cv2.resize(cam_frame,(190,142))
            cf  = cv2.cvtColor(cf,cv2.COLOR_BGR2RGB)
            cfs = pygame.surfarray.make_surface(cf.swapaxes(0,1))
            screen.blit(cfs,(SCREEN_W-200,8))
            pygame.draw.rect(screen,CYAN,(SCREEN_W-200,8,190,142),2,border_radius=4)

        if combo >= 3:
            cs = font_mid.render(f"COMBO  x{combo}!", True, ORANGE)
            cs.set_alpha(200)
            screen.blit(cs,(SCREEN_W//2-cs.get_width()//2,12))

        # Hints
        hints = [("T:0=SHIELD  T:2+=JUMP",GRAY),("P:3=FIREBALL",ORANGE)]
        if rex_level>=2: hints.append(("P:4=THUNDER (30mp)",YELLOW))
        if rex_level>=3: hints.append(("P:5=LASER (100mp)",PURPLE))
        hints.append(("2 tay mo = PAUSE",GRAY))
        draw_panel(SCREEN_W-242,SCREEN_H-len(hints)*26-16,234,len(hints)*26+12,(10,10,25),(50,50,90),180)
        for i,(h,hc) in enumerate(hints):
            screen.blit(font_tiny.render(h,True,hc),(SCREEN_W-234,SCREEN_H-len(hints)*26-8+i*26))

        if levelup_timer > 0:
            bw,bh=560,72
            draw_panel(SCREEN_W//2-bw//2,SCREEN_H//2-bh//2,bw,bh,(20,0,60),(180,0,255),220)
            msgs={2:"REX LEVEL 2!  Chieu THUNDER mo khoa!",
                  3:"REX LEVEL 3!  Chieu LASER mo khoa!"}
            lt = font_mid.render(msgs.get(rex_level,f"REX LEVEL {rex_level}!"), True, YELLOW)
            lt.set_alpha(min(255,levelup_timer*3))
            screen.blit(lt,(SCREEN_W//2-lt.get_width()//2,SCREEN_H//2-lt.get_height()//2))

        if game_state == ST_PAUSED:
            ov = pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
            ov.fill((0,0,0,160)); screen.blit(ov,(0,0))
            draw_panel(SCREEN_W//2-220,SCREEN_H//2-80,440,160,(10,10,30),(100,100,200))
            draw_text_shadow(screen,"PAUSED",SCREEN_W//2-80,SCREEN_H//2-55,WHITE,font_big)
            screen.blit(font_small.render("Mo ca 2 tay de tiep tuc",True,GRAY),
                        (SCREEN_W//2-120,SCREEN_H//2+20))

    # ── MAP CLEAR ──
    elif game_state == ST_MAPCLEAR:
        draw_gradient_bg((5,20,5),(2,10,2))
        draw_stars(ticks)
        bw,bh=600,360
        draw_panel(SCREEN_W//2-bw//2,SCREEN_H//2-bh//2,bw,bh,(10,30,10),(0,200,80),230)
        draw_text_shadow(screen,
            f"MAP {current_map} CLEAR!" if current_map<5 else "CHUC MUNG! YOU WIN!",
            SCREEN_W//2-240,SCREEN_H//2-155,YELLOW,font_big)
        for i,(txt,col) in enumerate([
            (f"Score:     {score:,}", WHITE),
            (f"Quai diet: {kills_this_map}", GREEN),
            (f"Rex Level: {rex_level}", CYAN),
            (f"HP con:    {current_hp}/5", RED),
        ]):
            draw_text_shadow(screen,txt,SCREEN_W//2-185,SCREEN_H//2-72+i*54,col,font_mid)
        if ticks%900<450:
            btn = font.render(
                ">> CLICK de vao MAP tiep theo <<" if current_map<5 else ">> CLICK de choi lai <<",
                True, YELLOW)
            screen.blit(btn,(SCREEN_W//2-btn.get_width()//2,SCREEN_H//2+165))

    # ── GAME OVER ──
    elif game_state == ST_GAMEOVER:
        draw_gradient_bg((20,5,5),(8,2,2))
        draw_stars(ticks)
        bw,bh=600,320
        draw_panel(SCREEN_W//2-bw//2,SCREEN_H//2-bh//2,bw,bh,(30,5,5),(200,0,0),230)
        draw_text_shadow(screen,"GAME OVER",SCREEN_W//2-190,SCREEN_H//2-135,RED,font_big)
        for i,(txt,col) in enumerate([
            (f"Score:     {score:,}", YELLOW),
            (f"Map dat:   {current_map}/5", GREEN),
            (f"Rex Level: {rex_level}", CYAN),
            (f"Kills:     {kills_total}", WHITE),
        ]):
            draw_text_shadow(screen,txt,SCREEN_W//2-185,SCREEN_H//2-62+i*50,col,font_mid)
        if ticks%800<400:
            btn = font.render("Click hoac nhan R de choi lai",True,WHITE)
            screen.blit(btn,(SCREEN_W//2-btn.get_width()//2,SCREEN_H//2+158))

    pygame.display.flip()

pygame.quit()