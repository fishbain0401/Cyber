import os
import win32api
import win32con
import win32process
import win32security


def check_python_process_privileges(pid=None, privilege=None):
    '''
    Accesses a process by its PID, checks all its privileges, and prints them.
    :param pid: The Process ID to check. If None, uses the current process.
    :param privilege: The Privilage that will be added / enabled on the current process.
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
            process_handle,
            win32con.TOKEN_QUERY | win32con.TOKEN_ADJUST_PRIVILEGES,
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

        # add / enable privilege
        if privilege:
            try:
                # get luid for the requested privilege
                priv_luid = win32security.LookupPrivilegeValue(None, privilege)

                # enable the privilege on the process token
                win32security.AdjustTokenPrivileges(
                    token, False, [(priv_luid, win32con.SE_PRIVILEGE_ENABLED)]
                )

                # check if privilege was not assigned to the token
                if win32api.GetLastError() != 0:
                    print(f"\nCould not enable {privilege} (not assigned to token)")
                else:
                    print(f"\nEnabled {privilege} successfully")

                # get updated list of all privileges in process' token
                privileges_tuple = win32security.GetTokenInformation(
                    token, win32security.TokenPrivileges
                )

                # printing the updated data
                print(f"\n=== Process {pid} Status: {status} (Updated) ===\n")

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

            except Exception as e:
                print(f"\nError enabling privilege {privilege}: {e}")

        # Clean up and close all handles
        win32api.CloseHandle(token)
        win32api.CloseHandle(process_handle)


if __name__ == "__main__":


    print("Checking custom PID process:")
    # Example PID: 7092
    pid = int(input("\nEnter PID: "))
    priv = input("\nEnter Privilege: ")
    check_python_process_privileges(pid, priv)