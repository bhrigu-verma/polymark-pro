import os
import secrets
from cryptography.fernet import Fernet
from eth_account import Account
from backend.config import get_settings

settings = get_settings()

# In a real production app, this key should be in a secure vault (e.g., AWS KMS, HashiCorp Vault)
# For this prototype, we'll generate one if not set, but ideally it should be in env
_SECRET_KEY = os.getenv("WALLET_ENCRYPTION_KEY", Fernet.generate_key().decode())
cipher_suite = Fernet(_SECRET_KEY.encode())

class WalletService:
    @staticmethod
    def generate_wallet():
        """Generates a new Ethereum wallet."""
        account = Account.create()
        return {
            "address": account.address,
            "private_key": account.key.hex(),
            "mnemonic": account.encrypt(os.urandom(32)) # Just a placeholder for mnemonic if we used HD wallet
        }

    @staticmethod
    def encrypt_private_key(private_key: str) -> str:
        """Encrypts a private key."""
        if private_key.startswith("0x"):
            private_key = private_key[2:]
        return cipher_suite.encrypt(private_key.encode()).decode()

    @staticmethod
    def decrypt_private_key(encrypted_key: str) -> str:
        """Decrypts a private key."""
        return cipher_suite.decrypt(encrypted_key.encode()).decode()

    @staticmethod
    def get_account_from_private_key(private_key: str):
        """Returns an eth_account object from private key."""
        if not private_key.startswith("0x"):
            private_key = "0x" + private_key
        return Account.from_key(private_key)

    @staticmethod
    def sign_message(message: str, private_key: str) -> str:
        """Signs a message with the private key."""
        account = WalletService.get_account_from_private_key(private_key)
        # This is a standard Ethereum message signature
        # Polymarket CLOB often uses EIP-712, handled by py-clob-client
        from eth_account.messages import encode_defunct
        signable_message = encode_defunct(text=message)
        signed_message = account.sign_message(signable_message)
        return signed_message.signature.hex()
