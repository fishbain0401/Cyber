import win32api
import win32con
import win32process
import win32security


def check_python_process_privileges():
    '''
    Accesses the current Python process directly, checks all its privileges, and prints them.
    :return: void
    '''
    # default values for vars
    token = None
    is_elevated = False
    privileges_tuple = []

    # get handle to the current python process
    current_process_handle = win32process.GetCurrentProcess()

    try:
        # open the access token of the current python process
        token = win32security.OpenProcessToken(
            current_process_handle, win32con.TOKEN_QUERY
        )

        # check if python is running as administrator (elevated)
        is_elevated = win32security.GetTokenInformation(
            token, win32security.TokenElevation
        )

        # get list of all privileges in python's token
        privileges_tuple = win32security.GetTokenInformation(
            token, win32security.TokenPrivileges
        )

    except Exception as e:
        print(e)
        # close token handle if failed
        if token:
            win32api.CloseHandle(token)

    if privileges_tuple:
        if is_elevated:
            status = "Administrator"
        else:
            status = "Standard user"

        # printing the data
        print(f"\n=== Current Python Process Status: {status} ===\n")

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

        # Clean up and close the token handle
        win32api.CloseHandle(token)


if __name__ == "__main__":
    check_python_process_privileges()
