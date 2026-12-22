import os
import sys
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXTERNAL_CMDS = ['ls', 'hexdump', 'grep']


def get_prompt():
    '''
    Build the prompt string that includes the current working directory.
    :return: the prompt text, for example C:\\Itamar\Python >>>
    '''
    current_dir = os.getcwd()
    ret = current_dir + ' >>> '
    return ret

def parse_line(line):
    '''
    Parse a full input line into a list of commands and an optional output file.
    :param line: the raw text typed by the user
    :return: a tuple of (list of commands, output file name or None), or None if error
    '''
    output_file = None
    commands = []
    is_valid = True

    # check for output redirection
    if '>' in line:
        parts = line.split('>')
        if len(parts) != 2:
            print('The syntax of the command is incorrect.')
            is_valid = False
        else:
            # FIX: keep the command part as a string from index 0
            line = parts[0]
            output_file = parts[1].strip().strip('"')
            if not output_file:
                print('The syntax of the command is incorrect.')
                is_valid = False

    if is_valid:
        # split into commands by pipe character
        stages = line.split('|')

        for stage in stages:
            raw_tokens = stage.split()
            if not raw_tokens:
                print('The syntax of the command is incorrect.')
                is_valid = False
                break

            # remove quotes from arguments
            clean_tokens = []
            for t in raw_tokens:
                clean_tokens.append(t.strip('"'))

            commands.append(clean_tokens)

    # single return path
    ret = None
    if is_valid:
        ret = (commands, output_file)
    return ret

def handle_builtin(cmd, args):
    '''
    Run a built-in command and return its output as a string.
    :param cmd: the command name
    :param args: list of arguments
    :return: the string output, or None if not a built-in
    '''
    cmd = cmd.lower()
    ret = None

    if cmd == '?':
        help_lines = [
            'hello   - print hello and the current user name',
            'ls      - list the content of a directory',
            'hexdump - print a file in hexadecimal form',
            'grep    - print lines that contain a given string',
            'cd      - change directory (supports \\ and ..)',
            'exit    - close the shell'
        ]
        ret = '\n'.join(help_lines) + '\n'

    elif cmd == 'hello':
        user_name = os.getlogin()
        ret = 'hello ' + user_name + '\n'

    elif cmd == 'cd':
        if not args:
            ret = os.getcwd() + '\n'
        else:
            try:
                os.chdir(args[0])
                ret = ''
            except OSError:
                ret = 'The system cannot find the path specified.\n'

    return ret

def main():
    '''
    Run the shell loop: show the prompt, read a command and execute it until exit.
    '''
    while True:
        # get input from the user
        line = input(get_prompt())

        if not line.strip():
            continue

        # parse the line and check if it failed (returned None)
        parsed = parse_line(line)
        if parsed is None:
            continue

        commands, out_file = parsed

        # check for exit command
        if len(commands) == 1 and commands[0][0].lower() == 'exit' and out_file is None:
            break

        data = None
        syntax_ok = True

        for cmd_tokens in commands:
            cmd = cmd_tokens[0].lower()
            args = cmd_tokens[1:]

            if cmd == 'exit':
                print('exit cannot be used with a pipe or a redirect.')
                syntax_ok = False
                break

            builtin = handle_builtin(cmd, args)
            if builtin is not None:
                data = builtin
            elif cmd in EXTERNAL_CMDS:
                bat_path = os.path.join(BASE_DIR, cmd + '.bat')
                ret_sub = subprocess.run([bat_path] + args, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                if ret_sub.stderr:
                    # DEBUG
                    print(ret_sub.stderr, end='')
                data = ret_sub.stdout
            else:
                print("'" + cmd + "' is not recognized. Type ? for the list of commands.")
                syntax_ok = False
                break

        if not syntax_ok:
            continue

        if out_file is None:
            print(data, end='')
        else:
            try:
                file = open(out_file, 'w')
                file.write(data)
                file.close()
            except OSError:
                print('Cannot write to the file: ' + out_file)


if __name__ == '__main__':
    main()
