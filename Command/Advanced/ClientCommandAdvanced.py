import socket
import os

my_soc = socket.socket()

def close_socket():
    '''
    print message and close the socket
    :return: None
    '''
    my_soc.close()
    exit("The Server is down. Please try again later")

try:
    my_soc.connect(('127.0.0.1', 1729))
except Exception as e:
    print(str(e))
    close_socket()

print("""
Available commands:
1. SCREEN                        - Take a screenshot from the Server
2. CLIP_COPY <text>              - Copy text to the Server clipboard
3. CLIP_PASTE                    - Paste current text from the Server clipboard
4. RUN <program>                 - Run a program on the Server (for example: notepad)
5. DIR <path>                    - Show files in a Server directory
6. DEL <file_path>               - Delete a file on the Server
7. COPY <source> <destination>   - Copy file on the Server
8. EXIT                          - Disconnect
""")

while True:
    msg = input("Enter command: ").strip()

    if not msg:
        print("Empty command, try again")
        continue

    try:
        my_soc.sendall(msg.encode())
    except Exception as e:
        print(str(e))
        close_socket()

    if msg.upper() == "EXIT":
        close_socket()

    try:
        data = my_soc.recv(1024)
    except Exception as e:
        print(str(e))
        close_socket()

    if not data:
        close_socket()

    header = data.decode(errors="ignore")

    # Handle screenshot
    if header.startswith("IMG"):
        size = int(header[3:])
        my_soc.sendall("READY".encode())
        img_data = b""
        while len(img_data) < size:
            chunk = my_soc.recv(1024)
            if not chunk:
                break
            img_data += chunk
        photo_name = "client_screen.jpg"
        with open(photo_name, "wb") as f:
            f.write(img_data)
        print("Screenshot received successfully.")
        os.startfile(photo_name)
        continue

    # Normal response
    print(f"Server Says: {data.decode(errors='ignore')}")

close_socket()
print("Bye bye...")
