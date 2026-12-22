import socket

IP = '0.0.0.0'
PORT = 5555

def print_order(order):
    '''
    Prints the order details in a readable way
    :param order: the order line received from the client (name;phone;size;toppings;total)
    :return: True if the line was a valid order, False otherwise
    '''
    # Split the line into its fields
    fields = order.split(';')
    valid = len(fields) == 5

    # Print the details only if the line is valid
    if valid:
        name, phone, size, toppings, total = fields
        print('----- New order -----')
        print('Name: ' + name)
        print('Phone: ' + phone)
        print('Size: ' + size)
        print('Toppings: ' + toppings)
        print('Total: ' + total + ' shekels')
        print('---------------------')
    else:
        print('Bad order received: ' + order)

    return valid

def handle_client(client_socket):
    '''
    Receives one order from the client, prints it and sends back an answer
    :param client_socket: the socket of the connected client
    '''
    # Read one line from the client
    order = client_socket.makefile('r', encoding='utf-8').readline().strip()

    # Print the order and check if it is valid
    valid = print_order(order)

    # Choose the answer according to the order
    if valid:
        answer = 'OK'
    else:
        answer = 'ERROR'

    # Send the answer back to the android app
    client_socket.sendall((answer + '\n').encode('utf-8'))

def main():
    '''
    Starts the server and handles the clients one by one
    '''
    # Create the server socket and start listening
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((IP, PORT))
    server_socket.listen()
    print('Server is waiting on port ' + str(PORT))

    # Handle every client that connects
    while True:
        client_socket, address = server_socket.accept()
        handle_client(client_socket)
        client_socket.close()


if __name__ == '__main__':
    main()
