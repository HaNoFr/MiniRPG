import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import random
import math

LARGEUR = 10
HAUTEUR = 10
TAILLE_CASE = 70

# 0 -> Herbe
# 1 -> Mur
# 2 -> Épée
# 3 -> Monstre 
# 4 -> Potion de soin
carte = [
    [0,0,0,0,0,0,0,3,0,0],
    [0,1,1,0,0,0,0,0,1,0],
    [0,0,0,0,1,0,0,0,1,0],
    [0,1,0,0,1,0,1,0,1,0],
    [0,1,0,0,0,0,1,0,1,0],
    [0,0,0,1,0,0,0,1,0,0],
    [0,0,0,1,0,1,0,0,0,3],
    [0,0,0,1,0,0,0,1,0,0],
    [0,1,1,1,1,0,2,0,4,0],
    [0,0,3,3,0,0,0,3,0,0]
]

player_x, player_y = 0, 0
has_sword = False
selected_player = None
hero_name = ""
last_direction = "down"
hero_hp = 100000
hero_hp_max = 100000
score = 0

monstres = []         
projectiles = []      
jeu_termine = False
vague = 1

root = tk.Tk()
root.title("Questoria")


def load_img(path, size):
    return ImageTk.PhotoImage(Image.open(path).resize(size))

herbe = load_img("herbe.png", (TAILLE_CASE, TAILLE_CASE))
mur = load_img("mur.png", (TAILLE_CASE, TAILLE_CASE))
sword = load_img("sword.png", (TAILLE_CASE, TAILLE_CASE))
enemy_gob = load_img("gobelin.png", (TAILLE_CASE, TAILLE_CASE))
enemy_troll = load_img("troll.png", (TAILLE_CASE, TAILLE_CASE))
enemy_bob = load_img("bob.png", (TAILLE_CASE, TAILLE_CASE))
potion_img = load_img("potion_soin.png", (TAILLE_CASE, TAILLE_CASE))
attack_img = load_img("attack.png", (TAILLE_CASE, TAILLE_CASE))
player_boy = load_img("player_boy.png", (TAILLE_CASE, TAILLE_CASE))
player_boy_sword = load_img("player_boy_sword.png", (TAILLE_CASE, TAILLE_CASE))
player_girl = load_img("player_girl.png", (TAILLE_CASE, TAILLE_CASE))
player_girl_sword = load_img("player_girl_sword.png", (TAILLE_CASE, TAILLE_CASE))
preview_size = TAILLE_CASE * 2
player_boy_preview = load_img("player_boy.png", (preview_size, preview_size))
player_girl_preview = load_img("player_girl.png", (preview_size, preview_size))
logo_img = load_img("logo.png", (400, 300))


boss_img = load_img("boss.png", (int(TAILLE_CASE*1.6), int(TAILLE_CASE*1.6)))

#==================#
# Utilitaires      #   
#==================#
def trouver_case_libre():
    tries = 0
    while True:
        x, y = random.randint(0, LARGEUR-1), random.randint(0, HAUTEUR-1)
        if carte[y][x] == 0 and not (x == player_x and y == player_y) and not any(m['x']==x and m['y']==y for m in monstres):
            return x, y
        tries += 1
        if tries > 200:
            return 0, 0

