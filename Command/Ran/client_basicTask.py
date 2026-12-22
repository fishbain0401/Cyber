import socket

my_soc = socket.socket()

def close_socket():
    '''
    print msg and close the socket
    :return: None
    '''
    my_soc.close()
    exit("the Server is down try again later")

try:
    my_soc.connect(("192.168.4.77",1729))
except Exception as e:
    print(str(e))
    close_socket()

requests = ["TIME", "NAME", "RAND", "EXIT"]
while True:
    while True:
        #Try and accept in case the input entered by the user Is not a number
        current_request = input("enter a number 1 to 4: (1 - TIME, 2 - NAME, 3 - RAND, 4 - EXIT): ")
        if current_request.isdigit():
            current_request = int(current_request)
        else:
            continue
        if current_request in [1,2,3,4]:
            break
        print("you have entered an invalid input try again")

    current_request = requests[current_request - 1]
    try:
        my_soc.send(current_request.encode())
    except Exception as e:
        print(str(e))
        close_socket()

    if current_request == "EXIT":
        break

    try:
        len = my_soc.recv(2).decode()
        data = my_soc.recv(int(len)).decode()
    except Exception as e:
        print(str(e))
        close_socket()


    print(data)

my_soc.close()