import socket
import threading
from datetime import datetime

class ChatServer:
    def __init__(self):
        self.host = '0.0.0.0'
        self.port = 15000
        self.clients = {}
        self.lock = threading.Lock()
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(10)
        self.message_history = []  # ذخیره تاریخچه پیام‌ها
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Server started on port {self.port}")

    def broadcast(self, message, sender=None, recipients=None, exclude_sender=True):
        with self.lock:
            # ذخیره پیام در تاریخچه فقط برای Public و Private
            if message.startswith("Public message") or message.startswith("Private message"):
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                self.message_history.append(f"[{timestamp}] {message}")

            if recipients is None:
                recipients = list(self.clients.keys())

            for username in recipients:
                if username in self.clients:
                    if exclude_sender and sender == username:
                        continue
                    try:
                        self.clients[username].send(message.encode('utf-8'))
                    except Exception as e:
                        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error sending to {username}: {e}")
                        del self.clients[username]

    def handle_client(self, client_socket, addr):
        username = None
        try:
            hello_message = client_socket.recv(1024).decode('utf-8').strip()
            if not hello_message.startswith("Hello "):
                client_socket.send("Error: Invalid hello message format. Please send 'Hello <username>'".encode('utf-8'))
                client_socket.close()
                return

            username = hello_message[6:].strip()
            if not username:
                client_socket.send("Error: Username cannot be empty".encode('utf-8'))
                client_socket.close()
                return

            with self.lock:
                if username in self.clients:
                    client_socket.send("Error: Username already taken".encode('utf-8'))
                    client_socket.close()
                    return
                self.clients[username] = client_socket

            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {username} joined the chatroom.")
            join_msg = f"{username} join the chat room."
            self.broadcast(join_msg, sender=username, exclude_sender=False)
            welcome_msg = f"Hi {username}, welcome to the chat room."
            client_socket.send(welcome_msg.encode('utf-8'))

            while True:
                data = client_socket.recv(4096).decode('utf-8').strip()
                if not data:
                    break

                if data.startswith("TYPING:"):
                    self.broadcast(data, sender=username)
                elif data.startswith("NOT_TYPING:"):
                    self.broadcast(data, sender=username)
                elif data == "Please send the list of attendees.":
                    self.handle_list_request(client_socket)
                elif data.startswith("Public message from"):
                    self.handle_public_message(data, username)
                elif data.startswith("Private message, length="):
                    self.handle_private_message(data, username)
                elif data == "Request message history":
                    self.handle_history_request(client_socket)
                elif data == "Clear history.":
                    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {username} cleared history")
                elif f"{username} is leaving the chatroom." in data:
                    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {username} left the chatroom.")
                    break
                else:
                    client_socket.send("Error: Unknown command".encode('utf-8'))

        finally:
            with self.lock:
                if username in self.clients:
                    del self.clients[username]
                    client_socket.close()
            leave_msg = f"{username} left the chat."
            self.broadcast(leave_msg, sender=username, exclude_sender=False)

    def handle_list_request(self, client_socket):
        with self.lock:
            attendees = ",".join(self.clients.keys())
        response = f"Here is the list of attendees:{attendees}"
        client_socket.send(response.encode('utf-8'))

    def handle_public_message(self, message, sender):
        try:
            if ":" not in message:
                raise ValueError("Invalid public message format, ':' missing.")

            header, body = message.split(":", 1)
            message_body = body.strip()
            clean_msg = f"Public message from {sender}:\n{message_body}"
            print(clean_msg)
            self.broadcast(clean_msg, sender=sender, exclude_sender=False)

        except Exception as e:
            print(f"Error handling public message from {sender}: {e}")

    def handle_private_message(self, message, sender):
        try:
            header, body = message.split(":", 1)
            to_part = header.split("to ")[1].strip() if "to " in header else ""
            recipients = [r.strip() for r in to_part.split(",") if r.strip()]

            with self.lock:
                invalid_users = [r for r in recipients if r not in self.clients]
                if invalid_users:
                    error_msg = f"Error: The following users do not exist: {', '.join(invalid_users)}"
                    if sender in self.clients:
                        self.clients[sender].send(error_msg.encode('utf-8'))
                    return

            message_body = body.strip()
            clean_msg = f"Private message from {sender} to {to_part}:\n{message_body}"
            print(clean_msg)
            self.broadcast(clean_msg, sender=sender, recipients=recipients, exclude_sender=False)

        except Exception as e:
            print(f"Error parsing private message from {sender}: {e}")

    def handle_history_request(self, client_socket):
        with self.lock:
            if not self.message_history:
                client_socket.send("No message history available.".encode('utf-8'))
                return
            history_str = "\n".join(self.message_history)
            client_socket.send(history_str.encode('utf-8'))

    def start(self):
        try:
            while True:
                client_socket, addr = self.server_socket.accept()
                client_thread = threading.Thread(target=self.handle_client, args=(client_socket, addr))
                client_thread.start()
        except KeyboardInterrupt:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Server shutting down")
            self.server_socket.close()

if __name__ == "__main__":
    server = ChatServer()
    server.start()
