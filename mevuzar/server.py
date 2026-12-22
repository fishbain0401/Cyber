import hashlib
import socket
import sys
import threading
import time

HOST = '0.0.0.0'
PORT = 5555
TARGET_HASH = 'ec9c0f7edcc18a98b1f31853b1813301'
DIGITS = 10
SPACE_SIZE = 10 ** DIGITS
BLOCK_PER_CORE = 1_000_000

# shared between all the client threads, always change them inside the lock
lock = threading.Lock()
next_start = 0
returned_blocks = []
clients_joined = 0
start_time = None
end_time = None
solution = None
solver = None
found_event = threading.Event()

def send_line(soc, text):
    '''
    Send one line of text to a client.
    :param soc: the client socket
    :param text: the message to send, without the \n
    '''
    # every message ends with a newline
    soc.sendall((text + '\n').encode('utf-8'))

def is_correct(number):
    '''
    Check if a number really produces the target hash.
    :param number: the number to check
    :return: True if the md5 of the number matches TARGET_HASH, otherwise False
    '''
    # turn the number into a string with leading zeros
    text = str(number).zfill(DIGITS)

    # hash it and compare to the target
    result = hashlib.md5(text.encode('utf-8')).hexdigest() == TARGET_HASH

    return result

def get_block(cores):
    '''
    Choose the next block of numbers for a client.
    :param cores: number of CPU cores of the client
    :return: (start, end) of the block, or None if there is no work left
    '''
    global next_start
    block = None

    # only one thread at a time may change the shared variables
    with lock:
        if found_event.is_set():
            # the solution was already found, no more work
            block = None

        elif returned_blocks:
            # first give away a block that another client did not finish
            block = returned_blocks.pop()

        elif next_start < SPACE_SIZE:
            # otherwise cut a new block, bigger for a client with more cores
            start = next_start
            end = min(start + cores * BLOCK_PER_CORE, SPACE_SIZE)
            next_start = end
            block = (start, end)

    return block

def register_client(name, cores):
    '''
    Count a new computer and print that it joined.
    :param name: identity of the computer
    :param cores: number of CPU cores of the computer
    '''
    global clients_joined, start_time

    with lock:
        clients_joined += 1

        # the stopwatch starts when the first computer joins
        if start_time is None:
            start_time = time.time()

        # print inside the lock so lines from different threads do not mix
        print(f'Computer joined: {name} - {cores} cores')

def handle_found(text, name):
    '''
    Check a solution that a client reported, and save it if it is real.
    :param text: the number the client says is the solution
    :param name: identity of the computer that reported it
    :return: True if the solution is correct, otherwise False
    '''
    global solution, solver, end_time
    valid = False

    # it must be a number in range, and it must really produce the target hash
    if text.isdigit() and int(text) < SPACE_SIZE and is_correct(int(text)):
        valid = True

        # save only the first solution that was reported
        with lock:
            if solution is None:
                solution = text.zfill(DIGITS)
                solver = name
                end_time = time.time()

        found_event.set()

    return valid

def serve_client(client_soc, reader, cores, name):
    '''
    Give blocks to one client and handle its reports, until it is done.
    :param client_soc: the client socket
    :param reader: file-like object used to read lines from the socket
    :param cores: number of CPU cores of the client
    :param name: identity of the computer
    :return: the block the client did not finish, or None if it finished everything
    '''
    current_block = None

    try:
        running = True
        while running:
            parts = reader.readline().split()

            if not parts:
                # the client closed the connection
                running = False

            elif parts[0] == 'REQUEST':
                # the client finished its last block without finding anything
                current_block = get_block(cores)

                if current_block is None:
                    # no work left, or the solution was already found
                    send_line(client_soc, 'STOP')
                    running = False

                else:
                    start, end = current_block
                    send_line(client_soc, 'BLOCK ' + str(start) + ' ' + str(end))

            elif parts[0] == 'FOUND' and len(parts) == 2:
                if handle_found(parts[1], name):
                    # real solution, this client is done
                    current_block = None
                    send_line(client_soc, 'STOP')

                else:
                    # false solution, probably an impostor
                    print(f'False solution from {name}, disconnecting')

                running = False

            else:
                # unknown message
                running = False

    except OSError:
        # network error, same as a disconnect
        pass

    return current_block

def handle_client(client_soc, addr):
    '''
    Serve one client from the moment it connects, runs in its own thread.
    :param client_soc: the client socket
    :param addr: the client address (ip, port)
    '''
    unfinished_block = None
    reader = client_soc.makefile('r', encoding='utf-8')

    try:
        # the first message must be HELLO <cores> <hostname>
        hello = reader.readline().split(maxsplit=2)

        if len(hello) == 3 and hello[0] == 'HELLO' and hello[1].isdigit():
            cores = int(hello[1])
            name = f'{addr[0]}'
            register_client(name, cores)

            # tell the client what to search for and how long the number is
            send_line(client_soc, 'TARGET ' + TARGET_HASH + ' ' + str(DIGITS))
            unfinished_block = serve_client(client_soc, reader, cores, name)

    except OSError:
        # network error before the client started working
        pass

    # if the client left in the middle of a block, give the block to someone else
    if unfinished_block is not None:
        with lock:
            returned_blocks.append(unfinished_block)

    client_soc.close()

def main():
    '''
    Start the server, accept clients, and print the result when the solution is found.
    '''
    global TARGET_HASH

    # the hash can be given on the command line, useful for testing
    if len(sys.argv) > 1:
        TARGET_HASH = sys.argv[1].lower()

    # create the listening socket
    server_soc = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_soc.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_soc.bind((HOST, PORT))
    server_soc.listen()

    # accept() gives up every 0.5 seconds so we can check if the solution was found
    server_soc.settimeout(0.5)
    print(f'Server listening on port {PORT}, looking for md5 {TARGET_HASH}')

    # accept new clients until the solution is found
    while not found_event.is_set():
        try:
            client_soc, addr = server_soc.accept()

            # every client gets its own thread
            threading.Thread(target=handle_client, args=(client_soc, addr), daemon=True).start()

        except socket.timeout:
            # nobody connected, check again
            pass

    # let the client threads send STOP
    time.sleep(1)

    # print the result
    print(f'Solution: {solution}')
    print(f'Computers that worked: {clients_joined}')
    print(f'Time: {end_time - start_time:.2f} seconds')
    print(f'Found by: {solver}')

    server_soc.close()

# required to run main only when this file is started directly
if __name__ == '__main__':
    main()
