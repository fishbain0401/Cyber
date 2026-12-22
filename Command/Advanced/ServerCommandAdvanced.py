import socket
import os
import pyperclip
import shutil
import subprocess
from PIL import ImageGrab

def close_client(client_soc, client_ip):
    '''
    close the Client with a message
    :param client_soc:
    :param client_ip:
    :return:
    '''
    print(f"{client_ip} has disconnected")
    client_soc.close()

server_soc = socket.socket()
server_soc.bind(("0.0.0.0", 1729))
server_soc.listen(3)

print("Server is running...")

while True:
    client_socket, address = server_soc.accept()
    print(f"{address[0]} has connected")

    while True:
        try:
            data = client_socket.recv(1024).decode()
        except Exception as e:
            print(str(e))
            close_client(client_socket, address[0])
            break

        if not data:
            close_client(client_socket, address[0])
            break

        parts = data.split(" ", 2)
        cmd = parts[0].upper()

        try:
            if cmd == "SCREEN":
                img = ImageGrab.grab()
                img.save("screen.jpg")
                size = os.path.getsize("screen.jpg")
                client_socket.send(f"IMG{size}".encode())
                ack = client_socket.recv(1024).decode()
                if ack == "READY":
                    with open("screen.jpg", "rb") as f:
                        client_socket.sendall(f.read())
                os.remove("screen.jpg")
                continue

            elif cmd == "CLIP_COPY" and len(parts) > 1:
                pyperclip.copy(parts[1])
                copied = pyperclip.paste()
                if copied == parts[1]:
                    response = "Copied successfully."
                else:
                    response = "Copy failed."

            elif cmd == "CLIP_PASTE":
                response = pyperclip.paste()

            elif cmd == "RUN" and len(parts) > 1:
                try:
                    subprocess.Popen(parts[1], shell=True)
                    response = f"Program '{parts[1]}' launched successfully."
                except Exception as e:
                    response = f"Failed to run program: {e}"

            elif cmd == "DIR" and len(parts) > 1:
                try:
                    files = os.listdir(parts[1])
                    response = "\n".join(files)
                except Exception as e:
                    response = f"Failed to list directory: {e}"

            elif cmd == "DEL" and len(parts) > 1:
                try:
                    os.remove(parts[1])
                    response = "File deleted successfully."
                except Exception as e:
                    response = f"Failed to delete file: {e}"

            elif cmd == "COPY" and len(parts) > 2:
                try:
                    shutil.copy(parts[1], parts[2])
                    response = "File copied successfully."
                except Exception as e:
                    response = f"Failed to copy file: {e}"

            elif cmd == "EXIT":
                close_client(client_socket, address[0])
                break

            else:
                response = "Invalid command"

            client_socket.send(response.encode())

        except Exception as e:
            print(str(e))
            close_client(client_socket, address[0])
            break

server_soc.close()
