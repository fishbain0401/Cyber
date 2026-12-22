import socket
import datetime
import random

# DEFINE SERVER
server_soc = socket.socket()
server_soc.bind(("0.0.0.0", 1729))
server_soc.listen(3)

def close_client(client_soc, client_ip):
    '''
    close the Client with a msg
    :param client_soc: the current clients socket
    :param client_ip: the current clients ip
    :return: None
    '''
    print(f"{client_ip} - disconnected")
    client_soc.close()
SERVER_NAME = "Ran's_server"

while True:
    client_soc, addr = server_soc.accept()
    print(f"{addr[0]} - connected")

    while True:
        try:
            data = client_soc.recv(4).decode()
        except Exception as e:
            print(str(e))
            close_client(client_soc, addr[0])
            break

        if data == "EXIT":
            close_client(client_soc, addr[0])
            break

        elif data == "TIME":
            current_time = str(datetime.datetime.now())
            len_requested_data = str(len(current_time))
            requested_data = current_time

        elif data == "NAME":
            len_requested_data = str(len(SERVER_NAME))
            requested_data = SERVER_NAME

        elif data == "RAND":
            random_num = str(random.randint(1,11))
            len_requested_data = str(len(random_num)).zfill(2)
            requested_data = str(random_num)

        #If the Client sends an illegal data stop the connection
        else:
            close_client(client_soc, addr[0])
            break


        try:
            client_soc.send(len_requested_data.encode())
            client_soc.send(requested_data.encode())
        except Exception as e:
            print(str(e))
            close_client(client_soc, addr[0])
            break





server_soc.close()