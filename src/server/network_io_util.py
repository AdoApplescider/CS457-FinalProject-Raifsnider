#This file contains helper functions to clean up inputs and outputs from the network in the rest of the codebase

import socket
import json


def receive_from_socket(client_socket, buffer):
    messages = []

    try:
        data = client_socket.recv(4096)
    except socket.timeout:
        return messages, buffer

    if not data:
        raise ConnectionError("Client disconnected.")

    buffer += data

    while b"\n" in buffer:
        raw_msg, buffer = buffer.split(b"\n", 1)

        if not raw_msg.strip():
            continue

        messages.append(json.loads(raw_msg.decode("utf-8")))

    return messages, buffer

