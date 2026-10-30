"""
╔════════════════════════════╗
║      PROJET OSI CLIENT     ║
╚════════════════════════════╝
"""
import pygame
import numpy as np
import random as rd
import _client_dualwar
import _id_card_dualwar as idc
import _start

pygame.init()

# -------------------
# CONFIG
# -------------------
WIDTH  = 1280
HEIGHT = 720

CARD_W = 64
CARD_H = 96
GRID_X = 32
GRID_Y = 32
GAP    = 2

FONT_UI   = pygame.font.SysFont(None, 32)
FONT_BIG  = pygame.font.SysFont(None, 72)
FONT_MED  = pygame.font.SysFont(None, 36)

# -------------------
# ETAT DE JEU
# -------------------
ply_grid         = np.zeros([1, 1], dtype=int)
adv_grid         = np.zeros([1, 1], dtype=int)
my_id            = None
current_turn     = None
my_score         = 0
adv_score        = 0
i_passed         = False   # le joueur local a-t-il passé le round ?
game_over_winner = None    # None = partie en cours, sinon pseudo du gagnant
hand             = []
_img_cache       = {}      # cache sprites pour éviter rechargement chaque frame

deck = idc.deck_sud
rd.shuffle(deck)

# -------------------
# PYGAME INIT
# -------------------
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Dualwar")
clock  = pygame.time.Clock()


# -------------------
# CLASSES
# -------------------
class Button:
    def __init__(self, x, y, image):
        self.image   = image
        self.rect    = self.image.get_rect(topleft=(x, y))
        self.clicked = False

    def update(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.clicked = True

    def draw(self, surface):
        surface.blit(self.image, self.rect)


def make_button(x, y, w, h, text):
    """Crée un bouton coloré avec du texte centré."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(surf, (100, 60, 60), (0, 0, w, h), border_radius=6)
    lbl  = pygame.font.SysFont(None, 28).render(text, True, (255, 255, 255))
    surf.blit(lbl, (w // 2 - lbl.get_width() // 2, h // 2 - lbl.get_height() // 2))
    return Button(x, y, surf)


# -------------------
# BOUTONS
# -------------------
button_quit = Button(20, 20, pygame.image.load("ressources/btnquit.png").convert_alpha())
button_pass = make_button(WIDTH - 190, 20, 170, 44, "Passer le round")


# -------------------
# FONCTIONS AFFICHAGE
# -------------------
def get_card_img(card_id):
    """Charge et met en cache le sprite d'une carte depuis son id."""
    if card_id not in _img_cache:
        card = idc.CARDS.get(card_id)
        if card:
            _img_cache[card_id] = pygame.transform.scale(
                pygame.image.load(card["sprite"]).convert_alpha(), (CARD_W, CARD_H)
            )
        else:
            # sprite gris de remplacement si la carte est inconnue
            surf = pygame.Surface((CARD_W, CARD_H))
            surf.fill((80, 80, 80))
            _img_cache[card_id] = surf
    return _img_cache[card_id]


def get_score_display(grid):
    """Calcule le score affiché par ligne (sans modificateurs serveur)."""
    scores = []
    for row in range(grid.shape[0]):
        s = 0
        for col in range(grid.shape[1]):
            card_id = grid[row, col]
            if card_id != 0:
                card = idc.CARDS.get(card_id)
                if card:
                    s += card["puissance"]
        scores.append(s)
    return scores


def draw_grids():
    """
    Affiche les deux plateaux.
    Grille adverse inversée (ligne 0 en bas) pour l'effet de confrontation.
    """
    nb_lignes   = ply_grid.shape[0]
    nb_cols     = ply_grid.shape[1]
    grid_h      = nb_lignes * (CARD_H + GAP)
    adv_start_y = GRID_Y
    ply_start_y = GRID_Y + grid_h + 16   # 16px séparateur entre les deux grilles
    score_x     = GRID_X + nb_cols * (CARD_W + GAP) + 8  # score à droite de la grille

    adv_scores = get_score_display(adv_grid)
    ply_scores = get_score_display(ply_grid)

    # Grille adverse : ligne 0 en bas (face à ply ligne 0)
    for row in range(nb_lignes):
        y = adv_start_y + (nb_lignes - 1 - row) * (CARD_H + GAP)
        for col in range(nb_cols):
            x   = GRID_X + col * (CARD_W + GAP)
            val = adv_grid[row, col]
            if val != 0:
                screen.blit(get_card_img(val), (x, y))
            else:
                pygame.draw.rect(screen, (60,60,60), (x,y,CARD_W,CARD_H), 1, border_radius=4)
        txt = FONT_UI.render(str(adv_scores[row]), True, (220, 120, 120))
        screen.blit(txt, (score_x, y + CARD_H//2 - txt.get_height()//2))

    # Grille joueur : ordre normal
    for row in range(nb_lignes):
        y = ply_start_y + row * (CARD_H + GAP)
        for col in range(nb_cols):
            x   = GRID_X + col * (CARD_W + GAP)
            val = ply_grid[row, col]
            if val != 0:
                screen.blit(get_card_img(val), (x, y))
            else:
                pygame.draw.rect(screen, (60,60,60), (x,y,CARD_W,CARD_H), 1, border_radius=4)
        txt = FONT_UI.render(str(ply_scores[row]), True, (120, 220, 120))
        screen.blit(txt, (score_x, y + CARD_H//2 - txt.get_height()//2))


def draw_hand(clk):
    """
    Affiche la main du joueur en bas de l'écran.
    La carte survolée est agrandie. Le clic envoie la carte au serveur.
    Retourne (sized_up, card_id, su_pos).
    """
    n      = len(hand)
    c_y    = 590
    card_w = 96

    spacing = min(card_w, (800 - card_w) / (n - 1)) if n > 1 else 0
    total_w = card_w + (n - 1) * spacing
    start_x = 64 + (800 - total_w) / 2

    sized_up = None
    su_pos   = None
    card_id  = None

    for i in range(n):
        c_spr = get_card_img(hand[i][0])

        # Assombrir les cartes si le joueur a passé le round
        if i_passed:
            c_spr = c_spr.copy()
            dark  = pygame.Surface(c_spr.get_size(), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 150))
            c_spr.blit(dark, (0, 0))

        x    = start_x + i * spacing
        rect = c_spr.get_rect(topleft=(x, c_y))
        screen.blit(c_spr, rect)

        if rect.collidepoint(pygame.mouse.get_pos()):
            sized_up = c_spr
            card_id  = i
            su_pos   = sized_up.get_rect(topleft=(x - 24, c_y - 96))

    if sized_up and not i_passed:
        screen.blit(pygame.transform.scale(sized_up, (128, 192)), su_pos)
        if clk:
            sock.push_send_buffer(1, {
                'ply_card':     hand[card_id],
                'choosed_card': -1,
                'current_hand': hand[:]
            })


def draw_game_over():
    """Affiche le bandeau de fin de partie par dessus tout le reste."""
    # Fond semi-transparent
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))

    # Bandeau central
    bw, bh = 600, 200
    bx     = WIDTH  // 2 - bw // 2
    by     = HEIGHT // 2 - bh // 2
    pygame.draw.rect(screen, (40, 40, 40),   (bx, by, bw, bh), border_radius=16)
    pygame.draw.rect(screen, (200, 180, 50), (bx, by, bw, bh), 3, border_radius=16)

    is_me = (game_over_winner == sock.pseudo)
    msg1  = "Victoire !" if is_me else "Défaite..."
    col1  = (100, 220, 100) if is_me else (220, 80, 80)
    msg2  = f"{game_over_winner} remporte la partie !"

    t1 = FONT_BIG.render(msg1, True, col1)
    t2 = FONT_MED.render(msg2, True, (200, 200, 200))
    screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, by + 40))
    screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, by + 130))

    # Bouton quit toujours accessible
    button_quit.draw(screen)


