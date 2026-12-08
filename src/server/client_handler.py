#This daemon passes messages between the server and the client.
#It does not have authority over verifying game state or the validity of data inside of messages-
#-just that they are formatted correctly

#It receives input in a buffer from the server and the client, then sorts, validates, and formats their message before sending to-
#-the intended recipient.

import queue

from .network_io_util import receive_from_socket
from .server_protocol import send_client_msg, send_connected_msg

def client_handler(client_socket, from_server, to_server, stop):
    player_id = -1
    from_client = queue.Queue()
    receive_buffer = b""
    client_socket.settimeout(0.1)

    _, msg = from_server.get()

    if msg.get("msg_type") == "CONNECTED":
        player_id = msg.get("player_id")
        send_client_msg(client_socket, msg)

    elif msg.get("msg_type") == "ERROR":
        send_client_msg(client_socket, msg)

    else:
        raise ValueError("Unexpected initialization message")

    while not stop.is_set():
        try:
            messages, receive_buffer = receive_from_socket(client_socket, receive_buffer)

            for message in messages:
                from_client.put(message)

            if not from_server.empty():
                process_server_msg(from_server, to_server, client_socket)
            if not from_client.empty():
                process_client_msg(from_client, to_server, player_id)

        except (OSError, ValueError) as e:
            print(f"Client {player_id} disconnected: {e}")

            to_server.put((
                player_id,
                {
                    "msg_type": "DISCONNECTED",
                    "player_id": player_id
                }
            ))

            client_socket.close()
            client_socket = None

            while client_socket == None and not stop.is_set():
                client_socket = listen_for_reconnect(to_server, from_server)

            client_socket.settimeout(0.1)

            send_connected_msg(client_socket, player_id, True)
            send_connected_msg(to_server, player_id, True)

    if client_socket is not None:
        client_socket.close()

def process_server_msg(from_server, to_server, client_socket):
    msg = from_server.get()
    print(msg)
    match msg.get("msg_type"):
        case "STATE_UPDATE" | "GAME_OVER" | "ERROR":
            send_client_msg(client_socket, msg)
        case "CONNECT":
            to_server.put((
                "listener",
                {
                    "msg_type": "ERROR",
                    "message": "This player is currently connected",
                    "ends_conn": False
                }
            ))
        case _:
            raise ValueError("Invalid message type from server")

def process_client_msg(from_client, to_server, player_id):
    msg = from_client.get()
    match msg.get("msg_type"):
            case "GAME_START" | "DRAW" | "PLAY":
                to_server.put((player_id, msg))
            case _:
                to_server.put((
                    player_id,
                    {
                        "msg_type": "ERROR",
                        "message": "Invalid message type from client",
                        "ends_conn": False
                    }
                ))

def listen_for_reconnect(to_server, from_server):
    msg = from_server.get()
    match msg.get("msg_type"):
        case "CONNECTION":
            new_socket = msg.get("socket")
            return new_socket
        case _:
            to_server.put((
                "server",
                {
                    "msg_type": "ERROR",
                    "message": "This player is not currently connected",
                    "ends_conn": False
                }
            ))

            return None