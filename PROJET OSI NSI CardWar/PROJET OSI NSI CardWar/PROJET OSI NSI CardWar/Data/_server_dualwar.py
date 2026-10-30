"""
╔════════════════════════════╗
║      PROJET OSI SERVER     ║
╚════════════════════════════╝
"""
import _messagekind_dualwar
import socket
import datetime
import time
import pickle
import numpy as np
import _id_card_dualwar as idc

# -------------------
# CONFIG PARTIE
# -------------------
ligne  = 3
colonne = 10

p1_grid = np.zeros([ligne, colonne], dtype=int)
p2_grid = np.zeros([ligne, colonne], dtype=int)

current_turn  = 1      # id du joueur qui joue (1 ou -1)
p1_rounds_won = 0
p2_rounds_won = 0
ROUNDS_TO_WIN = 2
p1_passed     = False
p2_passed     = False

#FIXME: SECURIZE (TYPECHECK, SANITIZE) SOCKET INPUTS
#FIXME: CLOSE CLIENT CONNECTIONS BEFORE EXIT


# -------------------
# CONNEXION
# -------------------
class Connection():
    connections_counter = 1

    def __init__(self, sock, addr):
        self.socket        = sock
        self.address       = addr
        self.pseudo        = None
        self.hand          = []    # deck restant côté serveur
        self.discard       = []    # défausse
        self.id            = Connection.connections_counter
        Connection.connections_counter *= -1
        self.send_buffer   = []
        self.recv_buffer   = []
        self.to_be_deleted = False
        print("NEW connexion from", self.address)

    def push_send_buffer(self, code, payload):
        data = pickle.dumps({"code": int(code), "payload": payload})
        self.send_buffer.append(len(data).to_bytes(4, 'big') + data)


