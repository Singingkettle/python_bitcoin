"""
Elliptic Curve Digital Signature Algorithm (ECDSA) implementation.

This module provides ECDSA key generation, signing, and verification
using the secp256k1 curve as used in Bitcoin.
"""

import secrets
import hashlib
from typing import Optional, Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature, decode_dss_signature
from cryptography.exceptions import InvalidSignature

from ..core.types import PrivateKey, PublicKey, Signature, Hash256
from .hash import hash160


# Bitcoin uses the secp256k1 curve
SECP256K1 = ec.SECP256K1()


class Key:
    """
    Represents a Bitcoin private/public key pair.
    
    This class handles ECDSA key generation, signing, and verification
    using the secp256k1 curve.
    """
    
    def __init__(self, private_key: Optional[PrivateKey] = None):
        """
        Initialize a Key instance.
        
        Args:
            private_key: 32-byte private key. If None, generates a new random key.
        """
        if private_key is None:
            self._private_key_obj = ec.generate_private_key(SECP256K1)
        else:
            if len(private_key) != 32:
                raise ValueError("Private key must be 32 bytes")
            
            private_key_int = int.from_bytes(private_key, 'big')
            self._private_key_obj = ec.derive_private_key(private_key_int, SECP256K1)
    
    @classmethod
    def from_private_key_bytes(cls, private_key: PrivateKey) -> 'Key':
        """
        Create a Key from private key bytes.
        
        Args:
            private_key: 32-byte private key
            
        Returns:
            Key instance
        """
        return cls(private_key)
    
    @classmethod
    def generate_new_key(cls) -> 'Key':
        """
        Generate a new random private key.
        
        Returns:
            Key instance with new random private key
        """
        return cls()
    
    def get_private_key_bytes(self) -> PrivateKey:
        """
        Get the private key as bytes.
        
        Returns:
            32-byte private key
        """
        private_value = self._private_key_obj.private_value
        return private_value.to_bytes(32, 'big')
    
    def get_public_key_bytes(self, compressed: bool = True) -> PublicKey:
        """
        Get the public key as bytes.
        
        Args:
            compressed: If True, returns compressed public key (33 bytes).
                       If False, returns uncompressed public key (65 bytes).
                       
        Returns:
            Public key bytes
        """
        public_key = self._private_key_obj.public_key()
        
        if compressed:
            # Compressed format: 0x02/0x03 + x coordinate
            return public_key.public_bytes(
                encoding=serialization.Encoding.X962,
                format=serialization.PublicFormat.CompressedPoint
            )
        else:
            # Uncompressed format: 0x04 + x coordinate + y coordinate
            return public_key.public_bytes(
                encoding=serialization.Encoding.X962,
                format=serialization.PublicFormat.UncompressedPoint
            )
    
    def get_address(self, compressed: bool = True) -> str:
        """
        Get the Bitcoin address corresponding to this key.
        
        Args:
            compressed: Whether to use compressed public key
            
        Returns:
            Bitcoin address string
        """
        public_key_bytes = self.get_public_key_bytes(compressed)
        public_key_hash = hash160(public_key_bytes)
        
        # Version byte for main network (0x00)
        versioned_hash = b'\x00' + public_key_hash
        
        # Calculate checksum (first 4 bytes of double SHA256)
        checksum = hashlib.sha256(hashlib.sha256(versioned_hash).digest()).digest()[:4]
        
        # Combine and encode in base58
        address_bytes = versioned_hash + checksum
        return base58_encode(address_bytes)
    
    def sign(self, message_hash: Hash256) -> Signature:
        """
        Sign a message hash using this private key.
        
        Args:
            message_hash: 32-byte hash to sign
            
        Returns:
            DER-encoded signature
        """
        if len(message_hash) != 32:
            raise ValueError("Message hash must be 32 bytes")
        
        signature = self._private_key_obj.sign(message_hash, ec.ECDSA(hashes.SHA256()))
        
        # Convert to DER format
        return signature
    
    def verify(self, signature: Signature, message_hash: Hash256, public_key: Optional[PublicKey] = None) -> bool:
        """
        Verify a signature against a message hash.
        
        Args:
            signature: DER-encoded signature to verify
            message_hash: 32-byte hash that was signed
            public_key: Public key to verify against (uses this key's public key if None)
            
        Returns:
            True if signature is valid
        """
        if len(message_hash) != 32:
            raise ValueError("Message hash must be 32 bytes")
        
        try:
            if public_key is None:
                # Use this key's public key
                public_key_obj = self._private_key_obj.public_key()
            else:
                # Load public key from bytes
                public_key_obj = ec.EllipticCurvePublicKey.from_encoded_point(SECP256K1, public_key)
            
            public_key_obj.verify(signature, message_hash, ec.ECDSA(hashes.SHA256()))
            return True
            
        except (InvalidSignature, ValueError):
            return False
    
    def __eq__(self, other: object) -> bool:
        """Check equality with another Key."""
        if not isinstance(other, Key):
            return NotImplemented
        return self.get_private_key_bytes() == other.get_private_key_bytes()
    
    def __repr__(self) -> str:
        """String representation for debugging (does not expose private key)."""
        public_key = self.get_public_key_bytes()
        return f"Key(public_key={public_key.hex()})"


