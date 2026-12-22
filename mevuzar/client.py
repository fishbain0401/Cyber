import hashlib
import multiprocessing
import socket
import sys

PORT = 5555

def send_line(soc, text):
    '''
    Send one line of text to the server.
    :param soc: the socket connected to the server
    :param text: the message to send, without the \n
    '''
    # every message ends with a newline
    soc.sendall((text + '\n').encode('utf-8'))

def search_range(start, end, target_hash, digits):
    '''
    Check every number in a range.
    :param start: first number to check
    :param end: end of the range, this number is not checked
    :param target_hash: the md5 hash we are looking for
    :param digits: length of the secret number
    :return: the number whose md5 matches target_hash, or None if it is not in this range
    '''
    found = None

    # try every number in the range
    for number in range(start, end):
        # turn the number into a string with leading zeros
        candidate = str(number).zfill(digits).encode('utf-8')

        # compare the hash with the target
        if hashlib.md5(candidate).hexdigest() == target_hash:
            found = number
            break

    return found

def split_block(start, end, parts):
    '''
    Split one block into equal sub-ranges.
    :param start: first number of the block
    :param end: end of the block
    :param parts: number of sub-ranges to create
    :return: list of (sub_start, sub_end) tuples
    '''
    # size of each piece
    step = -(-(end - start) // parts)
    ranges = []

    # build the pieces
    for i in range(parts):
        sub_start = start + i * step
        sub_end = min(sub_start + step, end)

        # skip empty pieces
        if sub_start < sub_end:
            ranges.append((sub_start, sub_end))

    return ranges

def search_block(pool, start, end, cores, target_hash, digits):
    '''
    Search one block using all the cores of this computer.
    :param pool: the multiprocessing.Pool with one worker per core
    :param start: first number of the block
    :param end: end of the block
    :param cores: number of CPU cores of this computer
    :param target_hash: the md5 hash we are looking for
    :param digits: length of the secret number
    :return: the number that matches target_hash, or None if the block does not contain it
    '''
    ranges = split_block(start, end, cores)
    results = []
    found = None

    # give every core its own sub range, they all run at the same time
    for sub_start, sub_end in ranges:
        result = pool.apply_async(search_range, (sub_start, sub_end, target_hash, digits))
        results.append(result)

    # wait for every core to finish and see if one of them found the number
    for result in results:
        number = result.get()

        if number is not None:
            found = number

    return found

def work_loop(soc, reader, pool, cores, target_hash, digits):
    '''
    Ask for a block, search it, and report until told to stop.
    :param soc: the socket connected to the server
    :param reader: file-like object used to read lines from the socket
    :param pool: the multiprocessing.Pool with one worker per core
    :param cores: number of CPU cores of this computer
    :param target_hash: the md5 hash we are looking for
    :param digits: length of the secret number
    '''
    # first ask for work
    send_line(soc, 'REQUEST')

    running = True
    while running:
        reply = reader.readline().split()

        if not reply or reply[0] == 'STOP':
            # server closed the connection or stopped the work
            running = False

        elif reply[0] == 'BLOCK':
            start = int(reply[1])
            end = int(reply[2])

            # print the block we got
            print(f'Working on block: {start} - {end}')
            found = search_block(pool, start, end, cores, target_hash, digits)

            if found is not None:
                # report the number, the server will verify it
                print('Found a candidate:', found)
                send_line(soc, 'FOUND ' + str(found))

            else:
                # nothing here, ask for the next block
                send_line(soc, 'REQUEST')

        else:
            # unknown message from the server
            running = False

def main():
    '''
    Connect to the server, start one worker process per core, and do the work.
    '''
    # the server address comes from the command line, default is this computer
    server_ip = '192.168.4.101'
    if len(sys.argv) > 1:
        server_ip = sys.argv[1]

    cores = multiprocessing.cpu_count()

    try:
        # connect to the server
        soc = socket.create_connection((server_ip, PORT))
        reader = soc.makefile('r', encoding='utf-8')

        # say hello: how many cores we have and who we are
        send_line(soc, 'HELLO ' + str(cores) + ' ' + socket.gethostname())

        # the server answers with the hash to crack and the length of the number
        answer = reader.readline().split()

        if len(answer) == 3 and answer[0] == 'TARGET':
            target_hash = answer[1]
            digits = int(answer[2])
            print(f'Connected. Cores: {cores} ,target: {target_hash}')

            # create the worker processes once and use them for every block
            with multiprocessing.Pool(cores) as pool:
                work_loop(soc, reader, pool, cores, target_hash, digits)

        soc.close()

    except OSError:
        # server unreachable, or it shut down while we were working
        print('Connection to the server ended.')

    print('Client finished.')


# required on Windows, otherwise every worker process starts its own copy of the program
if __name__ == '__main__':
    main()