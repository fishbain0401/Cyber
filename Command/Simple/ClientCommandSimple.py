import socket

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

while True:
    msg = input("Enter command (TIME, NAME, RAND, EXIT): ").strip().upper()
    if len(msg) != 4:
        print("Command invalid, Try again")
        continue
    try:
        my_soc.send(msg.encode())
    except Exception as e:
        print(str(e))
        close_socket()
    if msg == "EXIT":
        close_socket()
    try:
        data = my_soc.recv(1024).decode()
    except Exception as e:
        print(str(e))
        close_socket()
    if not data:
        close_socket()
    print(f"Server Says: {data}")


close_socket()
print("Bye bye...")
