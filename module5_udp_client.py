"""
CIT 4409: Network Application Programming
Module 5 Assignment – UDP Group Chat Client
============================================
Features:
  • UDP connectionless socket (SOCK_DGRAM)
  • Username sent as first packet for registration
  • Separate daemon thread receives broadcast messages from server
  • ACK messages displayed inline
  • Timestamp shown on every received message
  • /quit command unregisters cleanly from server
"""

import socket
import threading
import sys

# Connection settings
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 6000
BUFFER      = 2048

running = True


#Receive thread 
def receive_loop(sock: socket.socket):
    """Listen for incoming UDP datagrams and print them."""
    global running
    while running:
        try:
            data, _ = sock.recvfrom(BUFFER)
            print(f"\r{data.decode('utf-8')}")
            print("You: ", end="", flush=True)
        except OSError:
            break


#Main client
def start_client():
    global running

    #Get username
    username = input("Enter your username: ").strip()
    if not username:
        print("Username cannot be empty.")
        sys.exit(1)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_addr = (SERVER_HOST, SERVER_PORT)

    #Send username as first packet (registration)
    sock.sendto(username.encode("utf-8"), server_addr)

    #Wait for welcome message
    welcome, _ = sock.recvfrom(BUFFER)
    print(welcome.decode("utf-8"))

    #Start background receive thread
    recv_thread = threading.Thread(
        target=receive_loop, args=(sock,), daemon=True
    )
    recv_thread.start()

    print("Type your message and press Enter. Type /quit to exit.\n")

    try:
        while running:
            msg = input("You: ").strip()
            if not msg:
                continue

            # Send to server
            sock.sendto(msg.encode("utf-8"), server_addr)

            if msg.lower() == "/quit":
                running = False
                break

    except (KeyboardInterrupt, EOFError):
        sock.sendto(b"/quit", server_addr)

    finally:
        running = False
        sock.close()
        print("\n[Client] Disconnected. Goodbye!")


if __name__ == "__main__":
    start_client()
