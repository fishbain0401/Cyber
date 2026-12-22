import os
import sys
import time

DATE_FORMAT = '%d/%m/%Y  %H:%M'
SIZE_WIDTH = 14


def format_entry(folder, name):
    '''
    Build one output line for a file or a folder, in the style of the dir command.
    :param folder: the folder that contains the entry
    :param name: the name of the entry
    :return: a line with the modification date, the size (or <DIR>) and the name
    '''
    full_path = os.path.join(folder, name)
    info = None

    try:
        info = os.stat(full_path)
    except OSError:
        line = name

    if info is not None:
        modified = time.strftime(DATE_FORMAT, time.localtime(info.st_mtime))
        if os.path.isdir(full_path):
            size_text = '<DIR>'.rjust(SIZE_WIDTH)
        else:
            size_text = '{:,}'.format(info.st_size).rjust(SIZE_WIDTH)
        line = modified + '  ' + size_text + ' ' + name

    ret = line
    return ret

def main():
    '''
    Print the content of the folder given as a parameter, or of the current folder.
    '''
    folder = '.'
    # check sys.argv length correctly since index 0 is the script name
    if len(sys.argv) > 1:
        folder = sys.argv[1]

    if not os.path.isdir(folder):
        print('The system cannot find the path specified.')
    else:
        raw_names = None
        try:
            raw_names = os.listdir(folder)
        except OSError:
            print('Access is denied.')

        if raw_names is not None:
            names = sorted(raw_names, key=str.lower)
            for name in names:
                print(format_entry(folder, name))

if __name__ == '__main__':
    main()