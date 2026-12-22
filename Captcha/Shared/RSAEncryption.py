import warnings
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding

try:
    from cryptography.utils import CryptographyDeprecationWarning
    warnings.filterwarnings("ignore", category=CryptographyDeprecationWarning)
except ImportError:
    pass

class RSAEncryption:
    def __init__(self):
        '''
        Initializes RSA by generating a private and public key pair
        '''
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048
        )
        self.public_key = self.private_key.public_key()

    def get_public_key_pem(self):
        '''
        Converts the public key to PEM format for transmission
        :return: bytes representing the public key in PEM format
        '''
        return self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

    @staticmethod
    def encrypt_chunks(public_key_pem, data):
        '''
        Encrypts data by splitting it into chunks for RSA 2048
        :param public_key_pem: the receiver's public key bytes
        :param data: data to encrypt (string or bytes)
        :return: encrypted bytes
        '''
        try:
            if isinstance(data, str):
                data = data.encode()
            pub_key = serialization.load_pem_public_key(public_key_pem)
            chunk_size = 190
            encrypted_full = b""
            for i in range(0, len(data), chunk_size):
                chunk = data[i: i + chunk_size]
                encrypted_chunk = pub_key.encrypt(
                    chunk,
                    padding.OAEP(
                        mgf=padding.MGF1(algorithm=hashes.SHA256()),
                        algorithm=hashes.SHA256(),
                        label=None
                    )
                )
                encrypted_full += encrypted_chunk
            return encrypted_full
        except Exception as e:
            print("Debug: RSA encryption failed: " + str(e))
            return None

    def decrypt_chunks(self, encrypted_data):
        '''
        Decrypts data using the instance's private key
        :param encrypted_data: the total encrypted bytes
        :return: decrypted bytes
        '''
        decrypted_full = b""
        block_size = 256
        ret = None
        try:
            if encrypted_data:
                for i in range(0, len(encrypted_data), block_size):
                    chunk = encrypted_data[i: i + block_size]
                    if len(chunk) < block_size:
                        break
                    decrypted_chunk = self.private_key.decrypt(
                        chunk,
                        padding.OAEP(
                            mgf=padding.MGF1(algorithm=hashes.SHA256()),
                            algorithm=hashes.SHA256(),
                            label=None
                        )
                    )
                    decrypted_full += decrypted_chunk
                ret = decrypted_full.rstrip(b'\x00')
        except Exception as e:
            print("Debug: RSA decryption failed: " + str(e))
            ret = None
        return ret

# Test
if __name__ == "__main__":
    print("Testing RSAEncryption Class...")
    rsa_obj = RSAEncryption()
    original_msg = "Test Message 2026"

    pub_key = rsa_obj.get_public_key_pem()
    print("Public Key Exported.")

    encrypted = RSAEncryption.encrypt_chunks(pub_key, original_msg)
    if encrypted:
        print(f"Encryption successful. Encrypted size: {len(encrypted)}")
        decrypted = rsa_obj.decrypt_chunks(encrypted)
        if decrypted and decrypted.decode() == original_msg:
            print("RSA Test Passed: Message matches!")
        else:
            print("RSA Test Failed: Content mismatch.")
    else:
        print("RSA Test Failed: Encryption returned None.")