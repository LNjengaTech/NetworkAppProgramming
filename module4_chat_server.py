import socket
import threading

#constants
HOST = "0.0.0.0"
PORT = 5555
BUFFER = 1024

#shared state - protected by lock
clients = {}                #socket username
lock   = threading.Lock()


#helper: broadcast a message to every connected client
def broadcast(message: str, exclude_socket=None):
    """Send *message* to all clients except *exclude_socket* (the sender)."""
    encoded = message.encode("utf-8")
    with lock:
        for client_sock in list(clients):
            if client_sock is exclude_socket:
                continue
            try:
                client_sock.send(encoded)
            except OSError:
                #client already disconnected
                pass


#Per-client thread function
def handle_client(client_socket: socket.socket, address: tuple):
    """Receive a username, then relay all incoming messages to other clients."""

    #Ask for username
    try:
        client_socket.send("Enter your username: ".encode("utf-8"))
        username = client_socket.recv(BUFFER).decode("utf-8").strip()
        if not username:
            username = f"User_{address[1]}"
    except OSError:
        client_socket.close()
        return

    #Register client
    with lock:
        clients[client_socket] = username

    print(f"[+] {username} joined from {address}")
    broadcast(f"[Server] {username} has joined the chat!", exclude_socket=client_socket)
    client_socket.send(
        f"[Server] Welcome, {username}! Type your messages below.\n".encode("utf-8")
    )

    #relay messages
    while True:
        try:
            data = client_socket.recv(BUFFER)
            if not data:
                break
            message = data.decode("utf-8").strip()
            if message.lower() == "/quit":
                break
            print(f"[{username}]: {message}")
            broadcast(f"[{username}]: {message}", exclude_socket=client_socket)
        except OSError:
            break

    #clean up on disconnect
    with lock:
        clients.pop(client_socket, None)
    client_socket.close()
    print(f"[-] {username} disconnected")
    broadcast(f"[Server] {username} has left the chat.")


#main server loop
def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f"[Server] Listening on {HOST}:{PORT} ...")

    try:
        while True:
            client_sock, addr = server.accept()
            thread = threading.Thread(
                target=handle_client,
                args=(client_sock, addr),
                daemon=True,
            )
            thread.start()
            with lock:
                print(f"[Server] Active connections: {len(clients)}")
    except KeyboardInterrupt:
        print("\n[Server] Shutting down.")
    finally:
        server.close()


if __name__ == "__main__":
    start_server()
