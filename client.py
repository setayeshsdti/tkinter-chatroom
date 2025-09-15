import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox, simpledialog
from time import time

class ChatClient:
    def __init__(self, master):
        self.master = master
        master.title("Chat Room - Not Connected")
        master.configure(bg='#121212')
        master.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.username = None
        self.connected = False
        self.socket = None
        self.last_typing_time = 0
        self.typing_indicator_id = None
        self.other_typing = {}

        self.setup_gui()

    def setup_gui(self):
        self.text_color = 'white'
        self.bg_color = '#121212'
        self.entry_bg = '#333333'
        self.button_bg = '#444444'
        self.button_active = '#555555'

        # Connection Frame
        self.conn_frame = tk.Frame(self.master, bg=self.bg_color)
        self.conn_frame.pack(pady=10, fill=tk.X)

        tk.Label(self.conn_frame, text="Username:", fg=self.text_color, bg=self.bg_color).pack(side=tk.LEFT)

        self.username_entry = tk.Entry(self.conn_frame, width=20, bg=self.entry_bg, fg=self.text_color, insertbackground=self.text_color)
        self.username_entry.pack(side=tk.LEFT, padx=5)
        self.username_entry.bind('<Return>', lambda e: self.connect())

        self.connect_button = tk.Button(self.conn_frame, text="Connect", command=self.connect, bg=self.button_bg, fg=self.text_color, activebackground=self.button_active)
        self.connect_button.pack(side=tk.LEFT, padx=5)

        # Chat Area
        self.chat_area = scrolledtext.ScrolledText(self.master, wrap=tk.WORD, bg=self.bg_color, fg=self.text_color, insertbackground=self.text_color, state=tk.DISABLED)
        self.chat_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # Typing Indicator
        self.typing_frame = tk.Frame(self.master, bg=self.bg_color, height=20)
        self.typing_frame.pack(fill=tk.X, padx=10)
        self.typing_label = tk.Label(self.typing_frame, text="", fg='#888888', bg=self.bg_color, anchor=tk.W)
        self.typing_label.pack(side=tk.LEFT)

        # Message Frame
        self.msg_frame = tk.Frame(self.master, bg=self.bg_color)
        self.msg_frame.pack(pady=10, fill=tk.X)

        self.msg_entry = tk.Entry(self.msg_frame, width=50, bg=self.entry_bg, fg=self.text_color, insertbackground=self.text_color)
        self.msg_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        self.msg_entry.bind('<Key>', self.handle_typing)
        self.msg_entry.bind('<Return>', lambda e: self.send_public())

        # Buttons Frame
        button_frame = tk.Frame(self.msg_frame, bg=self.bg_color)
        button_frame.pack(side=tk.RIGHT)

        self.public_button = tk.Button(button_frame, text="Public", command=self.send_public, bg=self.button_bg, fg=self.text_color, activebackground=self.button_active, state=tk.DISABLED)
        self.public_button.pack(side=tk.LEFT, padx=2)

        self.private_button = tk.Button(button_frame, text="Private", command=self.send_private, bg=self.button_bg, fg=self.text_color, activebackground=self.button_active, state=tk.DISABLED)
        self.private_button.pack(side=tk.LEFT, padx=2)

        self.list_button = tk.Button(button_frame, text="List", command=self.get_attendees, bg=self.button_bg, fg=self.text_color, activebackground=self.button_active, state=tk.DISABLED)
        self.list_button.pack(side=tk.LEFT, padx=2)

        self.history_button = tk.Button(button_frame, text="History", command=self.show_history, bg=self.button_bg, fg=self.text_color, activebackground=self.button_active, state=tk.DISABLED)
        self.history_button.pack(side=tk.LEFT, padx=2)

        self.leave_button = tk.Button(button_frame, text="Leave", command=self.leave, bg='#660000', fg=self.text_color, activebackground='#770000', state=tk.DISABLED)
        self.leave_button.pack(side=tk.LEFT, padx=2)

        # Status Bar
        self.status_var = tk.StringVar()
        self.status_var.set("Not connected")
        self.status_bar = tk.Label(self.master, textvariable=self.status_var, bg='#333333', fg=self.text_color, anchor=tk.W)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    # -------------------- Typing Methods --------------------
    def handle_typing(self, event):
        if not self.connected:
            return

        current_time = time()
        if current_time - self.last_typing_time > 1:
            try:
                self.socket.send(f"TYPING:{self.username}".encode('utf-8'))
            except:
                pass
        self.last_typing_time = current_time

        if self.typing_indicator_id:
            self.master.after_cancel(self.typing_indicator_id)
        self.typing_indicator_id = self.master.after(3000, self.clear_typing_status)

    def clear_typing_status(self):
        try:
            self.socket.send(f"NOT_TYPING:{self.username}".encode('utf-8'))
        except:
            pass

    def update_typing_display(self):
        typing_users = [u for u, t in self.other_typing.items() if time() - t < 3]
        if typing_users:
            text = ", ".join(typing_users) + (" is typing..." if len(typing_users) == 1 else " are typing...")
            self.typing_label.config(text=text)
        else:
            self.typing_label.config(text="")

    # -------------------- Connection --------------------
    def connect(self):
        if self.connected:
            return

        username = self.username_entry.get().strip()
        if not username:
            messagebox.showerror("Error", "Username required!")
            return

        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect(('localhost', 15000))
            hello_msg = f"Hello {username}"
            self.socket.send(hello_msg.encode('utf-8'))

            response = self.socket.recv(1024).decode('utf-8')
            if response.startswith("Error:"):
                messagebox.showerror("Error", response)
                self.socket.close()
                return

            self.display_message(response)
            self.username = username
            self.connected = True

            self.master.title(f"Chat Room - {username}")
            self.connect_button.config(state=tk.DISABLED)
            self.username_entry.config(state=tk.DISABLED)
            self.public_button.config(state=tk.NORMAL)
            self.private_button.config(state=tk.NORMAL)
            self.leave_button.config(state=tk.NORMAL)
            self.list_button.config(state=tk.NORMAL)
            self.history_button.config(state=tk.NORMAL)
            self.status_var.set(f"Connected as {username}")

            threading.Thread(target=self.receive_messages, daemon=True).start()

        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect: {str(e)}")
            if self.socket:
                self.socket.close()
                self.socket = None

    def receive_messages(self):
        while self.connected:
            try:
                message = self.socket.recv(65536).decode('utf-8')
                if not message:
                    break

                if message.startswith("TYPING:"):
                    username = message[7:]
                    self.other_typing[username] = time()
                    self.master.after(0, self.update_typing_display)
                elif message.startswith("NOT_TYPING:"):
                    username = message[11:]
                    if username in self.other_typing:
                        del self.other_typing[username]
                        self.master.after(0, self.update_typing_display)
                else:
                    self.display_message(message)

            except Exception as e:
                if self.connected:
                    self.display_message(f"\n[Connection error: {str(e)}]\n")
                break

        if self.connected:
            self.connected = False
            self.master.after(0, self.handle_unexpected_disconnect)

    def handle_unexpected_disconnect(self):
        messagebox.showerror("Disconnected", "Lost connection to the server")
        self.reset_connection()

    # -------------------- Message Display --------------------
    def display_message(self, message):
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, message if message.endswith('\n') else message + '\n')
        self.chat_area.config(state=tk.DISABLED)
        self.chat_area.see(tk.END)

    def get_attendees(self):
        if self.connected:
            try:
                self.socket.send("Please send the list of attendees.".encode('utf-8'))
            except:
                self.handle_unexpected_disconnect()

    def send_public(self):
        message = self.msg_entry.get().strip()
        if not message:
            return

        try:
            public_msg = f"Public message from {self.username}, length={len(message)}:\n{message}"
            self.socket.send(public_msg.encode('utf-8'))
            self.msg_entry.delete(0, tk.END)
        except Exception as e:
            print(f"Error sending public message: {e}")

    def send_private(self):
        if not self.connected:
            return

        message = self.msg_entry.get().strip()
        if not message:
            return

        recipient_str = simpledialog.askstring("Private Message", "Enter recipient usernames (comma-separated):", parent=self.master)
        if not recipient_str:
            return

        recipients = [r.strip() for r in recipient_str.split(",") if r.strip()]
        if not recipients:
            return

        to_part = ",".join(recipients)
        full_msg = f"Private message, length={len(message)} from {self.username} to {to_part}: \n{message}"

        try:
            self.socket.send(full_msg.encode('utf-8'))
            self.display_message(f"Private message to {to_part}:\n{message}")
            self.msg_entry.delete(0, tk.END)
        except Exception as e:
            print(f"Error sending private message: {e}")

    # -------------------- History --------------------
    def show_history(self):
        if not self.connected:
            return

        def fetch_history():
            try:
                self.socket.send("Request message history".encode('utf-8'))
                chunks = []
                while True:
                    chunk = self.socket.recv(4096).decode('utf-8')
                    if not chunk:
                        break
                    chunks.append(chunk)
                    if len(chunk) < 4096:
                        break
                history = "".join(chunks)
                self.master.after(0, lambda: self.display_history_window(history))
            except Exception as e:
                self.master.after(0, lambda: messagebox.showerror("Error", f"Could not retrieve history: {str(e)}"))

        threading.Thread(target=fetch_history, daemon=True).start()

    def display_history_window(self, history):
        hist_window = tk.Toplevel(self.master)
        hist_window.title("Message History")
        hist_window.geometry("600x400")
        text_area = scrolledtext.ScrolledText(hist_window, wrap=tk.WORD, bg=self.bg_color, fg=self.text_color, insertbackground=self.text_color)
        text_area.pack(fill=tk.BOTH, expand=True)
        text_area.insert(tk.END, history)
        text_area.config(state=tk.DISABLED)

    # -------------------- Leave & Reset --------------------
    def leave(self):
        if self.connected:
            try:
                self.socket.send(f"{self.username} is leaving the chatroom.".encode('utf-8'))
            finally:
                self.socket.close()
                self.reset_connection()

    def reset_connection(self):
        self.username = None
        self.connected = False
        self.socket = None
        self.other_typing.clear()

        self.master.title("Chat Room - Not Connected")
        self.status_var.set("Not connected")

        self.connect_button.config(state=tk.NORMAL)
        self.username_entry.config(state=tk.NORMAL)
        self.public_button.config(state=tk.DISABLED)
        self.private_button.config(state=tk.DISABLED)
        self.leave_button.config(state=tk.DISABLED)
        self.list_button.config(state=tk.DISABLED)
        self.history_button.config(state=tk.DISABLED)
        self.typing_label.config(text="")

        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.delete(1.0, tk.END)
        self.chat_area.config(state=tk.DISABLED)

    def on_closing(self):
        if self.connected:
            self.leave()
        self.master.quit()


def run_client():
    root = tk.Tk()
    client = ChatClient(root)
    root.mainloop()


if __name__ == "__main__":
    run_client()
