import sys


def read_lines(path):
    '''
    Read the lines to search, either from a file or from stdin.
    :param path: the path of the file, or None to read from stdin (for example from a pipe)
    :return: the list of lines
    '''
    lines = []
    if path is None:
        lines = sys.stdin.read().splitlines()
    else:
        try:
            file = open(path, 'r', errors='replace')
            lines = file.read().splitlines()
            file.close()
        except OSError:
            print('File not found - ' + str(path))

    ret = lines
    return ret

def find_matches(lines, text):
    '''
    Find the lines that contain the given text.
    :param lines: the list of lines to search
    :param text: the text to look for
    :return: a list of strings in the format "line number: line content"
    '''
    matches = []
    for number, line in enumerate(lines, start=1):
        if text in line:
            matches.append(str(number) + ': ' + line)

    ret = matches
    return ret

def main():
    '''
    Print the lines that contain a string, from a file or from stdin.
    '''
    if len(sys.argv) < 2:
        print('Usage: grep <string> [path to file]')
    else:
        # first argument is the string, optional second is the file path
        text = sys.argv[1]
        path = None
        if len(sys.argv) > 2:
            path = sys.argv[2]

        lines_list = read_lines(path)

        if lines_list:
            for match in find_matches(lines_list, text):
                print(match)

if __name__ == '__main__':
    main()