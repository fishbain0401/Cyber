import os
import win32api
import win32con
import win32process
import win32security


def check_python_process_privileges(pid=None):
    '''
    Accesses a process by its PID, checks all its privileges, and prints them.
    :param pid: The Process ID to check. If None, uses the current process.
    :return: void
    '''
    # If no PID, use the current process ID
    if pid is None:
        pid = os.getpid()

    # default values for vars
    process_handle = None
    token = None
    is_elevated = False
    privileges_tuple = []

    try:
        # open the process using its PID
        process_handle = win32api.OpenProcess(
            win32con.PROCESS_QUERY_INFORMATION, False, pid
        )

        # open the access token of the target process
        token = win32security.OpenProcessToken(
            process_handle, win32con.TOKEN_QUERY
        )

        # check if process is running as administrator (elevated)
        is_elevated = win32security.GetTokenInformation(
            token, win32security.TokenElevation
        )

        # get list of all privileges in process' token
        privileges_tuple = win32security.GetTokenInformation(
            token, win32security.TokenPrivileges
        )

    except Exception as e:
        print(f"Error accessing process {pid}: {e}")
        # close token and process handles if they were opened before the failure
        if token:
            win32api.CloseHandle(token)
        if process_handle:
            win32api.CloseHandle(process_handle)

    if privileges_tuple:
        if is_elevated:
            status = "Administrator"
        else:
            status = "Standard user"

        # printing the data
        print(f"\n=== Process {pid} Status: {status} ===\n")

        print(f"{'Privilege Name':<35} | {'Status':<10}")
        print("-" * 50)

        for luid, attributes in privileges_tuple:
            try:
                # get privilege name
                priv_name = win32security.LookupPrivilegeName(None, luid)
            except Exception:
                priv_name = f"Unknown_LUID_{luid}"

            # print privilege state
            if attributes & win32con.SE_PRIVILEGE_ENABLED:
                priv_status = "Enabled"
            elif attributes & win32con.SE_PRIVILEGE_ENABLED_BY_DEFAULT:
                priv_status = "Default"
            else:
                priv_status = "Disabled"

            print(f"{priv_name:<35} | {priv_status:<10}")

        # Clean up and close all handles
        win32api.CloseHandle(token)
        win32api.CloseHandle(process_handle)


if __name__ == "__main__":

    print("Checking current process:")
    check_python_process_privileges()

    print("Checking custom PID process:")
    # Example PID: 7092
    pid = int(input("\nEnter PID: "))
    check_python_process_privileges(pid)