def draw(clk):
    screen.fill((30, 30, 30))
    draw_grids()

    # Score rounds
    score_txt = FONT_UI.render(f"Rounds  Toi: {my_score}  Adv: {adv_score}", True, (200, 200, 200))
    screen.blit(score_txt, (WIDTH // 2 - score_txt.get_width() // 2, 4))

    # Indicateur de tour
    if current_turn is not None and my_id is not None:
        msg = "Ton tour !" if current_turn == my_id else "Tour adversaire"
        col = (100, 220, 100) if current_turn == my_id else (220, 100, 100)
        screen.blit(FONT_UI.render(msg, True, col),
                    (WIDTH // 2 - FONT_UI.size(msg)[0] // 2, HEIGHT - 40))

    # Bouton pass round (grisé si déjà passé)
    if i_passed:
        grey = pygame.Surface(button_pass.image.get_size(), pygame.SRCALPHA)
        grey.fill((0, 0, 0, 130))
        screen.blit(button_pass.image, button_pass.rect)
        screen.blit(grey, button_pass.rect)
    else:
        button_pass.draw(screen)

    draw_hand(clk)
    button_quit.draw(screen)

    # Bandeau game over par dessus tout si la partie est terminée
    if game_over_winner is not None:
        draw_game_over()

    pygame.display.flip()


def update(events, run):
    global i_passed
    card_clicked = False

    for event in events:
        button_quit.update(event)
        if game_over_winner is None:   # bloquer les actions si game over
            button_pass.update(event)
        if event.type == pygame.MOUSEBUTTONDOWN:
            card_clicked = True

    if button_quit.clicked:
        return False
    if button_pass.clicked and not i_passed and game_over_winner is None:
        button_pass.clicked = False
        i_passed = True
        sock.push_send_buffer(9, {})   # passe le round

    draw(card_clicked if game_over_winner is None else False)
    return True


# -------------------
# MAIN LOOP
# -------------------
sock = _client_dualwar.Client_App(_start.ip)
sock.init_socket()
sock.pseudo = _start.Pseudo
sock.push_send_buffer(0, sock.pseudo)
sock.push_send_buffer(6, deck)

running = True
while running:

    sock.communicate()

    for recv_msg in sock.read_recv_buffer():
        code = recv_msg['code']

        if code == 5:
            my_id = recv_msg['payload']
            print(f"Mon id : {my_id}")

        elif code == 4 and my_id is not None:
            ply_grid = recv_msg['payload'][str(my_id)]
            adv_grid = recv_msg['payload'][str(-my_id)]

        elif code == 7:
            hand[:] = recv_msg['payload']

        elif code == 8:
            current_turn = recv_msg['payload']

        elif code == 10:
            # Nouveau round → réinitialise le flag passé
            i_passed  = False
            my_score  = recv_msg['payload'][str(my_id)]  if my_id else 0
            adv_score = recv_msg['payload'][str(-my_id)] if my_id else 0

        elif code == 11:
            game_over_winner = recv_msg['payload']

    events = pygame.event.get()
    for event in events:
        if event.type == pygame.QUIT:
            running = False
        # Touches debug
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_a and hand:
                hand.pop()
            if event.key == pygame.K_q and len(hand) < 15:
                hand.append([2, "ressources/deck_sud/mercenairesud.png", 1, 3, 0])

    running = update(events, running)
    clock.tick(60)

pygame.quit()