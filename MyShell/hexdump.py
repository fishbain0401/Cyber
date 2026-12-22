import sys

BYTES_PER_LINE = 16

def format_line(offset, chunk):
    '''
    Build one hexdump line: the offset, the bytes in hex and the printable characters.
    :param offset: the position of the first byte of the chunk in the file
    :param chunk: up to 16 bytes read from the file
    :return: the formatted line
    '''
    hex_bytes = ' '.join('{:02x}'.format(byte) for byte in chunk)
    hex_part = hex_bytes.ljust(BYTES_PER_LINE * 3 - 1)
    text_part = ''.join(chr(byte) if 32 <= byte < 127 else '.' for byte in chunk)

    ret = '{:04x}  {}   {}'.format(offset, hex_part, text_part)
    return ret

def main():
    '''
    Print the file given as a parameter in hexadecimal form.
    '''
    if len(sys.argv) < 2:
        # wrong syntax
        print('Usage: hexdump <path to file>')
    else:
        file = None
        try:
            file = open(sys.argv[1], 'rb')
        except OSError:
            print('File not found - ' + sys.argv[1])

        if file is not None:
            offset = 0
            chunk = file.read(BYTES_PER_LINE)
            while chunk:
                print(format_line(offset, chunk))
                offset += len(chunk)
                chunk = file.read(BYTES_PER_LINE)
            file.close()

if __name__ == '__main__':
    main()