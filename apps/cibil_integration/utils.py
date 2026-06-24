import logging,requests
import base64,json
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from django.conf import settings
import os

logger = logging.getLogger(__name__)
class CibilReportEncryptionUtility:
    @staticmethod
    def pad(data):
        padding_length = 16 - (len(data) % 16)
        padding = bytes([padding_length]) * padding_length
        logger.debug(f"Padding data: input length={len(data)}, padding_length={padding_length}")
        return data + padding

    @staticmethod
    def unpad(data):
        padding_length = data[-1]
        logger.debug(f"Unpadding data: padding_length={padding_length}")
        if padding_length < 1 or padding_length > 16:
            raise ValueError(f"Invalid padding length: {padding_length}")
        return data[:-padding_length]

    @staticmethod
    def encrypt_data(raw_text):
        try:
            logger.debug(f"Encrypting data: {raw_text[:100]}...")  # Truncate for brevity
            if not isinstance(raw_text, str):
                raw_text = str(raw_text)
            raw_text = raw_text.encode('utf-8')
            key = base64.b64decode(settings.SECRET_KEY_AES)
            if len(key) not in [16, 24, 32]:
                raise ValueError("AES key must be 16, 24, or 32 bytes long")
            logger.debug(f"Using key: {settings.SECRET_KEY_AES}")
            iv = get_random_bytes(16)
            logger.debug(f"Generated IV: {base64.b64encode(iv).decode('utf-8')}")
            cipher = AES.new(key, AES.MODE_CBC, iv)
            padded_text = CibilReportEncryptionUtility.pad(raw_text)
            encrypted_bytes = cipher.encrypt(padded_text)
            encrypted_data = iv + encrypted_bytes
            result = base64.b64encode(encrypted_data).decode('utf-8')
            logger.info(f"Encryption successful: {result[:100]}...")
            return result
        except Exception as e:
            logger.error(f"Encryption error: {str(e)}")
            raise

    @staticmethod       
    def decrypt_data(encrypted_text):
        try:
            logger.debug(f"Decrypting ciphertext: {encrypted_text[:100]}...")
            key = base64.b64decode(settings.SECRET_KEY_AES)
            if len(key) not in [16, 24, 32]:
                raise ValueError("AES key must be 16, 24, or 32 bytes long")
            logger.debug(f"Using key: {settings.SECRET_KEY_AES}")
            encrypted_data = base64.b64decode(encrypted_text)
            if len(encrypted_data) < 16:
                raise ValueError("Ciphertext too short to contain IV")
            iv = encrypted_data[:16]
            logger.debug(f"Extracted IV: {base64.b64encode(iv).decode('utf-8')}")
            ciphertext = encrypted_data[16:]
            cipher = AES.new(key, AES.MODE_CBC, iv)
            decrypted_padded = cipher.decrypt(ciphertext)
            result = CibilReportEncryptionUtility.unpad(decrypted_padded).decode('utf-8')
            logger.info(f"Decryption successful: {result[:100]}...")
            return result
        except Exception as e:
            logger.error(f"Decryption error: {str(e)}")
            raise

    @staticmethod
    def generate_aes_key(length=32):
        if length not in [16, 24, 32]:
            raise ValueError("AES key length must be 16, 24, or 32 bytes")
        key = base64.b64encode(get_random_bytes(length)).decode('utf-8')
        logger.info(f"Generated AES key: {key}")
        return key



class GetIpAddressesUtility:

    @staticmethod
    def get_client_ips(request):
        """
        Extract client's public IP and proxy IPs.
        Attempts to fetch real public IP via external API if only private IP is found.
        """
        x_forwarded_for = request.headers.get('X-Forwarded-For')
        remote_addr = request.headers.get('Remote-Addr')

        if not x_forwarded_for:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if not remote_addr:
            remote_addr = request.META.get('REMOTE_ADDR')

        if x_forwarded_for:
            ip_list = [ip.strip() for ip in x_forwarded_for.split(',')]
            client_public_ip = ip_list[0] if ip_list else None
            proxy_ips = ip_list[1:] if len(ip_list) > 1 else []
        else:
            client_public_ip = remote_addr
            proxy_ips = []

        print(f"🔹 Extracted IPs → Public Candidate: {client_public_ip}, Proxy Chain: {proxy_ips}")
        logger.debug(f"Extracted IPs → Public Candidate: {client_public_ip}, Proxy Chain: {proxy_ips}")

        # If IP is private, try getting the real public IP
        # if client_public_ip and client_public_ip.startswith(("192.", "10.", "172.")):
        #     try:
        #         response = requests.get("https://api.ipify.org?format=json", timeout=5)
        #         if response.status_code == 200:
        #             public_ip = response.json().get("ip")
        #             print(f"🌍 Resolved real public IP from ipify: {public_ip}")
        #             logger.info(f"Resolved public IP via ipify: {public_ip}")
        #             client_public_ip = public_ip
        #         else:
        #             print("⚠️ ipify request failed, keeping private IP")
        #     except Exception as e:
        #         print(f"❌ Failed to fetch public IP: {e}")
        #         logger.error(f"Failed to fetch public IP: {e}")

        # print(f"✅ Final IPs → Public: {client_public_ip}, Proxy: {proxy_ips}")
        # logger.debug(f"Final IPs → Public: {client_public_ip}, Proxy: {proxy_ips}")

        return client_public_ip, proxy_ips



  
