#This is the file for the code with all the main server thread's functionality
#The server is responsible for managing and communicating all parts of the game state to the other parts of the system.

#There's a thread listener which makes new client connections and sends them to the main thread through the queue
#The main thread listens to the queue and either adds that new client connection to it's list or starts the game and ends the
#listener thread.

import threading
import queue
import argparse
import sys

from src.models.game import Game
from .connection_handler import connection_handler
from . import server_protocol

def parse_args():
    parser = argparse.ArgumentParser(
        description="The Multi-client TCP server for a game of UNO."
    )

    parser.add_argument(
        "-p", "--port",
        type=int,
        default=5000,
        help="Listening port (default: 5000)"
    )

    args = parser.parse_args()

    return args


def parse_pre_game_requests(from_threads, to_clients, game):
    source, message = from_threads.get()

    if source == "listener":
        try:
            to_client = message
            player = game.add_player()
            server_protocol.send_connected_msg(to_client, player.id, False)
            to_clients[player.id] = to_client
            print(f"Player {player.id} joined!")
        except (ValueError, RuntimeError) as msg:
            server_protocol.send_error_msg(to_client, str(msg), True)
    else:
        if message.get("msg_type") == "GAME_START":
            try:
                game.start()
                server_protocol.send_state_update(to_clients, game)
                print("Game started!")
            except (ValueError, RuntimeError) as msg:
                server_protocol.send_error_msg(to_clients[source], str(msg))
        else:
            server_protocol.send_error_msg(to_clients[source], "Game has not yet begun.")


def parse_mid_game_requests(from_threads, to_clients, to_conn_handler, game):
    error_destination, message = from_threads.get()

    try:
        if message.get("msg_type") == "CONNECTION":
            handle_connect_request(message, to_clients, game)
        elif message.get("msg_type") == "CONNECTED":
            handle_connected_notif(message, to_conn_handler, to_clients, game)
        elif message.get("msg_type") == "DISCONNECTED":
            handle_disconnect_notif(message, to_clients, game)
        elif message.get("msg_type") == "DRAW":
            handle_draw_request(error_destination, message, to_clients, game)
        elif message.get("msg_type") == "PLAY":
            handle_play_request(error_destination, message, to_clients, game)
        elif message.get("msg_type") == "ERROR":
            raise RuntimeError(message.get("message"))
        else:
            raise ValueError(f"Unrecognized message type: {message.get('msg_type')}")

    except (RuntimeError, TypeError, ValueError) as msg:
        if isinstance(error_destination, int):
            server_protocol.send_error_msg(to_clients[error_destination], str(msg))
        elif error_destination == "listener":
            server_protocol.send_error_msg(to_conn_handler, str(msg), False, "listener")
        elif error_destination == "server":
            print(f"ERROR: {msg}")
        else:
            print(f"ERROR: erroneous message recieved for an unrecognized destination {error_destination}, {msg}")


def handle_draw_request(source, message, to_clients, game):
    if game.paused:
        raise RuntimeError("Game is paused!")

    game.draw(source, message.get("amount"))
    server_protocol.send_state_update(to_clients, game)

def handle_play_request(source, message, to_clients, game):
    if game.paused:
        raise RuntimeError("Game is paused!")

    game.play_card(source, message.get("card_index"), message.get("chosen_color"))
    server_protocol.send_state_update(to_clients, game)

def handle_connect_request(message, to_clients, game):
    player_id = message.get("player_id")

    if type(player_id) is not int:
        raise ValueError("Player ID must be an integer!")

    if player_id not in [-1, 1, 2, 3, 4]:
        raise ValueError(f"Player id {player_id} is not a valid id!")

    disconnected_player_ids = game.get_disconnected_player_ids()

    if not disconnected_player_ids:
        raise ValueError("There are no player sessions to reconnect to!")

    if player_id == -1:
        player_id = disconnected_player_ids[0]
    elif player_id not in disconnected_player_ids:
        raise ValueError(f"Player {player_id} is not disconnected.")

    to_clients[player_id].put(message)

def handle_connected_notif(message, output, to_clients, game):
    player_id = message.get("player_id")
    server_protocol.send_connected_msg(output, player_id, True)

    game.get_player(player_id).is_connected = True

    disconnected_player_ids = game.get_disconnected_player_ids()
    connected_players = len(game.players) - len(disconnected_player_ids)

    if connected_players >= 2:
        game.paused = False

        if not game.get_player(game.active_player).is_connected:
            game.advance_turn()

    server_protocol.send_state_update(to_clients, game)

def handle_disconnect_notif(message, to_clients, game):
    player_id = message.get("player_id")
    game.get_player(player_id).is_connected = False

    disconnected_player_ids = game.get_disconnected_player_ids()
    connected_players = len(game.players) - len(disconnected_player_ids)

    if connected_players < 2:
        game.paused = True
    elif game.active_player == player_id:
        game.advance_turn()
        server_protocol.send_state_update(to_clients, game)


def join_all_other_threads(timeout=None):
    current = threading.current_thread()
    for t in threading.enumerate():
        if t is not current:
            t.join(timeout=timeout)


def main():
    args = parse_args()
    from_threads = queue.Queue()
    to_clients = {}
    to_conn_handler = queue.Queue()
    game = Game()
    stop = threading.Event()

    conn_handler = threading.Thread(
        target=connection_handler,
        args=(
            args,
            game,
            stop,
            from_threads,
            to_conn_handler
        ),
        daemon=True
    )
    conn_handler.start()

    print("Waiting for players...")
    while not game.started:
        parse_pre_game_requests(from_threads, to_clients, game)

    while not game.finished:
        parse_mid_game_requests(from_threads, to_clients, to_conn_handler, game)

    server_protocol.send_game_over(to_clients, game)
    join_all_other_threads()
    stop.set()
    sys.exit(0)

if __name__ == "__main__":
    main()