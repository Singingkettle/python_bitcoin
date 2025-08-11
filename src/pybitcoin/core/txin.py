"""
Transaction input (TxIn) implementation.

This module implements the transaction input structure, which references
a previous transaction output and provides a script to unlock it.
"""

from typing import Optional
import struct

from ..core.types import Hash256, serialize_uint32, deserialize_uint32, serialize_var_int
from ..crypto.script import Script


class OutPoint:
    """
    A reference to a transaction output (corresponds to COutPoint in original code).
    
    An OutPoint consists of a transaction hash and an output index.
    """
    
    def __init__(self, tx_hash: Hash256 = b'\x00' * 32, index: int = 0xffffffff):
        """
        Initialize an OutPoint.
        
        Args:
            tx_hash: Hash of the referenced transaction
            index: Index of the output within that transaction
        """
        self.tx_hash = tx_hash
        self.index = index
    
    def serialize(self) -> bytes:
        """Serialize the outpoint to bytes."""
        return self.tx_hash + serialize_uint32(self.index)
    
    @classmethod
    def deserialize(cls, data: bytes, offset: int = 0) -> tuple['OutPoint', int]:
        """
        Deserialize an outpoint from bytes.
        
        Args:
            data: Byte data to deserialize from
            offset: Starting position in the data
            
        Returns:
            tuple: (OutPoint instance, bytes_consumed)
        """
        tx_hash = data[offset:offset + 32]
        index = deserialize_uint32(data, offset + 32)
        return cls(tx_hash, index), 36
    
    def is_null(self) -> bool:
        """Check if this is a null outpoint (used for coinbase transactions)."""
        return self.tx_hash == b'\x00' * 32 and self.index == 0xffffffff
    
    def set_null(self) -> None:
        """Set this outpoint to null."""
        self.tx_hash = b'\x00' * 32
        self.index = 0xffffffff
    
    def __eq__(self, other: object) -> bool:
        """Check equality with another OutPoint."""
        if not isinstance(other, OutPoint):
            return NotImplemented
        return self.tx_hash == other.tx_hash and self.index == other.index
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"OutPoint(tx_hash={self.tx_hash.hex()}, index={self.index})"
    
    def __hash__(self) -> int:
        """Hash for use in sets and dicts."""
        return hash((self.tx_hash, self.index))


class TxIn:
    """
    A transaction input that references a previous output and unlocks it.
    
    This corresponds to the CTxIn class in the original Bitcoin implementation.
    """
    
    def __init__(
        self, 
        prevout: Optional[OutPoint] = None,
        script_sig: Optional[Script] = None,
        sequence: int = 0xffffffff
    ):
        """
        Initialize a transaction input.
        
        Args:
            prevout: Reference to the previous transaction output
            script_sig: Script that unlocks the referenced output
            sequence: Sequence number (used for transaction replacement)
        """
        self.prevout = prevout or OutPoint()
        self.script_sig = script_sig or Script()
        self.sequence = sequence
    
    def serialize(self) -> bytes:
        """
        Serialize the transaction input to bytes.
        
        Returns:
            Serialized transaction input
        """
        result = self.prevout.serialize()
        script_bytes = self.script_sig.serialize()
        result += serialize_var_int(len(script_bytes))
        result += script_bytes
        result += serialize_uint32(self.sequence)
        return result
    
    @classmethod
    def deserialize(cls, data: bytes, offset: int = 0) -> tuple['TxIn', int]:
        """
        Deserialize a transaction input from bytes.
        
        Args:
            data: Byte data to deserialize from
            offset: Starting position in the data
            
        Returns:
            tuple: (TxIn instance, bytes_consumed)
        """
        # Deserialize outpoint
        prevout, consumed = OutPoint.deserialize(data, offset)
        offset += consumed
        
        # Read script length (simplified - should be var_int)
        script_len = data[offset]
        offset += 1
        
        # Read script
        script_data = data[offset:offset + script_len]
        script_sig = Script.deserialize(script_data)
        offset += script_len
        
        # Read sequence
        sequence = deserialize_uint32(data, offset)
        offset += 4
        
        return cls(prevout, script_sig, sequence), offset
    
    def is_coinbase(self) -> bool:
        """
        Check if this input is a coinbase input.
        
        A coinbase input has a null prevout and contains arbitrary data
        in the script_sig field.
        
        Returns:
            True if this is a coinbase input
        """
        return self.prevout.is_null()
    
    def is_final(self) -> bool:
        """
        Check if this input is final (sequence == 0xffffffff).
        
        Returns:
            True if the input is final
        """
        return self.sequence == 0xffffffff
    
    def __eq__(self, other: object) -> bool:
        """Check equality with another TxIn."""
        if not isinstance(other, TxIn):
            return NotImplemented
        return (
            self.prevout == other.prevout and
            self.script_sig == other.script_sig and
            self.sequence == other.sequence
        )
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"TxIn(prevout={self.prevout}, "
            f"script_sig={self.script_sig}, "
            f"sequence={self.sequence})"
        )
    
    def __hash__(self) -> int:
        """Hash for use in sets and dicts."""
        return hash((self.prevout, self.script_sig, self.sequence))