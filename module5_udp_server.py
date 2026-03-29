"""
CIT 4409: Network Application Programming
Module 5 Assignment - UDP Group Chat Server
============================================
Features:
  • Connectionless UDP server (SOCK_DGRAM)
  • Tracks clients by (IP, port) address
  • Username registration on first message
  • Broadcasts every message to all other registered clients
  • Acknowledgement (ACK) reply sent back to the sender
  • Timestamps on every broadcast message
  • Multi-client support without threading (UDP is inherently non-blocking per-packet)
"""

import socket
import datetime

#constants
HOST   = "0.0.0.0"
PORT   = 6000
BUFFER = 2048

#shared state 
# clients: { address_tuple - username }
clients: dict[tuple, str] = {}


def timestamp() -> str:
    """Return current time as a short string, e.g. [14:35:02]."""
    return datetime.datetime.now().strftime("[%H:%M:%S]")


def broadcast(server_sock: socket.socket, message: str, exclude_addr=None):
    """Send *message* to every registered client except *exclude_addr*."""
    encoded = message.encode("utf-8")
    for addr in list(clients):
        if addr == exclude_addr:
            continue
        try:
            server_sock.sendto(encoded, addr)
        except OSError as exc:
            print(f"[!] Could not reach {addr}: {exc}")


def start_server():
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_sock.bind((HOST, PORT))
    print(f"[Server] UDP server listening on {HOST}:{PORT} ...")

    try:
        while True:
            data, addr = server_sock.recvfrom(BUFFER)
            message = data.decode("utf-8").strip()

            # Registration: first message from this address is the username 
            if addr not in clients:
                username = message if message else f"User_{addr[1]}"
                clients[addr] = username
                print(f"[+] {username} registered from {addr}")

                # Welcome ACK to new client
                server_sock.sendto(
                    f"[Server] Welcome, {username}! You are connected.\n"
                    f"[Server] Send /quit to unregister.\n".encode("utf-8"),
                    addr
                )
                #Notify other clients
                broadcast(
                    server_sock,
                    f"{timestamp()} [Server] {username} has joined the chat!",
                    exclude_addr=addr,
                )
                continue

            username = clients[addr]

            #Quit command 
            if message.lower() == "/quit":
                print(f"[-] {username} ({addr}) disconnected")
                del clients[addr]
                server_sock.sendto(b"[Server] You have been disconnected. Goodbye!", addr)
                broadcast(
                    server_sock,
                    f"{timestamp()} [Server] {username} has left the chat.",
                    exclude_addr=addr,
                )
                continue

            # Normal message: ACK sender + broadcast to others 
            print(f"{timestamp()} [{username}]: {message}")

            # ACK back to sender
            ack = f"[ACK] Message received: \"{message[:40]}{'…' if len(message) > 40 else ''}\""
            server_sock.sendto(ack.encode("utf-8"), addr)

            # Broadcast to all other clients with timestamp
            broadcast(
                server_sock,
                f"{timestamp()} [{username}]: {message}",
                exclude_addr=addr,
            )

    except KeyboardInterrupt:
        print("\n[Server] Shutting down.")
    finally:
        server_sock.close()


if __name__ == "__main__":
    start_server()
