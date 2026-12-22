import socket
import select
import threading
from Final_Project.Shared.RSAEncryption import RSAEncryption

class ServerComm():
    def __init__(self, port, recvQ):
        '''
        Initializes the Server with select-based multiplexing and RSA keys.
        :param port: The port to listen on.
        :param recvQ: The queue to store incoming messages as bytes.
        '''
        self.server = socket.socket()
        self.recvQ = recvQ
        self.open_clients = {}       # socket -> addr tuple
        self.client_keys = {}        # socket -> public_key bytes
        self.pending_handshake = set()    # sockets currently doing key exchange in a thread
        self.disconnected_addrs = set()   # addrs that dropped — polled by game_loop
        self.rsa = RSAEncryption()
        threading.Thread(target=self._mainLoop, args=(port,), daemon=True).start()

    def _recv_by_size(self, sock, size):
        '''
        Receives an exact amount of bytes from a socket.
        :param sock: The source socket.
        :param size: Number of bytes to read.
        :return: Data received or None.
        '''
        data = b""
        try:
            while len(data) < size:
                chunk = sock.recv(min(size - len(data), 1024))
                if not chunk:
                    data =  None
                data += chunk
        except Exception as e:
            print("Debug: Recv error: " + str(e))
            data =  None
        return data

    def _mainLoop(self, port):
        '''
        Main loop handling new connections and key exchange.
        '''
        try:
            self.server.bind(("0.0.0.0", port))
            self.server.listen(5)
        except Exception as e:
            print("Debug: Bind error: " + str(e))
            return

        while True:
            try:
                all_sockets = [self.server] + list(self.open_clients.keys())
                rlist, _, _ = select.select(all_sockets, [], [], 0.1)

                for current_sock in rlist:
                    if current_sock is self.server:
                        client, addr = self.server.accept()
                        self.open_clients[client] = addr

                        # Send Server public key
                        pub_pem = self.rsa.get_public_key_pem()
                        self.send_msg(client, pub_pem, is_socket=True)

                    else:
                        if current_sock not in self.client_keys:
                            # Spawn a thread for the key exchange so the select loop stays unblocked
                            if current_sock not in self.pending_handshake:
                                self.pending_handshake.add(current_sock)
                                threading.Thread(
                                    target=self._do_key_exchange,
                                    args=(current_sock,),
                                    daemon=True
                                ).start()

                        else:
                            self._handle_client_data(current_sock)

            except Exception as e:
                print("Debug: Main loop exception: " + str(e))

    def _do_key_exchange(self, sock):
        '''
        Receives the client's public key in a dedicated thread to avoid blocking the select loop.
        :param sock: The client socket performing the handshake.
        '''
        # Receive the 8-byte length header for the client's public key
        h = self._recv_by_size(sock, 8)
        if h:
            length = int(h.decode())
            # Receive the actual public key bytes
            c_key = self._recv_by_size(sock, length)
            if c_key:
                self.client_keys[sock] = c_key
            else:
                self._close_client(sock)
        else:
            self._close_client(sock)
        # Always remove from pending regardless of success or failure
        self.pending_handshake.discard(sock)

    def _handle_client_data(self, sock):
        '''
        Decrypts data and puts it into the queue as raw bytes.
        '''
        header_raw = self._recv_by_size(sock, 8)
        if header_raw:
            try:
                data_len = int(header_raw.decode())
                enc_data = self._recv_by_size(sock, data_len)

                if enc_data:
                    decrypted = self.rsa.decrypt_chunks(enc_data)

                    if decrypted:
                        self.recvQ.put((self.open_clients[sock], decrypted))

                else:
                    self._close_client(sock)

            except Exception as e:
                print("Debug: Decryption/Queue error: " + str(e))
                self._close_client(sock)

        else:
            self._close_client(sock)

    def _close_client(self, sock):
        '''
        Closes socket and removes from tracking. Records the addr in disconnected_addrs.
        '''
        # Save addr before deletion so game_loop can detect the dropout
        if sock in self.open_clients:
            self.disconnected_addrs.add(self.open_clients[sock])
            del self.open_clients[sock]
        if sock in self.client_keys:
            del self.client_keys[sock]
        # Clean up any pending handshake state for this socket
        self.pending_handshake.discard(sock)
        sock.close()

    def send_encrypted_msg(self, target_addr, msg):
        '''
        Encrypts and sends a message to a specific IP.
        '''
        target_sock = None
        for s, addr in self.open_clients.items():
            if addr == target_addr:
                target_sock = s
                break

        if target_sock and target_sock in self.client_keys:
            try:
                encrypted = RSAEncryption.encrypt_chunks(self.client_keys[target_sock], msg)
                header = str(len(encrypted)).zfill(8).encode()
                target_sock.send(header + encrypted)
            except Exception as e:
                print(f"DEBUG: Socket send error to {target_addr}: {e}")

    def send_msg(self, target, msg, is_socket=False):
        '''
        Sends a plain message with a header.
        '''
        sock = target if is_socket else None
        if not is_socket:
            for s, ip in self.open_clients.items():
                if ip == target: sock = s; break
        if sock:
            try:
                if isinstance(msg, str): msg = msg.encode()
                header = str(len(msg)).zfill(8).encode()
                sock.send(header + msg)
            except Exception as e:
                print("Debug: Send error: " + str(e))