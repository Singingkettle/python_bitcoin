"""
Cryptographic hash functions used in Bitcoin.

This module provides the core hash functions used throughout Bitcoin,
including SHA256, double SHA256, and RIPEMD160.
"""

import hashlib
from typing import Union

from ..core.types import Hash256


def sha256(data: Union[bytes, str]) -> bytes:
    """
    Compute SHA256 hash of the input data.
    
    Args:
        data: Input data to hash
        
    Returns:
        32-byte SHA256 hash
    """
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    return hashlib.sha256(data).digest()


def double_sha256(data: Union[bytes, str]) -> Hash256:
    """
    Compute double SHA256 hash (SHA256 of SHA256).
    
    This is the primary hash function used in Bitcoin for block headers,
    transaction IDs, and Merkle trees.
    
    Args:
        data: Input data to hash
        
    Returns:
        32-byte double SHA256 hash
    """
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    return sha256(sha256(data))


def ripemd160(data: Union[bytes, str]) -> bytes:
    """
    Compute RIPEMD160 hash of the input data.
    
    Args:
        data: Input data to hash
        
    Returns:
        20-byte RIPEMD160 hash
    """
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    # Python's hashlib includes RIPEMD160
    return hashlib.new('ripemd160', data).digest()


def hash160(data: Union[bytes, str]) -> bytes:
    """
    Compute Hash160 (RIPEMD160 of SHA256).
    
    This is used for Bitcoin addresses - it's RIPEMD160(SHA256(data)).
    
    Args:
        data: Input data to hash
        
    Returns:
        20-byte Hash160
    """
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    return ripemd160(sha256(data))


def merkle_root(hashes: list[Hash256]) -> Hash256:
    """
    Compute the Merkle root of a list of hashes.
    
    This implements the Bitcoin Merkle tree algorithm where:
    1. If there's an odd number of hashes, duplicate the last one
    2. Hash pairs together using double_sha256
    3. Repeat until only one hash remains
    
    Args:
        hashes: List of 32-byte hashes
        
    Returns:
        32-byte Merkle root hash
    """
    if not hashes:
        return b'\x00' * 32
    
    if len(hashes) == 1:
        return hashes[0]
    
    # Work on a copy to avoid modifying the original
    current_level = hashes.copy()
    
    while len(current_level) > 1:
        next_level = []
        
        # Process pairs
        for i in range(0, len(current_level), 2):
            left = current_level[i]
            
            # If odd number of elements, duplicate the last one
            if i + 1 < len(current_level):
                right = current_level[i + 1]
            else:
                right = left
            
            # Hash the pair
            combined = left + right
            pair_hash = double_sha256(combined)
            next_level.append(pair_hash)
        
        current_level = next_level
    
    return current_level[0]


def compute_target_from_bits(bits: int) -> int:
    """
    Convert compact target representation to full target.
    
    The 'bits' field in block headers uses a compact representation
    of the target threshold for proof-of-work.
    
    Args:
        bits: Compact target representation
        
    Returns:
        Full target as integer
    """
    # Extract exponent and mantissa
    exponent = bits >> 24
    mantissa = bits & 0x00ffffff
    
    # Check for sign bit (should not be set for valid targets)
    if mantissa & 0x00800000:
        mantissa >>= 8
        exponent += 1
    
    # Calculate target
    if exponent <= 3:
        target = mantissa >> (8 * (3 - exponent))
    else:
        target = mantissa << (8 * (exponent - 3))
    
    return target


def compute_bits_from_target(target: int) -> int:
    """
    Convert full target to compact bits representation.
    
    Args:
        target: Full target as integer
        
    Returns:
        Compact bits representation
    """
    if target == 0:
        return 0
    
    # Find the most significant byte
    size = (target.bit_length() + 7) // 8
    
    if size <= 3:
        mantissa = target << (8 * (3 - size))
    else:
        mantissa = target >> (8 * (size - 3))
    
    # Ensure the sign bit is not set
    if mantissa & 0x00800000:
        mantissa >>= 8
        size += 1
    
    return (size << 24) | mantissa


def hash_to_int(hash_bytes: bytes) -> int:
    """
    Convert a hash (bytes) to an integer.
    
    Used for comparing hashes against targets in proof-of-work.
    
    Args:
        hash_bytes: Hash as bytes
        
    Returns:
        Hash as integer
    """
    return int.from_bytes(hash_bytes, byteorder='big')