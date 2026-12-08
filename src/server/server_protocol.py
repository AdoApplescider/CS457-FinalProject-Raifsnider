#This file holds all the methods which construct valid JSONs for communicating between server and client.

import queue
import json
import socket

def send_client_msg(client_socket, msg):
    try:
        serialized_msg = json.dumps(msg) + "\n"
        client_socket.sendall(serialized_msg.encode("utf-8"))
        print(msg)

    except (TypeError, ValueError) as e:
        raise ValueError(f"Invalid message format: {e}")

    except OSError as e:
        raise ConnectionError(f"Failed to send message: {e}")


def send_connected_msg(output, player_id, game_started):
    msg = {
            "msg_type": "CONNECTED",
            "player_id": player_id,
            "game_started" : game_started
        }

    if isinstance(output, queue.Queue):
        output.put(("listener", msg))

    elif isinstance(output, socket.socket):
        send_client_msg(output, msg)

    else:
        raise TypeError("Output must be a queue or socket.")


def send_game_over(to_clients, game):
    player_hand_sizes = sorted(
        ({"id": p.id, "hand_size": len(p.hand)} for p in game.players),
        key=lambda d: d["hand_size"],
    )

    msg = {
                "msg_type": "GAME_OVER",
                "scores": player_hand_sizes
            }

    for player in game.players:
            to_clients[player.id].put(msg)

def send_error_msg(output, msg, ends_conn=False, output_destination=None):
    error = {
        "msg_type": "ERROR",
        "msg": msg,
        "ends_conn": ends_conn
    }

    if isinstance(output, queue.Queue):
        if output_destination == None:
            output.put((error))
        else:
            output.put((output_destination, error))

    elif isinstance(output, socket.socket):
        send_client_msg(output, error)

    else:
        raise TypeError("Output must be a queue or socket.")


def send_state_update(to_clients, game):
    n = len(game.players)

    active_color = game.active_color.value
    active_type = game.active_type.value
    active_player = game.active_player
    turn_order = [((game.active_player + i * game.turn_step) % n) + 1 for i in range(n)]
    player_hand_sizes = [{"id": p.id, "hand_size": len(p.hand)}for p in game.players]

    for player in game.players:
        my_hand = player.hand_to_dict()

        msg = {
                    "msg_type": "STATE_UPDATE",
                    "active_color": active_color,
                    "active_type": active_type,
                    "active_player_id": active_player,
                    "turn_order": turn_order,
                    "player_hand_sizes": player_hand_sizes,
                    "my_hand": my_hand
                }

        to_clients[player.id].put(msg)