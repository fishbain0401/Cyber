import socket
import time
import random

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
    client_socket, adress = server_soc.accept()
    print(f"{adress[0]} has connected")

    while True:
        try:
            data = client_socket.recv(4).decode()
        except Exception as e:
            print(str(e))
            close_client(client_socket, adress[0])
            break

        if not data:
            close_client(client_socket, adress[0])
            break

        if data == "TIME":
            response = time.strftime("%H:%M:%S")
        elif data == "NAME":
            response = "Itamar's Server"
        elif data == "RAND":
            response = str(random.randint(1, 11))
        elif data == "EXIT":
            close_client(client_socket, adress[0])
            break
        else:
            response = "Invalid command"

        try:
            client_socket.send(response.encode())
        except Exception as e:
            print(str(e))
            close_client(client_socket, adress[0])
            break

server_soc.close()
