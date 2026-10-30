# carte [id, spr, rank, power, pouv]
# _id_card_dualwar.py
# id 0 = case vide, ne pas mettre dans le dict

# --- Pouvoir : 
    # -< 0 = rien, nada, nothing....
    # -> 1 = DESTRUCTION INTERSPATIAL !!!!! (pouvoir "sabotage")
    # -< 2 = Boost de puissance par nombre de meme carte placé sur notre terrain
    # -> 3 = Boost de +1 sur toute la ligne
    # -< 4 = Boost de x2 sur toute la ligne
    # -> 5 = revive une carte (la remets dans la main)
    # -< 6 = Non-reanimable + non suprimable aussi
    # -> 7 = Appel des autres cartes contenus dans le deck et/ou la main
CARDS = {
    1: {"sprite": "ressources/deck_sud/chevalierrsud.png","puissance": 3, "pouvoir": 0},
    2: {"sprite": "ressources/deck_sud/mercenairesud.png","puissance": 3, "pouvoir": 2},
    3: {"sprite": "ressources/deck_sud/saboteur.png","puissance": 1, "pouvoir": 1},
    4: {"sprite": "ressources/deck_sud/archer.png","puissance": 2, "pouvoir": 4},
    5: {"sprite": "ressources/deck_sud/mage_sud.png", "puissance": 5, "pouvoir": 0},
    6: {"sprite": "ressources/deck_sud/tromblonrsud.png", "puissance": 1, "pouvoir": 3},
    7: {"sprite": "ressources/deck_sud/chirurgien.png", "puissance": 1, "pouvoir": 5},
    8: {"sprite": "ressources/deck_sud/soldatrsud.png", "puissance": 1, "pouvoir": 2},
    9: {"sprite": "ressources/deck_sud/soleilravageur_rsud.png", "puissance": 3, "pouvoir": 0},
}
deck_sud = [
    [1, "ressources/deck_sud/chevalierrsud.png", 1, 3, 0],
    [1, "ressources/deck_sud/chevalierrsud.png", 1, 3, 0],
    
    [2, "ressources/deck_sud/mercenairesud.png", 1, 3, 2],
    [2, "ressources/deck_sud/mercenairesud.png", 1, 3, 2],
   
    [3, "ressources/deck_sud/saboteur.png",2, 1, 1],
    
    [4, "ressources/deck_sud/archer.png", 2, 2, 2],
    [4, "ressources/deck_sud/archer.png", 2, 2, 2],
    
    [5, "ressources/deck_sud/mage_sud.png", 2,5,0],
    [6, "ressources/deck_sud/tromblonrsud.png",3,1,3],
    [7, "ressources/deck_sud/chirurgien.png",2,1,5],
    
    [8, "ressources/deck_sud/soldatrsud.png", 1,1,2],
    [8, "ressources/deck_sud/soldatrsud.png", 1,1,2],
    [8, "ressources/deck_sud/soldatrsud.png", 1,1,2],
    
    [9, "ressources/deck_sud/soleilravageur_rsud.png", 3,3,0],
    [9, "ressources/deck_sud/soleilravageur_rsud.png", 3,3,0],
    
]