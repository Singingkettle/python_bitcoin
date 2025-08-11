"""
Transaction implementation.

This module implements the core Transaction class that represents
Bitcoin transactions with inputs, outputs, and validation logic.
"""

from typing import List, Optional, Set
import hashlib
import time
from dataclasses import dataclass

from ..core.types import Hash256, Satoshis, serialize_uint32, serialize_var_int, deserialize_uint32
from ..core.constants import MAX_MONEY, COIN
from ..core.txin import TxIn, OutPoint
from ..core.txout import TxOut
from ..crypto.hash import double_sha256


@dataclass
class TxIndex:
    """Index information for a transaction in the blockchain."""
    block_hash: Hash256
    block_height: int
    tx_index: int


class Transaction:
    """
    A Bitcoin transaction containing inputs and outputs.
    
    This corresponds to the CTransaction class in the original Bitcoin implementation.
    """
    
    def __init__(
        self,
        version: int = 1,
        inputs: Optional[List[TxIn]] = None,
        outputs: Optional[List[TxOut]] = None,
        lock_time: int = 0
    ):
        """
        Initialize a transaction.
        
        Args:
            version: Transaction version number
            inputs: List of transaction inputs
            outputs: List of transaction outputs  
            lock_time: Lock time (block height or timestamp)
        """
        self.version = version
        self.inputs = inputs or []
        self.outputs = outputs or []
        self.lock_time = lock_time
        
        # Cached values
        self._hash: Optional[Hash256] = None
        self._size: Optional[int] = None
    
    def add_input(self, tx_input: TxIn) -> None:
        """Add an input to this transaction."""
        self.inputs.append(tx_input)
        self._invalidate_cache()
    
    def add_output(self, tx_output: TxOut) -> None:
        """Add an output to this transaction."""
        self.outputs.append(tx_output)
        self._invalidate_cache()
    
    def _invalidate_cache(self) -> None:
        """Invalidate cached values when transaction is modified."""
        self._hash = None
        self._size = None
    
    def serialize(self) -> bytes:
        """
        Serialize the transaction to bytes.
        
        Returns:
            Serialized transaction data
        """
        result = serialize_uint32(self.version)
        
        # Serialize inputs
        result += serialize_var_int(len(self.inputs))
        for tx_input in self.inputs:
            result += tx_input.serialize()
        
        # Serialize outputs
        result += serialize_var_int(len(self.outputs))
        for tx_output in self.outputs:
            result += tx_output.serialize()
        
        result += serialize_uint32(self.lock_time)
        return result
    
    @classmethod
    def deserialize(cls, data: bytes) -> 'Transaction':
        """
        Deserialize a transaction from bytes.
        
        Args:
            data: Serialized transaction data
            
        Returns:
            Transaction instance
        """
        offset = 0
        
        # Read version
        version = deserialize_uint32(data, offset)
        offset += 4
        
        # Read inputs
        input_count = data[offset]  # Simplified - should be var_int
        offset += 1
        
        inputs = []
        for _ in range(input_count):
            tx_input, consumed = TxIn.deserialize(data, offset)
            inputs.append(tx_input)
            offset += consumed
        
        # Read outputs
        output_count = data[offset]  # Simplified - should be var_int
        offset += 1
        
        outputs = []
        for _ in range(output_count):
            tx_output, consumed = TxOut.deserialize(data, offset)
            outputs.append(tx_output)
            offset += consumed
        
        # Read lock time
        lock_time = deserialize_uint32(data, offset)
        
        return cls(version, inputs, outputs, lock_time)
    
    def get_hash(self) -> Hash256:
        """
        Get the hash of this transaction.
        
        The transaction hash is the double SHA256 of the serialized transaction.
        
        Returns:
            32-byte transaction hash
        """
        if self._hash is None:
            self._hash = double_sha256(self.serialize())
        return self._hash
    
    def get_size(self) -> int:
        """
        Get the serialized size of this transaction in bytes.
        
        Returns:
            Transaction size in bytes
        """
        if self._size is None:
            self._size = len(self.serialize())
        return self._size
    
    def is_coinbase(self) -> bool:
        """
        Check if this is a coinbase transaction.
        
        A coinbase transaction has exactly one input with a null prevout.
        
        Returns:
            True if this is a coinbase transaction
        """
        return (
            len(self.inputs) == 1 and
            self.inputs[0].is_coinbase()
        )
    
    def is_final(self, block_height: int = 0, block_time: int = 0) -> bool:
        """
        Check if this transaction is final.
        
        A transaction is final if:
        1. Its lock_time is 0, or
        2. Its lock_time is less than the current block height/time, or
        3. All inputs have sequence 0xffffffff
        
        Args:
            block_height: Current block height
            block_time: Current block time
            
        Returns:
            True if the transaction is final
        """
        if self.lock_time == 0:
            return True
        
        # Check if lock time has passed
        if self.lock_time < 500_000_000:
            # Lock time is a block height
            if self.lock_time < block_height:
                return True
        else:
            # Lock time is a timestamp
            if self.lock_time < block_time:
                return True
        
        # Check if all inputs are final
        return all(tx_input.is_final() for tx_input in self.inputs)
    
    def get_value_out(self) -> Satoshis:
        """
        Get the total value of all outputs.
        
        Returns:
            Total output value in satoshis
        """
        return Satoshis(sum(output.value for output in self.outputs))
    
    def get_min_fee(self, block_priority: bool = False) -> Satoshis:
        """
        Calculate the minimum fee required for this transaction.
        
        Based on the original Bitcoin v0.1.5 fee calculation logic.
        
        Args:
            block_priority: Whether this transaction gets priority in blocks
            
        Returns:
            Minimum fee in satoshis
        """
        # Base fee per KB
        base_fee_per_kb = 10000  # 0.0001 BTC per KB
        
        # Calculate size-based fee
        size = self.get_size()
        fee = (size * base_fee_per_kb) // 1000
        
        # First 100 transactions under 10KB are free
        if size < 10000 and not block_priority:
            return Satoshis(0)
        
        return Satoshis(max(fee, 10000))  # Minimum 0.0001 BTC
    
    def check_transaction(self) -> bool:
        """
        Perform basic validation checks on this transaction.
        
        This implements the checks from CheckTransaction() in the original code.
        
        Returns:
            True if the transaction passes basic validation
            
        Raises:
            ValueError: If validation fails
        """
        # Check for empty inputs/outputs
        if not self.inputs:
            raise ValueError("Transaction has no inputs")
        if not self.outputs:
            raise ValueError("Transaction has no outputs")
        
        # Check transaction size
        if self.get_size() > 1000000:  # 1MB limit
            raise ValueError("Transaction too large")
        
        # Check output values
        total_out = Satoshis(0)
        for output in self.outputs:
            if output.value < 0:
                raise ValueError("Transaction output value is negative")
            if output.value > MAX_MONEY:
                raise ValueError("Transaction output value too large")
            total_out = Satoshis(total_out + output.value)
            if total_out > MAX_MONEY:
                raise ValueError("Transaction total output too large")
        
        # Check for duplicate inputs (except coinbase)
        if not self.is_coinbase():
            prev_outs: Set[OutPoint] = set()
            for tx_input in self.inputs:
                if tx_input.prevout in prev_outs:
                    raise ValueError("Transaction has duplicate inputs")
                prev_outs.add(tx_input.prevout)
        
        # Coinbase-specific checks
        if self.is_coinbase():
            script_sig_size = len(self.inputs[0].script_sig.serialize())
            if script_sig_size < 2 or script_sig_size > 100:
                raise ValueError("Invalid coinbase script size")
        else:
            # Non-coinbase transactions cannot have null prevouts
            for tx_input in self.inputs:
                if tx_input.prevout.is_null():
                    raise ValueError("Non-coinbase transaction has null input")
        
        return True
    
    def __eq__(self, other: object) -> bool:
        """Check equality with another Transaction."""
        if not isinstance(other, Transaction):
            return NotImplemented
        return self.get_hash() == other.get_hash()
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"Transaction(hash={self.get_hash().hex()}, "
            f"inputs={len(self.inputs)}, "
            f"outputs={len(self.outputs)}, "
            f"value_out={self.get_value_out()})"
        )
    
    def __hash__(self) -> int:
        """Hash for use in sets and dicts."""
        return hash(self.get_hash())