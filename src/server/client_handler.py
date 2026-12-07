#This daemon passes messages between the server and the client.
#It does not have authority over verifying game state or the validity of data inside of messages-
#-just that they are formatted correctly

#It receives input in a buffer from the server and the client, then sorts, validates, and formats their message before sending to-
#-the intended recipient.

import queue

from .network_io_util import send_generic_msg, send_error, receive_from_socket

def client_handler(client_socket, from_server, to_server, stop):
    player_id = -1
    from_client = queue.Queue()
    receive_buffer = b""
    client_socket.settimeout(0.1)

    try:
        msg = from_server.get()

        if msg.get("msg_type") == "CONNECTED":
            player_id = msg.get("player_id")
            send_generic_msg(msg, client_socket)

        elif msg.get("msg_type") == "ERROR":
            if not send_error(msg, client_socket):
                return

        else:
            raise ValueError("Unexpected initialization message")

        while not stop.is_set():
            messages, receive_buffer = receive_from_socket(client_socket, receive_buffer)

            for message in messages:
                from_client.put(message)

            if not from_server.empty():
                process_server_msg(from_server, client_socket)
            if not from_client.empty():
                process_client_msg(from_client, to_server, player_id)

    except (OSError, ValueError) as e:
        print(f"Client {player_id} disconnected: {e}")

    finally:
        client_socket.close()

def process_server_msg(from_server, client_socket):
    msg = from_server.get()
    match msg.get("msg_type"):
        case "STATE_UPDATE":
            send_generic_msg(msg, client_socket)
        case "GAME_OVER":
            send_generic_msg(msg, client_socket)
        case "ERROR":
            send_error(msg, client_socket)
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