"""
CIT 4409: Network Application Programming
Module 4 Assignment  TCP Group Chat Client (GUI)
=================================================
Features:
  • Tkinter-based graphical interface
  • Username prompt on start-up
  • Live scrolling message area (read-only)
  • Text entry bar + Send button
  • Background thread receives incoming messages
  • Clean disconnect with /quit
"""

import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, simpledialog, messagebox

#connection settings
HOST = "127.0.0.1"   #cange to server IP for network use
PORT = 5555
BUFFER = 1024


class ChatClient:
    """Manages the socket connection and Tkinter GUI."""

    #inialisation 
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("TCP Group Chat – CIT 4409")
        self.root.resizable(False, False)

        self.sock: socket.socket | None = None
        self.username: str = ""
        self.running = False

        self._build_gui()
        self._connect()

    #GUI layout 
    def _build_gui(self):
        #title bar
        title_frame = tk.Frame(self.root, bg="#2E86AB", pady=8)
        title_frame.pack(fill=tk.X)
        tk.Label(
            title_frame, text="TCP Group Chat", bg="#2E86AB",
            fg="white", font=("Arial", 14, "bold")
        ).pack()

        #Message display area
        self.chat_area = scrolledtext.ScrolledText(
            self.root, state=tk.DISABLED, wrap=tk.WORD,
            width=60, height=20, bg="#F7F7F7", font=("Courier", 10)
        )
        self.chat_area.pack(padx=10, pady=(10, 5))

        #input row
        input_frame = tk.Frame(self.root)
        input_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        self.msg_entry = tk.Entry(input_frame, font=("Arial", 11), width=48)
        self.msg_entry.pack(side=tk.LEFT, ipady=5)
        self.msg_entry.bind("<Return>", lambda e: self._send_message())

        send_btn = tk.Button(
            input_frame, text="Send", bg="#2E86AB", fg="white",
            font=("Arial", 10, "bold"), padx=10,
            command=self._send_message
        )
        send_btn.pack(side=tk.LEFT, padx=(5, 0))

        #Status bar
        self.status_var = tk.StringVar(value="Connecting …")
        tk.Label(
            self.root, textvariable=self.status_var,
            fg="grey", font=("Arial", 9)
        ).pack(pady=(0, 5))

    # Network helpers 
    def _connect(self):
        """Establish TCP connection and authenticate with username."""
        username = simpledialog.askstring(
            "Username", "Enter your username:", parent=self.root
        )
        if not username:
            self.root.destroy()
            return

        self.username = username.strip()

        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((HOST, PORT))

            #Server sends "Enter your username: " prompt
            self.sock.recv(BUFFER)              # consume prompt
            self.sock.send(self.username.encode("utf-8"))

            #server replies with welcome message
            welcome = self.sock.recv(BUFFER).decode("utf-8")
            self._append_message(welcome.strip())

            self.running = True
            self.status_var.set(f"Connected as  {self.username}")

            # Background thread for incoming messages
            recv_thread = threading.Thread(
                target=self._receive_loop, daemon=True
            )
            recv_thread.start()

        except OSError as exc:
            messagebox.showerror("Connection Error", str(exc))
            self.root.destroy()

    def _receive_loop(self):
        """Continuously receive messages and push to GUI."""
        while self.running:
            try:
                data = self.sock.recv(BUFFER)
                if not data:
                    break
                self._append_message(data.decode("utf-8").strip())
            except OSError:
                break
        self.running = False
        self._append_message("[Disconnected from server]")
        self.status_var.set("Disconnected")

    def _send_message(self):
        """Read the entry widget and send the message to the server."""
        msg = self.msg_entry.get().strip()
        if not msg:
            return
        self.msg_entry.delete(0, tk.END)

        try:
            self.sock.send(msg.encode("utf-8"))
            #echo own message locally
            self._append_message(f"[You]: {msg}")
        except OSError:
            self._append_message("[Error] Failed to send message.")

        if msg.lower() == "/quit":
            self.running = False
            self.sock.close()
            self.root.destroy()

    def _append_message(self, text: str):
        """Thread-safe append to the ScrolledText widget."""
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, text + "\n")
        self.chat_area.see(tk.END)
        self.chat_area.config(state=tk.DISABLED)


#entry point ─
if __name__ == "__main__":
    root = tk.Tk()
    app = ChatClient(root)
    root.mainloop()
