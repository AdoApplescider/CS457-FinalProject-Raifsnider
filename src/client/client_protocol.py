#This file holds all the methods which construct valid JSONs for communicating between client and server.

def send_connect_request(outgoing, player_id):
    msg = {
            "msg_type": "CONNECT",
            "player_id": player_id
        }

    outgoing.put(msg)

def send_draw_request(outgoing, amount):
    msg = {
            "msg_type": "DRAW",
            "amount": amount
        }

    outgoing.put(msg)

def send_play_request(outgoing, card_index, chosen_color=None):
    msg = {
            "msg_type": "PLAY",
            "card_index": (card_index - 1),
            "chosen_color": chosen_color
        }

    outgoing.put(msg)

def send_game_start(outgoing):
    msg = {
            "msg_type": "GAME_START"
        }

    outgoing.put(msg)