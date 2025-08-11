"""
Core data types and exceptions for the Bitcoin implementation.

This module provides common types, exceptions, and base classes used
throughout the Bitcoin codebase.
"""

from typing import TypeAlias, NewType, Union
from enum import Enum
import struct

# === Type Aliases ===
Hash256: TypeAlias = bytes  # 32-byte SHA256 hash
Address: TypeAlias = str    # Bitcoin address string
PrivateKey: TypeAlias = bytes   # 32-byte private key
PublicKey: TypeAlias = bytes    # Compressed or uncompressed public key
Signature: TypeAlias = bytes    # DER-encoded ECDSA signature

# === New Types ===
Satoshis = NewType('Satoshis', int)  # Amount in satoshis
BlockHeight = NewType('BlockHeight', int)  # Block height
Nonce = NewType('Nonce', int)  # Mining nonce


class NetworkType(Enum):
    """Bitcoin network types."""
    MAINNET = "mainnet"
    TESTNET = "testnet"  
    DEVNET = "devnet"


class MessageType(Enum):
    """P2P message types."""
    VERSION = "version"
    VERACK = "verack"
    ADDR = "addr"
    INV = "inv"
    GETDATA = "getdata"
    NOTFOUND = "notfound"
    GETBLOCKS = "getblocks"
    GETHEADERS = "getheaders"
    TX = "tx"
    BLOCK = "block"
    HEADERS = "headers"
    GETADDR = "getaddr"
    PING = "ping"
    PONG = "pong"


class InventoryType(Enum):
    """Inventory object types for inv/getdata messages."""
    ERROR = 0
    MSG_TX = 1
    MSG_BLOCK = 2


# === Exceptions ===

class BitcoinError(Exception):
    """Base exception for all Bitcoin-related errors."""
    pass


class ValidationError(BitcoinError):
    """Raised when validation of blocks, transactions, or scripts fails."""
    pass


class CryptographyError(BitcoinError):
    """Raised when cryptographic operations fail."""
    pass


class NetworkError(BitcoinError):
    """Raised when network operations fail."""
    pass


class DatabaseError(BitcoinError):
    """Raised when database operations fail."""
    pass


class MiningError(BitcoinError):
    """Raised when mining operations fail."""
    pass


class WalletError(BitcoinError):
    """Raised when wallet operations fail."""
    pass


class InsufficientFundsError(WalletError):
    """Raised when wallet has insufficient funds for a transaction."""
    pass


class InvalidAddressError(WalletError):
    """Raised when an invalid Bitcoin address is used."""
    pass


class ScriptError(ValidationError):
    """Raised when script execution fails."""
    pass


class ConsensusError(ValidationError):
    """Raised when consensus rules are violated."""
    pass


# === Utility Functions ===

def serialize_uint32(value: int) -> bytes:
    """Serialize a 32-bit unsigned integer to little-endian bytes."""
    return struct.pack("<I", value)


def serialize_uint64(value: int) -> bytes:
    """Serialize a 64-bit unsigned integer to little-endian bytes."""
    return struct.pack("<Q", value)


def serialize_int32(value: int) -> bytes:
    """Serialize a 32-bit signed integer to little-endian bytes."""
    return struct.pack("<i", value)


def deserialize_uint32(data: bytes, offset: int = 0) -> int:
    """Deserialize a 32-bit unsigned integer from little-endian bytes."""
    return struct.unpack("<I", data[offset:offset + 4])[0]


def deserialize_uint64(data: bytes, offset: int = 0) -> int:
    """Deserialize a 64-bit unsigned integer from little-endian bytes."""
    return struct.unpack("<Q", data[offset:offset + 8])[0]


def deserialize_int32(data: bytes, offset: int = 0) -> int:
    """Deserialize a 32-bit signed integer from little-endian bytes."""
    return struct.unpack("<i", data[offset:offset + 4])[0]


def serialize_var_int(value: int) -> bytes:
    """Serialize a variable-length integer."""
    if value < 0xfd:
        return struct.pack("<B", value)
    elif value <= 0xffff:
        return b"\xfd" + struct.pack("<H", value)
    elif value <= 0xffffffff:
        return b"\xfe" + struct.pack("<I", value)
    else:
        return b"\xff" + struct.pack("<Q", value)


def deserialize_var_int(data: bytes, offset: int = 0) -> tuple[int, int]:
    """
    Deserialize a variable-length integer.
    
    Returns:
        tuple: (value, bytes_consumed)
    """
    first_byte = data[offset]
    
    if first_byte < 0xfd:
        return first_byte, 1
    elif first_byte == 0xfd:
        return struct.unpack("<H", data[offset + 1:offset + 3])[0], 3
    elif first_byte == 0xfe:
        return struct.unpack("<I", data[offset + 1:offset + 5])[0], 5
    else:  # first_byte == 0xff
        return struct.unpack("<Q", data[offset + 1:offset + 9])[0], 9


def serialize_var_str(text: str) -> bytes:
    """Serialize a variable-length string."""
    encoded = text.encode('utf-8')
    return serialize_var_int(len(encoded)) + encoded


def deserialize_var_str(data: bytes, offset: int = 0) -> tuple[str, int]:
    """
    Deserialize a variable-length string.
    
    Returns:
        tuple: (string, bytes_consumed)
    """
    length, length_bytes = deserialize_var_int(data, offset)
    string_data = data[offset + length_bytes:offset + length_bytes + length]
    return string_data.decode('utf-8'), length_bytes + length