#==================#
# APPARITION VAGUE #
#==================#
def spawn_vague():
    global monstres, vague
    monstres = []

    is_boss_wave = (vague % 5 == 0)
    if is_boss_wave:
        bx, by = trouver_case_libre()
        boss_hp_base = 800 + (vague // 5 - 1) * 200  
        boss_attaque = 40 + (vague // 5 - 1) * 10
        boss_cooldown = 0
        boss = {
            "x": bx, "y": by,
            "type": "boss",
            "hp": boss_hp_base,
            "max_hp": boss_hp_base,
            "attaque": boss_attaque,
            "vitesse": 1,         
            "cooldown": boss_cooldown,
            "is_boss": True,
            "phase": 1
        }
        monstres.append(boss)

        nb_sbires = 3 + vague // 5
        for _ in range(nb_sbires):
            x, y = trouver_case_libre()
            t = random.choice(["gobelin", "troll", "bob"])
            base_hp = {"gobelin": 80, "troll": 150, "bob": 120}[t]
            monstres.append({
                "x": x, "y": y, "type": t,
                "hp": base_hp + vague * 8,
                "max_hp": base_hp + vague * 8,
                "vitesse": 2 if t=="gobelin" else 1,
                "attaque": 10 if t=="gobelin" else 20 if t=="troll" else 15,
                "cooldown": 0,
                "is_boss": False
            })
    else:
        nb_monstres = 2 + vague * 2
        for _ in range(nb_monstres):
            x, y = trouver_case_libre()
            t = random.choice(["gobelin", "troll", "bob"])
            base_hp = {"gobelin": 80, "troll": 150, "bob": 120}[t]
            monstres.append({
                "x": x, "y": y, "type": t,
                "hp": base_hp + vague * 10,
                "max_hp": base_hp + vague * 10,
                "vitesse": 2 if t=="gobelin" else 1,
                "attaque": 10 if t=="gobelin" else 20 if t=="troll" else 15,
                "cooldown": 0,
                "is_boss": False
            })
    #==================#
    # Spawn Potion     #
    #==================#
    px, py = trouver_case_libre()
    carte[py][px] = 4

#==================#
# IA Monstres      #
#==================#
def deplacement_monstres():
    global monstres, hero_hp, jeu_termine, projectiles, vague

    if jeu_termine:
        return

    directions = [(0,1),(0,-1),(1,0),(-1,0)]

    for m in monstres:
        if m["hp"] <= 0:
            continue

        dx = player_x - m["x"]
        dy = player_y - m["y"]
        dist = math.sqrt(dx*dx + dy*dy)

        # IA boss
        if m.get("is_boss", False):
            boss_range = 6
            if dist <= boss_range:
                if m["cooldown"] <= 0:
                    nb_proj = 5
                    base_dx, base_dy = (dx/dist if dist!=0 else 0, dy/dist if dist!=0 else 0)
                    angle_spread = 0.7 
                    for i in range(nb_proj):
                        offset = (i - nb_proj//2) * (angle_spread / max(1, nb_proj-1))
                        pdx = base_dx*math.cos(offset) - base_dy*math.sin(offset)
                        pdy = base_dx*math.sin(offset) + base_dy*math.cos(offset)
                        projectiles.append({
                            "x": m["x"], "y": m["y"],
                            "dx": pdx, "dy": pdy,
                            "degats": int(m["attaque"] * 0.8),
                            "owner": "boss"
                        })
                    m["cooldown"] = 8  
                else:
                    m["cooldown"] -= 1

                if dist > 1.5 and random.random() < 0.6:
                    nx = m["x"] + (1 if dx>0 else -1 if dx<0 else 0)
                    ny = m["y"] + (1 if dy>0 else -1 if dy<0 else 0)
                    if 0<=nx<LARGEUR and 0<=ny<HAUTEUR and carte[ny][nx]==0 and not any(mon["x"]==nx and mon["y"]==ny and mon is not m for mon in monstres):
                        m["x"], m["y"] = nx, ny

            hp_ratio = m["hp"] / m["max_hp"]
            if hp_ratio < 0.5 and m.get("phase",1) == 1:
                m["phase"] = 2
                m["cooldown"] = max(1, m["cooldown"]-2)

        else:
            sight_range = 5
            if dist < sight_range:
                if m["type"] == "bob" and dist > 1.5:
                    if m["cooldown"] <= 0:
                        projectiles.append({
                            "x": m["x"], "y": m["y"],
                            "dx": dx/dist if dist!=0 else 0,
                            "dy": dy/dist if dist!=0 else 0,
                            "degats": m["attaque"],
                            "owner": "bob"
                        })
                        m["cooldown"] = 5
                    else:
                        m["cooldown"] -= 1
                else:
                    if random.random() < 0.9:  
                        nx = m["x"] + (1 if dx>0 else -1 if dx<0 else 0)
                        ny = m["y"] + (1 if dy>0 else -1 if dy<0 else 0)
                        if 0 <= nx < LARGEUR and 0 <= ny < HAUTEUR and carte[ny][nx] == 0:
                            if not any(mon["x"] == nx and mon["y"] == ny for mon in monstres):
                                m["x"], m["y"] = nx, ny
            else:
                if random.random() < 0.3:
                    rx, ry = random.choice(directions)
                    nx, ny = m["x"] + rx, m["y"] + ry
                    if 0 <= nx < LARGEUR and 0 <= ny < HAUTEUR and carte[ny][nx] == 0:
                        if not any(mon["x"] == nx and mon["y"] == ny for mon in monstres):
                            m["x"], m["y"] = nx, ny

            if m["cooldown"] > 0:
                m["cooldown"] -= 1

        if abs(m["x"] - player_x) + abs(m["y"] - player_y) == 1 and m["hp"] > 0:
            hero_dmg = m["attaque"]
            globals()['hero_hp'] = max(0, globals()['hero_hp'] - hero_dmg)
            effet_degats()
            update_hud()
            if globals()['hero_hp'] <= 0:
                game_over()
                return
    #==================#
    # Projectiles      #
    #==================#
    new_proj = []
    for p in projectiles:
        speed = 0.6 if p.get("owner") != "boss" else 0.8
        p["x"] += p["dx"] * speed
        p["y"] += p["dy"] * speed
        if abs(p["x"] - player_x) < 0.5 and abs(p["y"] - player_y) < 0.5:
            globals()['hero_hp'] = max(0, globals()['hero_hp'] - p["degats"])
            effet_degats()
            update_hud()
            if globals()['hero_hp'] <= 0:
                game_over()
                return
            continue
        if 0 <= int(p["x"]) < LARGEUR and 0 <= int(p["y"]) < HAUTEUR:
            new_proj.append(p)
    projectiles[:] = new_proj

    draw_map()

    if all(m["hp"] <= 0 for m in monstres):
        def start_next():
            global vague
            vague += 1
            show_wave_text()
            spawn_vague()
            update_hud()
            deplacement_monstres()
        root.after(1500, start_next)
    else:
        root.after(800, deplacement_monstres)

#===================#
# Effets / Dessins  #
#===================#
def show_wave_text():
    text_id = hud_canvas.create_text(LARGEUR*TAILLE_CASE//2, 35, text=f"🌊 Vague {vague} !", font=("Arial", 20, "bold"), fill="cyan")
    root.after(1500, lambda: hud_canvas.delete(text_id))

def effet_degats():
    x, y = player_x * TAILLE_CASE, player_y * TAILLE_CASE
    red_flash = canvas.create_rectangle(x, y, x + TAILLE_CASE, y + TAILLE_CASE, fill="red", stipple="gray50")
    root.after(120, lambda: canvas.delete(red_flash))

def draw_map():
    canvas.delete("all")
    for y in range(HAUTEUR):
        for x in range(LARGEUR):
            img = herbe if carte[y][x] != 1 else mur
            canvas.create_image(x*TAILLE_CASE, y*TAILLE_CASE, anchor="nw", image=img)
            if carte[y][x] == 2:
                canvas.create_image(x*TAILLE_CASE, y*TAILLE_CASE, anchor="nw", image=sword)
            elif carte[y][x] == 4:
                canvas.create_image(x*TAILLE_CASE, y*TAILLE_CASE, anchor="nw", image=potion_img)

    for m in monstres:
        if m["hp"] <= 0: continue
        if m.get("is_boss", False):
            canvas.create_image(m["x"]*TAILLE_CASE - int(0.3*TAILLE_CASE), m["y"]*TAILLE_CASE - int(0.3*TAILLE_CASE), anchor="nw", image=boss_img)
            ratio = m["hp"] / m["max_hp"]
            bx = m["x"] * TAILLE_CASE
            by = max(0, m["y"] * TAILLE_CASE - 18)
            canvas.create_rectangle(bx, by, bx + TAILLE_CASE + int(0.6*TAILLE_CASE), by + 8, fill="black")
            canvas.create_rectangle(bx, by, bx + int((TAILLE_CASE + 0.6*TAILLE_CASE) * ratio), by + 8, fill="red")
        else:
            img = enemy_gob if m["type"] == "gobelin" else enemy_troll if m["type"] == "troll" else enemy_bob
            canvas.create_image(m["x"]*TAILLE_CASE, m["y"]*TAILLE_CASE, anchor="nw", image=img)
            ratio = m["hp"]/m["max_hp"]
            color = "green" if ratio>0.6 else "orange" if ratio>0.3 else "red"
            bx, by = m["x"]*TAILLE_CASE, m["y"]*TAILLE_CASE-10
            canvas.create_rectangle(bx, by, bx+TAILLE_CASE, by+8, fill="black")
            canvas.create_rectangle(bx, by, bx+int(TAILLE_CASE*ratio), by+8, fill=color)

    for p in projectiles:
        px = p["x"]*TAILLE_CASE + TAILLE_CASE//2
        py = p["y"]*TAILLE_CASE + TAILLE_CASE//2
        canvas.create_oval(px-6, py-6, px+6, py+6, fill="purple")

    if selected_player == "boy":
        img = player_boy_sword if has_sword else player_boy
    else:
        img = player_girl_sword if has_sword else player_girl
    canvas.create_image(player_x*TAILLE_CASE, player_y*TAILLE_CASE, anchor="nw", image=img)

#==================#
# Commandes Joueur #
#==================#
def move_player(dx, dy):
    global player_x, player_y, last_direction
    if jeu_termine:
        return
    nx, ny = player_x + dx, player_y + dy
    if 0 <= nx < LARGEUR and 0 <= ny < HAUTEUR and carte[ny][nx] != 1:
        if not any(mon["x"] == nx and mon["y"] == ny and mon["hp"] > 0 for mon in monstres):
            player_x, player_y = nx, ny
            last_direction = "right" if dx==1 else "left" if dx==-1 else "down" if dy==1 else "up"
    draw_map()

def pick_item():
    global has_sword, hero_hp
    case = carte[player_y][player_x]
    if case == 2:
        has_sword = True
        carte[player_y][player_x] = 0
    elif case == 4:
        hero_hp = min(hero_hp_max, hero_hp + 40)
        carte[player_y][player_x] = 0
    update_hud()
    draw_map()

def attack():
    global monstres, score
    if not has_sword or jeu_termine:
        return
    dx, dy = 0, 0
    if last_direction == "up": dy = -1
    elif last_direction == "down": dy = 1
    elif last_direction == "left": dx = -1
    elif last_direction == "right": dx = 1
    ax, ay = player_x + dx, player_y + dy
    #====================#
    # Effet Visu Attaque #
    #====================#
    x, y = ax * TAILLE_CASE, ay * TAILLE_CASE
    attack_flash = canvas.create_rectangle(x, y, x + TAILLE_CASE, y + TAILLE_CASE, fill="yellow", stipple="gray50")
    root.after(150, lambda: canvas.delete(attack_flash))

    for m in monstres:
        if m["x"] == ax and m["y"] == ay and m["hp"] > 0:
            m["hp"] -= 40
            if m["hp"] <= 0:
                score += 150 if m.get("is_boss", False) else 100
            break
    update_hud()
    draw_map()

def key_pressed(event):
    if event.keysym == "z": move_player(0, -1)
    elif event.keysym == "s": move_player(0, 1)
    elif event.keysym == "q": move_player(-1, 0)
    elif event.keysym == "d": move_player(1, 0)
    elif event.keysym == "f": pick_item()
    elif event.keysym == "space": attack()

#===========================#
# HUD / Game OVer / Relance #
#===========================#
hud_canvas = None
canvas = None

def update_hud():
    hud_canvas.delete("all")
    hud_canvas.create_text(10, 10, text=f"{hero_name} - Vague {vague}", font=("Arial", 16, "bold"), fill="white", anchor="nw")
    bar_width = 250
    hud_canvas.create_rectangle(10, 30, 10+bar_width, 55, outline="black", width=2)
    ratio = hero_hp / hero_hp_max
    color = "green" if ratio > 0.6 else "orange" if ratio > 0.3 else "red"
    hud_canvas.create_rectangle(10, 30, 10+int(bar_width*ratio), 55, fill=color)
    hud_canvas.create_text(120, 42, text=f"{hero_hp}/{hero_hp_max} PV", font=("Arial", 12, "bold"), fill="white")
    hud_canvas.create_text(300, 40, text=f"Score : {score}", font=("Arial", 14, "bold"), fill="yellow")

    boss = next((m for m in monstres if m.get("is_boss", False) and m["hp"]>0), None)
    if boss:
        total_w = 500
        hud_canvas.create_text(500, 12, text="BOSS", font=("Arial", 12, "bold"), fill="red", anchor="n")
        bx = (LARGEUR*TAILLE_CASE)//2 - total_w//2
        by = 2
        hud_canvas.create_rectangle(bx, by, bx+total_w, by+16, fill="black")
        hud_canvas.create_rectangle(bx, by, bx+int(total_w * (boss["hp"]/boss["max_hp"])), by+16, fill="red")
        hud_canvas.create_text(bx+total_w//2, by+8, text=f"{boss['hp']} / {boss['max_hp']} PV", fill="white")

def game_over():
    global jeu_termine
    jeu_termine = True
    overlay = tk.Frame(root, bg="black")
    overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
    tk.Label(overlay, text="💀 GAME OVER 💀", fg="red", bg="black", font=("Arial", 40, "bold")).pack(pady=80)
    tk.Label(overlay, text=f"{hero_name} est tombé au combat...", fg="white", bg="black", font=("Arial", 18)).pack(pady=20)
    tk.Button(overlay, text="Rejouer", font=("Arial", 20), command=lambda:[overlay.destroy(), relancer_jeu()]).pack(pady=20)
    tk.Button(overlay, text="Quitter", font=("Arial", 20), command=root.destroy).pack(pady=10)

def relancer_jeu():
    global hero_hp, player_x, player_y, has_sword, monstres, jeu_termine, vague, score
    hero_hp = hero_hp_max
    player_x, player_y = 0, 0
    has_sword = False
    score = 0
    vague = 1
    jeu_termine = False
    spawn_vague()
    update_hud()
    deplacement_monstres()
    draw_map()

#===================#
# Menus / Démarages #
#===================#
def start_menu():
    menu_frame.pack(fill="both", expand=True)

def show_character_selection():
    menu_frame.pack_forget()
    select_frame.pack(fill="both", expand=True)

def validate_and_start():
    global hero_name
    hero_name = name_entry.get().strip()
    if not selected_player:
        messagebox.showerror("Erreur", "Choisis un héros !")
        return
    if not hero_name:
        messagebox.showerror("Erreur", "Entre un nom pour ton héros !")
        return
    start_game()

def start_game():
    global canvas, hud_canvas
    select_frame.pack_forget()
    hud_canvas = tk.Canvas(root, width=LARGEUR*TAILLE_CASE, height=70, bg="gray20", highlightthickness=0)
    hud_canvas.pack()
    update_hud()
    canvas = tk.Canvas(root, width=LARGEUR*TAILLE_CASE, height=HAUTEUR*TAILLE_CASE)
    canvas.pack()
    root.bind("<Key>", key_pressed)
    spawn_vague()
    draw_map()
    deplacement_monstres()

#==================#
# Interfaces       # 
#==================#
menu_frame = tk.Frame(root)
logo_label = tk.Label(menu_frame, image=logo_img)
logo_label.pack(pady=20)
play_button = tk.Button(menu_frame, text="Jouer", font=("Arial", 18), command=show_character_selection)
play_button.pack()
start_menu()

select_frame = tk.Frame(root)
title_label = tk.Label(select_frame, text="Choisis ton personnage :", font=("Arial", 18))
title_label.pack(pady=10)
selection_content = tk.Frame(select_frame)
selection_content.pack(expand=True)
preview_label = tk.Label(selection_content)
preview_label.pack(side="left", padx=100)

def choose_boy():
    global selected_player
    selected_player = "boy"
    preview_label.config(image=player_boy_preview)

def choose_girl():
    global selected_player
    selected_player = "girl"
    preview_label.config(image=player_girl_preview)

buttons_frame = tk.Frame(selection_content)
buttons_frame.pack(side="right", padx=100)
boy_button = tk.Button(buttons_frame, text="Garçon", font=("Arial", 16), command=choose_boy, width=12)
girl_button = tk.Button(buttons_frame, text="Fille", font=("Arial", 16), command=choose_girl, width=12)
name_label = tk.Label(buttons_frame, text="Nom du héros :", font=("Arial", 14))
name_entry = tk.Entry(buttons_frame, font=("Arial", 14), width=14)
validate_button = tk.Button(buttons_frame, text="Valider", font=("Arial", 18), command=validate_and_start, width=12)

boy_button.pack(pady=10)
girl_button.pack(pady=10)
name_label.pack(pady=5)
name_entry.pack(pady=5)
validate_button.pack(pady=20)

#==================#
# Lancement Jeux   #
#==================#
root.mainloop()