def verify_signature(public_key: PublicKey, signature: Signature, message_hash: Hash256) -> bool:
    """
    Verify a signature without needing a Key instance.
    
    Args:
        public_key: Public key bytes
        signature: DER-encoded signature
        message_hash: 32-byte hash that was signed
        
    Returns:
        True if signature is valid
    """
    try:
        public_key_obj = ec.EllipticCurvePublicKey.from_encoded_point(SECP256K1, public_key)
        public_key_obj.verify(signature, message_hash, ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, ValueError):
        return False


def recover_public_key(signature: Signature, message_hash: Hash256, recovery_id: int) -> Optional[PublicKey]:
    """
    Recover the public key from a signature and message hash.
    
    This is more complex and not implemented in the basic version.
    Bitcoin transactions don't typically require key recovery.
    
    Args:
        signature: Signature bytes
        message_hash: Original message hash
        recovery_id: Recovery ID (0-3)
        
    Returns:
        Recovered public key or None if recovery fails
    """
    # This would require implementing ECDSA key recovery
    # For now, return None to indicate it's not implemented
    return None


# === Base58 Encoding (for Bitcoin addresses) ===

BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def base58_encode(data: bytes) -> str:
    """
    Encode bytes in Base58 format (Bitcoin style).
    
    Args:
        data: Bytes to encode
        
    Returns:
        Base58 encoded string
    """
    # Count leading zeros
    leading_zeros = 0
    for byte in data:
        if byte == 0:
            leading_zeros += 1
        else:
            break
    
    # Convert to integer
    num = int.from_bytes(data, 'big')
    
    # Encode in base58
    encoded = ""
    while num > 0:
        num, remainder = divmod(num, 58)
        encoded = BASE58_ALPHABET[remainder] + encoded
    
    # Add leading zeros as '1' characters
    encoded = "1" * leading_zeros + encoded
    
    return encoded


def base58_decode(encoded: str) -> bytes:
    """
    Decode a Base58 encoded string.
    
    Args:
        encoded: Base58 encoded string
        
    Returns:
        Decoded bytes
    """
    # Count leading '1' characters
    leading_ones = 0
    for char in encoded:
        if char == '1':
            leading_ones += 1
        else:
            break
    
    # Decode from base58
    num = 0
    for char in encoded:
        if char not in BASE58_ALPHABET:
            raise ValueError(f"Invalid character '{char}' in base58 string")
        num = num * 58 + BASE58_ALPHABET.index(char)
    
    # Convert to bytes
    byte_length = (num.bit_length() + 7) // 8
    decoded = num.to_bytes(byte_length, 'big')
    
    # Add leading zeros
    decoded = b'\x00' * leading_ones + decoded
    
    return decoded