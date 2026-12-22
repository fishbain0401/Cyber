import socket
import threading
from Final_Project.Shared.RSAEncryption import RSAEncryption


class ClientComm():
    def __init__(self, serverIp, port, recvQ):
        '''
        Initializes the Client and starts the background receiver thread.
        :param serverIp: string, Server's address.
        :param port: int, Server's port.
        :param recvQ: queue.Queue, for logic processing.
        '''
        self.my_sock = socket.socket()
        self.recvQ = recvQ
        self.server_pub_key = None
        self.rsa = RSAEncryption()
        self.is_connected = False
        threading.Thread(target=self._mainLoop, args=(serverIp, port,), daemon=True).start()

    def _recv_by_size(self, size):
        '''
        Internal helper to receive data by exact byte count.
        :param size: int, number of bytes.
        :return: bytes or None.
        '''
        data = b""
        try:
            while len(data) < size:
                chunk = self.my_sock.recv(min(size - len(data), 1024))
                if not chunk:
                    data =  None
                data += chunk
        except Exception as e:
            print("Debug: Client receiver error: " + str(e))
            data =  None
        return data

    def _mainLoop(self, ip, port):
        '''
        Connects to the Server and handles the RSA handshake.
        :param ip: string, Server IP.
        :param port: int, Server port.
        '''
        try:
            self.my_sock.connect((ip, port))
            h = self._recv_by_size(8)
            if h:
                self.server_pub_key = self._recv_by_size(int(h.decode()))
                self.send_msg(self.rsa.get_public_key_pem())
                self.is_connected = True

                while self.is_connected:
                    h = self._recv_by_size(8)

                    if not h:
                        break

                    content = self._recv_by_size(int(h.decode()))

                    if not content:
                        break

                    dec = self.rsa.decrypt_chunks(content)

                    if dec: self.recvQ.put(dec.decode())

        except Exception as e:
            print("Debug: Client main loop error: " + str(e))
        self.is_connected = False
        self.my_sock.close()

    def send_encrypted_msg(self, msg):
        '''
        Encrypts a message with Server's public key and sends it.
        :param msg: string or bytes, message content.
        '''
        if self.is_connected and self.server_pub_key:
            try:
                enc = RSAEncryption.encrypt_chunks(self.server_pub_key, msg)
                header = str(len(enc)).zfill(8).encode()
                self.my_sock.send(header + enc)
            except Exception as e:
                print("Debug: Client send encrypted error: " + str(e))
                self.is_connected = False

    def send_msg(self, msg):
        '''
        Sends an unencrypted message with a header.
        :param msg: content to send.
        '''
        try:
            if isinstance(msg, str): msg = msg.encode()
            header = str(len(msg)).zfill(8).encode()
            self.my_sock.send(header)
            self.my_sock.send(msg)
        except Exception as e:
            print("Debug: Client send error: " + str(e))