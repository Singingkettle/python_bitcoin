"""
Transaction output (TxOut) implementation.

This module implements the transaction output structure, which represents
an amount of bitcoin that can be spent along with the conditions for spending it.
"""

from typing import Optional
import hashlib
import struct

from ..core.types import Satoshis, serialize_uint64, deserialize_uint64
from ..core.constants import MAX_MONEY
from ..crypto.script import Script


class TxOut:
    """
    A transaction output containing a value and a script defining spending conditions.
    
    This corresponds to the CTxOut class in the original Bitcoin implementation.
    """
    
    def __init__(self, value: Satoshis = Satoshis(0), script_pub_key: Optional[Script] = None):
        """
        Initialize a transaction output.
        
        Args:
            value: The amount in satoshis
            script_pub_key: The script defining spending conditions
            
        Raises:
            ValueError: If value is negative or exceeds maximum money supply
        """
        if value < 0:
            raise ValueError("Transaction output value cannot be negative")
        if value > MAX_MONEY:
            raise ValueError(f"Transaction output value {value} exceeds maximum money supply")
            
        self.value = value
        self.script_pub_key = script_pub_key or Script()
    
    def serialize(self) -> bytes:
        """
        Serialize the transaction output to bytes.
        
        Returns:
            Serialized transaction output
        """
        result = serialize_uint64(self.value)
        script_bytes = self.script_pub_key.serialize()
        result += struct.pack("<B", len(script_bytes))
        result += script_bytes
        return result
    
    @classmethod
    def deserialize(cls, data: bytes, offset: int = 0) -> tuple['TxOut', int]:
        """
        Deserialize a transaction output from bytes.
        
        Args:
            data: The byte data to deserialize from
            offset: Starting position in the data
            
        Returns:
            tuple: (TxOut instance, bytes_consumed)
        """
        # Read value (8 bytes)
        value = Satoshis(deserialize_uint64(data, offset))
        offset += 8
        
        # Read script length (1 byte for now, could be var_int)
        script_len = data[offset]
        offset += 1
        
        # Read script data
        script_data = data[offset:offset + script_len]
        script = Script.deserialize(script_data)
        offset += script_len
        
        return cls(value, script), offset
    
    def is_null(self) -> bool:
        """Check if this is a null output (value = -1)."""
        return self.value == -1
    
    def is_dust(self, min_relay_tx_fee: int = 3000) -> bool:
        """
        Check if this output is considered dust.
        
        Dust outputs are those where the cost to spend them
        would be higher than their value.
        
        Args:
            min_relay_tx_fee: Minimum relay fee per KB
            
        Returns:
            True if this output is dust
        """
        # Simplified dust calculation
        # In reality, this would consider the size of the transaction needed to spend this output
        return self.value < min_relay_tx_fee
    
    def __eq__(self, other: object) -> bool:
        """Check equality with another TxOut."""
        if not isinstance(other, TxOut):
            return NotImplemented
        return (
            self.value == other.value and 
            self.script_pub_key == other.script_pub_key
        )
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"TxOut(value={self.value}, script={self.script_pub_key})"
    
    def __hash__(self) -> int:
        """Hash for use in sets and dicts."""
        return hash((self.value, self.script_pub_key))