# -------------------
# SERVEUR
# -------------------
class Server_App():

    def __init__(self):
        self.socket          = None
        self.connections     = []
        self.last_send_time  = 0
        self._last_played_id = None
        # Modificateurs de score par joueur
        self._multipliers  = {1: {}, -1: {}}           # pouvoir 2 : ×2 par copie
        self._line_bonus   = {1: [0,0,0], -1: [0,0,0]} # pouvoir 3 : +1 par ligne
        self._line_double  = {1: [False,False,False], -1: [False,False,False]}  # pouvoir 4 : ×2 ligne
        self._pending_revive = {1: None, -1: None}      # pouvoir 5 : carte à rajouter en main

    def init_socket(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setblocking(False)
        self.socket.bind(('0.0.0.0', 9999))
        self.socket.listen()
        print('Server listening...')

    # -------------------
    # RESEAU
    # -------------------
    def accept_connections(self):
        try:
            while 1:
                sock, addr = self.socket.accept()
                sock.setblocking(False)
                conn = Connection(sock, addr)
                self.connections.append(conn)
                # Envoie l'état actuel au nouveau joueur
                conn.push_send_buffer(5,  conn.id)
                conn.push_send_buffer(4,  self.get_main_update_message())
                conn.push_send_buffer(8,  current_turn)
                conn.push_send_buffer(10, {'1': p1_rounds_won, '-1': p2_rounds_won})
        except BlockingIOError:
            return

    def send_data(self):
        for conn in self.connections:
            try:
                for msg in conn.send_buffer:
                    conn.socket.sendall(msg)
                conn.send_buffer[:] = []
            except BlockingIOError:
                pass
            except (BrokenPipeError, ConnectionResetError):
                conn.to_be_deleted = True

    def recv_data(self):
        for conn in self.connections:
            try:
                while 1:
                    chunk = conn.socket.recv(2**18)
                    if len(chunk) > 0:
                        while len(chunk) >= 4:
                            length = int.from_bytes(chunk[:4], 'big')
                            if len(chunk) < 4 + length:
                                break
                            conn.recv_buffer.append(chunk[4:4+length])
                            chunk = chunk[4+length:]
                    else:
                        break
            except BlockingIOError:
                continue
            except (BrokenPipeError, ConnectionResetError):
                conn.to_be_deleted = True

    def cleanup_connections(self):
        for conn in self.connections:
            if conn.to_be_deleted:
                print("Close connexion with", conn.address)
                conn.socket.close()
        self.connections = [c for c in self.connections if not c.to_be_deleted]

    def communicate(self):
        self.accept_connections()
        self.send_data()
        self.cleanup_connections()
        self.recv_data()

    def broadcast(self, code, payload):
        for conn in self.connections:
            conn.push_send_buffer(code, payload)

    def handle_input_msg(self, conn, msg):
        msg  = pickle.loads(msg)
        code = int(msg['code'])
        if code not in _messagekind_dualwar.MSGS:
            return
        #FIXME: vérifier que "command" est bien une méthode de Server_App
        getattr(self, _messagekind_dualwar.MSGS[code])(conn, msg['payload'])

    # -------------------
    # GAMEPLAY — utilitaires
    # -------------------
    def get_main_update_message(self):
        return {'1': p1_grid, '-1': p2_grid}

    def broadcast_main_grid(self):
        self.broadcast(4, self.get_main_update_message())

    def _next_turn(self):
        global current_turn
        # Si un joueur a déjà passé, le tour reste sur celui qui n'a pas passé
        if p1_passed:
            current_turn = -1
        elif p2_passed:
            current_turn = 1
        else:
            current_turn *= -1  # alternance normale
        self.broadcast(8, current_turn)

    def _score_grid(self, grid, player_id):
        """Calcule le score total et par ligne d'une grille, en tenant compte des modificateurs."""
        scores_par_ligne = []
        for row in range(grid.shape[0]):
            score_ligne = 0
            for col in range(grid.shape[1]):
                card_id = grid[row, col]
                if card_id != 0:
                    card = idc.CARDS.get(card_id)
                    if card:
                        base = card["puissance"]
                        base += self._line_bonus[player_id][row]              # pouvoir 3
                        mult  = self._multipliers[player_id].get(card_id, 1)  # pouvoir 2
                        score_ligne += base * mult
            if self._line_double[player_id][row]:   # pouvoir 4
                score_ligne *= 2
            scores_par_ligne.append(score_ligne)
        return sum(scores_par_ligne), scores_par_ligne

    def _resolve_round(self):
        """Calcule le vainqueur du round, met à jour les scores et reset le plateau."""
        global p1_passed, p2_passed, p1_rounds_won, p2_rounds_won
        global p1_grid, p2_grid, current_turn

        score1, lignes1 = self._score_grid(p1_grid, 1)
        score2, lignes2 = self._score_grid(p2_grid, -1)
        print(f"Score J1 : {score1} {lignes1}")
        print(f"Score J2 : {score2} {lignes2}")

        if score1 > score2:
            p1_rounds_won += 1
            print("Joueur 1 gagne le round !")
        elif score2 > score1:
            p2_rounds_won += 1
            print("Joueur 2 gagne le round !")
        else:
            print("Egalité du round !")

        self.broadcast(10, {'1': p1_rounds_won, '-1': p2_rounds_won})

        # Vérification victoire finale
        if p1_rounds_won >= ROUNDS_TO_WIN:
            winner = next((c.pseudo for c in self.connections if c.id == 1), "Joueur 1")
            self.broadcast(11, winner)
            return
        if p2_rounds_won >= ROUNDS_TO_WIN:
            winner = next((c.pseudo for c in self.connections if c.id == -1), "Joueur 2")
            self.broadcast(11, winner)
            return

        # Défausser toutes les cartes du plateau (sauf in-reanimables, pouvoir 6)
        for conn in self.connections:
            grid = p1_grid if conn.id == 1 else p2_grid
            for row in range(grid.shape[0]):
                for col in range(grid.shape[1]):
                    card_id = int(grid[row, col])
                    if card_id != 0:
                        card = idc.CARDS.get(card_id)
                        if card and card["pouvoir"] != 6:
                            conn.discard.append(card_id)

        # Reset plateau et modificateurs pour le prochain round
        p1_grid[:]   = 0
        p2_grid[:]   = 0
        p1_passed    = False
        p2_passed    = False
        current_turn = 1
        self._multipliers  = {1: {}, -1: {}}
        self._line_bonus   = {1: [0,0,0], -1: [0,0,0]}
        self._line_double  = {1: [False,False,False], -1: [False,False,False]}
        self.broadcast_main_grid()
        self.broadcast(8, current_turn)

    # -------------------
    # GAMEPLAY — pouvoirs
    # -------------------
    def _apply_power(self, conn, played_card, row, current_hand):
        """Dispatch vers le bon pouvoir selon l'id de la carte jouée."""
        self._last_played_id = played_card[0]
        pouvoir = played_card[4]

        if   pouvoir == 1: self._pouvoir_saboteur(conn)
        elif pouvoir == 2: self._pouvoir_multiplicateur(conn)
        elif pouvoir == 3: self._pouvoir_line_boost(conn, row)
        elif pouvoir == 4: self._pouvoir_line_double(conn, row)
        elif pouvoir == 5: self._pouvoir_revive(conn)
        elif pouvoir == 6: pass   # in-reanimable : passif, rien à faire à la pose
        elif pouvoir == 7: current_hand = self._pouvoir_appel_copies(conn, row, current_hand)

        return current_hand

    def _pouvoir_saboteur(self, conn):
        """Détruit la carte adverse la plus forte (sauf in-reanimables)."""
        adv_grid = p2_grid if conn.id == 1 else p1_grid
        best_puissance = -1
        best_pos       = None

        for row in range(adv_grid.shape[0]):
            for col in range(adv_grid.shape[1]):
                card_id = adv_grid[row, col]
                if card_id != 0:
                    card = idc.CARDS.get(card_id)
                    if card and card["pouvoir"] != 6 and card["puissance"] > best_puissance:
                        best_puissance = card["puissance"]
                        best_pos       = (row, col)

        if best_pos:
            adv_conn = next((c for c in self.connections if c.id != conn.id), None)
            if adv_conn:
                adv_conn.discard.append(int(adv_grid[best_pos[0], best_pos[1]]))
            adv_grid[best_pos[0], best_pos[1]] = 0
            print(f"Saboteur ! Carte {best_puissance}pts détruite en {best_pos}")
        else:
            print("Saboteur : aucune cible valide.")

    def _pouvoir_multiplicateur(self, conn):
        """×2 de puissance par copie du même id déjà posée sur le terrain."""
        grid    = p1_grid if conn.id == 1 else p2_grid
        card_id = self._last_played_id
        count   = sum(1 for row in range(grid.shape[0])
                        for col in range(grid.shape[1])
                        if grid[row, col] == card_id)
        multiplier = 2 ** (count - 1)  # 1 carte=×1, 2 cartes=×2, 3=×4...
        self._multipliers[conn.id][card_id] = multiplier
        print(f"Multiplicateur : {count} copies → ×{multiplier}")

    def _pouvoir_line_boost(self, conn, row):
        """+1 de puissance à toutes les cartes de la ligne."""
        self._line_bonus[conn.id][row] += 1
        print(f"Line boost ! Ligne {row} joueur {conn.id} : +{self._line_bonus[conn.id][row]}")

    def _pouvoir_line_double(self, conn, row):
        """×2 du score de toute la ligne."""
        self._line_double[conn.id][row] = True
        print(f"Line double ! Ligne {row} joueur {conn.id} ×2")

    def _pouvoir_revive(self, conn):
        """Remet la carte défaussée la plus forte dans la main au prochain coup."""
        print(f"[REVIVE] défausse joueur {conn.id} : {conn.discard}")
        if not conn.discard:
            print("[REVIVE] défausse vide, abandon.")
            return

        best_id = max(conn.discard,
                      key=lambda cid: idc.CARDS.get(cid, {}).get("puissance", 0))
        card = idc.CARDS.get(best_id)
        if card is None:
            print(f"[REVIVE] id={best_id} introuvable dans idc.CARDS !")
            return

        conn.discard.remove(best_id)
        new_card = [int(best_id), card["sprite"], 1, card["puissance"], card["pouvoir"]]
        self._pending_revive[conn.id] = new_card
        print(f"[REVIVE] en attente : {new_card}")

    def _pouvoir_appel_copies(self, conn, row, current_hand):
        """Place toutes les copies du même id (main + deck) sur la même ligne."""
        grid    = p1_grid if conn.id == 1 else p2_grid
        card_id = self._last_played_id

        # La carte jouée est déjà retirée de current_hand
        copies_main = [c for c in current_hand if c[0] == card_id]
        copies_deck = [c for c in conn.hand    if c[0] == card_id]

        new_hand     = current_hand[:]
        placed_count = 0

        for card in copies_main + copies_deck:
            for col in range(colonne):
                if grid[row, col] == 0:
                    grid[row, col] = card_id
                    placed_count  += 1
                    if card in new_hand:
                        new_hand.remove(card)
                    elif card in conn.hand:
                        conn.hand.remove(card)
                    break

        print(f"Appel ! {placed_count} copies de {card_id} placées.")
        return new_hand

    # -------------------
    # GAMEPLAY — messages reçus
    # -------------------
    def pseudo(self, conn, payload):
        conn.pseudo = payload
        print(f"{conn.address} → pseudo : {conn.pseudo}")

    def init_deck(self, conn, payload):
        """Reçoit le deck complet, distribue les 10 premières cartes comme main."""
        conn.hand  = payload
        hand_drawn = conn.hand[:10]
        conn.hand  = conn.hand[10:]
        conn.push_send_buffer(7, hand_drawn)
        print(f"Main envoyée à {conn.pseudo} : {hand_drawn}")

    def click(self, conn, payload):
        """Pose une carte sur le plateau après validation."""
        # Refus si le joueur a déjà passé le round
        if (p1_passed if conn.id == 1 else p2_passed):
            conn.push_send_buffer(7, payload['current_hand'])
            return
        # Refus si ce n'est pas son tour
        if conn.id != current_turn:
            conn.push_send_buffer(7, payload['current_hand'])
            return

        played_card = payload['ply_card']
        grid        = p1_grid if conn.id == 1 else p2_grid
        row         = played_card[2] - 1

        # Cherche la première colonne libre sur la ligne
        placed = False
        for col in range(colonne):
            if grid[row, col] == 0:
                grid[row, col] = played_card[0]
                placed = True
                break

        if placed:
            new_hand = payload['current_hand'][:]
            new_hand.remove(played_card)
            new_hand = self._apply_power(conn, played_card, row, new_hand)
            # Ajouter la carte revivée si en attente
            if self._pending_revive.get(conn.id):
                new_hand.append(self._pending_revive.pop(conn.id))
            conn.push_send_buffer(7, new_hand)
            self.broadcast_main_grid()
            self._next_turn()
        else:
            # Ligne pleine → annule, renvoie la main inchangée
            conn.push_send_buffer(7, payload['current_hand'])
            print(f"Ligne {played_card[2]} pleine pour joueur {conn.id} !")

    def endturn(self, conn, payload):
        """Passe le tour sans abandonner le round."""
        if (p1_passed if conn.id == 1 else p2_passed):
            return
        if conn.id != current_turn:
            return
        self._next_turn()

    def pass_round(self, conn, payload):
        """Abandonne le round. Résout si les deux ont passé."""
        global p1_passed, p2_passed
        if conn.id == 1:
            p1_passed = True
        else:
            p2_passed = True
        print(f"Joueur {conn.id} passe le round. p1={p1_passed} p2={p2_passed}")
        if p1_passed and p2_passed:
            self._resolve_round()
        else:
            self._next_turn()  # l'autre reprend la main

    def datetime(self, conn, payload):
        pass  # message debug serveur → client, rien à faire côté serveur

    def main_grid(self, conn, payload):
        pass  # broadcast only, jamais reçu par le serveur

    # -------------------
    # BOUCLE PRINCIPALE
    # -------------------
    def app_loop(self):
        now = time.time()
        if now - self.last_send_time > 5:  # ping toutes les 5 secondes (debug)
            for conn in self.connections:
                conn.push_send_buffer(3, str(datetime.datetime.now()))
            self.last_send_time = now

        for conn in self.connections:
            for input_msg in conn.recv_buffer:
                self.handle_input_msg(conn, input_msg)
            conn.recv_buffer[:] = []


def _main():
    app = Server_App()
    app.init_socket()
    while 1:
        app.app_loop()
        app.communicate()


if __name__ == '__main__':
    _main()