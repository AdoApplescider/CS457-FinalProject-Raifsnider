# This file handles socket connections. It initializes player sockets and threads at the beginning of the game, then handles-
#-additional connection requests once the game has started.

import socket
import queue
import threading

from .client_handler import client_handler
from .network_io_util import receive_from_socket
from .server_protocol import send_error_msg


def connection_handler(args, game, stop, to_server, from_server):
    listener_socket = initialize_listener(args)
    listener_socket.settimeout(1.0)

    try:
        while not game.started and not stop.is_set():
            initialize_player(listener_socket, to_server, stop)

        while not stop.is_set():
            handle_mid_game_connection(listener_socket, to_server, from_server)

    finally:
        listener_socket.close()


def initialize_listener(args):
    listener = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    listener.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    listener.bind(("0.0.0.0", args.port))
    listener.listen()

    print(f"UNO Server Listening on 0.0.0.0:{args.port}")

    return listener


def make_player_thread(client_socket, to_server, stop):
    to_client = queue.Queue()

    client_thread = threading.Thread(
        target=client_handler,
        args=(
            client_socket,
            to_client,
            to_server,
            stop
        ),
        daemon=True
    )

    to_server.put(("listener", to_client))
    client_thread.start()


def initialize_player(listener_socket, to_server, stop):
    try:
        client_socket = None
        client_socket, _ = listener_socket.accept()
        client_socket.settimeout(0.5)

        messages, _ = receive_from_socket(client_socket, b"")
        msg = messages[0]

        if msg.get("msg_type") == "CONNECT":
            make_player_thread(client_socket, to_server, stop)
        else:
            raise ValueError(f"Invalid initial request type of '{msg.get('msg_type')}'")

    except socket.timeout:
        return
    except (ConnectionError, ValueError) as e:
        print(f"Connection rejected: {e}")
        send_error_msg(client_socket, e, True)


def request_reconnect(client_socket, to_server, from_server, id):
    to_server.put((
        "listener",
        {
            "msg_type": "CONNECTION",
            "player_id": id,
            "socket": client_socket
        }
    ))

    _, msg = from_server.get()

    if msg.get("msg_type") == "CONNECTED":
        print(f"Client has connected as player {msg.get("player_id")}")
    elif msg.get("msg_type") == "ERROR":
        send_error_msg(client_socket, msg.get("msg"), True)
    else:
        send_error_msg(client_socket, "Invalid response recieved by server", True)


def handle_mid_game_connection(listener_socket, to_server, from_server):
    try:
        client_socket = None
        client_socket, _ = listener_socket.accept()
        client_socket.settimeout(0.5)

        messages, _ = receive_from_socket(client_socket, b"")
        if messages:
            msg = messages[0]

            if msg.get("msg_type") == "CONNECT":
                player_id = msg.get("player_id")
                request_reconnect(client_socket, to_server, from_server, player_id)
            else:
                raise ValueError(f"Invalid initial request type of '{msg.get('msg_type')}'")

    except socket.timeout:
        return
    except (ConnectionError, ValueError) as e:
                print(f"Connection rejected: {e}")
                send_error_msg(client_socket, e, True)