"""
Block implementation for the Bitcoin blockchain.

This module implements the Block class that represents a block in the Bitcoin blockchain,
including block header validation, merkle tree calculation, and proof-of-work verification.
"""

from typing import List, Optional, Dict, Any
import time
from datetime import datetime

from ..core.types import Hash256, Satoshis, ValidationError, serialize_uint32, serialize_var_int
from ..core.constants import MAX_BLOCK_SIZE, COINBASE_MATURITY, MAX_TARGET
from ..core.transaction import Transaction
from ..crypto.hash import double_sha256, merkle_root, compute_target_from_bits, hash_to_int


class BlockHeader:
    """
    Bitcoin block header containing metadata and proof-of-work.
    
    The block header contains all the essential information about a block
    without the transaction data.
    """
    
    def __init__(
        self,
        version: int = 1,
        prev_block_hash: Hash256 = b'\x00' * 32,
        merkle_root: Hash256 = b'\x00' * 32,
        timestamp: int = 0,
        bits: int = 0x1d00ffff,
        nonce: int = 0
    ):
        """
        Initialize a block header.
        
        Args:
            version: Block version number
            prev_block_hash: Hash of the previous block
            merkle_root: Merkle root of all transactions in the block
            timestamp: Block creation timestamp (Unix time)
            bits: Difficulty target in compact format
            nonce: Proof-of-work nonce
        """
        self.version = version
        self.prev_block_hash = prev_block_hash
        self.merkle_root = merkle_root
        self.timestamp = timestamp
        self.bits = bits
        self.nonce = nonce
        
        # Cached values
        self._hash: Optional[Hash256] = None
        self._target: Optional[int] = None
    
    def serialize(self) -> bytes:
        """
        Serialize the block header to bytes.
        
        Returns:
            80-byte serialized block header
        """
        result = serialize_uint32(self.version)
        result += self.prev_block_hash
        result += self.merkle_root
        result += serialize_uint32(self.timestamp)
        result += serialize_uint32(self.bits)
        result += serialize_uint32(self.nonce)
        return result
    
    def get_hash(self) -> Hash256:
        """
        Calculate the hash of this block header.
        
        The block hash is the double SHA256 of the serialized header.
        
        Returns:
            32-byte block hash
        """
        if self._hash is None:
            self._hash = double_sha256(self.serialize())
        return self._hash
    
    def invalidate_hash(self) -> None:
        """Invalidate the cached hash (call when header is modified)."""
        self._hash = None
        self._target = None
    
    def get_target(self) -> int:
        """
        Get the proof-of-work target for this block.
        
        Returns:
            Target threshold as integer
        """
        if self._target is None:
            self._target = compute_target_from_bits(self.bits)
        return self._target
    
    def check_proof_of_work(self) -> bool:
        """
        Verify that the block hash meets the proof-of-work requirement.
        
        Returns:
            True if proof-of-work is valid
        """
        block_hash = self.get_hash()
        hash_value = hash_to_int(block_hash)
        target = self.get_target()
        
        return hash_value <= target
    
    def get_difficulty(self) -> float:
        """
        Calculate the difficulty of this block.
        
        Returns:
            Difficulty as floating point number
        """
        target = self.get_target()
        if target == 0:
            return float('inf')
        
        max_target = compute_target_from_bits(MAX_TARGET)
        return float(max_target) / float(target)
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"BlockHeader(hash={self.get_hash().hex()}, "
            f"height=?, "
            f"timestamp={self.timestamp})"
        )


class Block:
    """
    A Bitcoin block containing a header and transactions.
    
    This class implements all the validation rules and operations
    for Bitcoin blocks as defined in the original implementation.
    """
    
    def __init__(
        self,
        header: Optional[BlockHeader] = None,
        transactions: Optional[List[Transaction]] = None
    ):
        """
        Initialize a block.
        
        Args:
            header: Block header
            transactions: List of transactions in the block
        """
        self.header = header or BlockHeader()
        self.transactions = transactions or []
        
        # Cached values
        self._size: Optional[int] = None
        self._merkle_root: Optional[Hash256] = None
        
        # Block metadata (set by blockchain)
        self.height: Optional[int] = None
        self.total_fees: Satoshis = Satoshis(0)
    
    @property
    def hash(self) -> Hash256:
        """Get the block hash."""
        return self.header.get_hash()
    
    @property
    def prev_block_hash(self) -> Hash256:
        """Get the previous block hash."""
        return self.header.prev_block_hash
    
    @property
    def timestamp(self) -> int:
        """Get the block timestamp."""
        return self.header.timestamp
    
    @property
    def bits(self) -> int:
        """Get the difficulty bits."""
        return self.header.bits
    
    @property
    def nonce(self) -> int:
        """Get the proof-of-work nonce."""
        return self.header.nonce
    
    @nonce.setter
    def nonce(self, value: int) -> None:
        """Set the proof-of-work nonce."""
        self.header.nonce = value
        self.header.invalidate_hash()
    
    def add_transaction(self, transaction: Transaction) -> None:
        """
        Add a transaction to this block.
        
        Args:
            transaction: Transaction to add
        """
        self.transactions.append(transaction)
        self._invalidate_cache()
    
    def _invalidate_cache(self) -> None:
        """Invalidate cached values when block is modified."""
        self._size = None
        self._merkle_root = None
        self.header.invalidate_hash()
    
    def serialize(self) -> bytes:
        """
        Serialize the complete block to bytes.
        
        Returns:
            Serialized block data
        """
        result = self.header.serialize()
        result += serialize_var_int(len(self.transactions))
        
        for transaction in self.transactions:
            result += transaction.serialize()
        
        return result
    
    def get_size(self) -> int:
        """
        Get the serialized size of this block.
        
        Returns:
            Block size in bytes
        """
        if self._size is None:
            self._size = len(self.serialize())
        return self._size
    
    def build_merkle_tree(self) -> Hash256:
        """
        Calculate the merkle root of all transactions in this block.
        
        Returns:
            32-byte merkle root hash
        """
        if self._merkle_root is None:
            if not self.transactions:
                self._merkle_root = b'\x00' * 32
            else:
                tx_hashes = [tx.get_hash() for tx in self.transactions]
                self._merkle_root = merkle_root(tx_hashes)
        
        return self._merkle_root
    
    def update_merkle_root(self) -> None:
        """Update the merkle root in the block header."""
        self.header.merkle_root = self.build_merkle_tree()
        self.header.invalidate_hash()
    
    def get_block_value(self, height: Optional[int] = None) -> Satoshis:
        """
        Calculate the total block reward (subsidy + fees).
        
        Args:
            height: Block height (uses self.height if not provided)
            
        Returns:
            Total block reward in satoshis
        """
        if height is None:
            height = self.height or 0
        
        # Calculate block subsidy (50 BTC initially, halving every 210,000 blocks)
        subsidy_satoshis = 50 * 100_000_000  # 50 BTC in satoshis
        halvings = height // 210000
        
        if halvings >= 64:
            subsidy = 0
        else:
            subsidy = subsidy_satoshis >> halvings  # Right shift = divide by 2^halvings
        
        return Satoshis(subsidy + self.total_fees)
    
    def check_block(self, height: Optional[int] = None) -> bool:
        """
        Perform basic validation checks on this block.
        
        This implements the CheckBlock() function from the original Bitcoin code.
        
        Args:
            height: Block height for context-dependent checks
            
        Returns:
            True if block passes all checks
            
        Raises:
            ValidationError: If validation fails
        """
        # Check block size
        if self.get_size() > MAX_BLOCK_SIZE:
            raise ValidationError("Block size exceeds maximum")
        
        # Check timestamp (not too far in the future)
        current_time = int(time.time())
        if self.header.timestamp > current_time + 2 * 60 * 60:  # 2 hours
            raise ValidationError("Block timestamp too far in the future")
        
        # Must have at least one transaction (coinbase)
        if not self.transactions:
            raise ValidationError("Block has no transactions")
        
        # First transaction must be coinbase
        if not self.transactions[0].is_coinbase():
            raise ValidationError("First transaction is not coinbase")
        
        # Only the first transaction can be coinbase
        for i, tx in enumerate(self.transactions[1:], 1):
            if tx.is_coinbase():
                raise ValidationError(f"Non-first transaction {i} is coinbase")
        
        # Check all transactions
        for tx in self.transactions:
            try:
                tx.check_transaction()
            except ValueError as e:
                raise ValidationError(f"Invalid transaction: {e}")
        
        # Check proof-of-work
        if not self.header.check_proof_of_work():
            raise ValidationError("Invalid proof-of-work")
        
        # Check merkle root
        calculated_merkle = self.build_merkle_tree()
        if self.header.merkle_root != calculated_merkle:
            raise ValidationError("Merkle root mismatch")
        
        return True
    
    def is_genesis_block(self) -> bool:
        """Check if this is the genesis block."""
        return self.header.prev_block_hash == b'\x00' * 32
    
    def get_median_time_past(self, blockchain: 'Blockchain') -> int:
        """
        Calculate the median time of the previous 11 blocks.
        
        This is used for timestamp validation in newer versions.
        
        Args:
            blockchain: Blockchain instance to get previous blocks
            
        Returns:
            Median timestamp
        """
        if self.height is None or self.height == 0:
            return 0
        
        # Get up to 11 previous blocks
        timestamps = []
        for i in range(max(0, self.height - 10), self.height):
            prev_block = blockchain.get_block_by_height(i)
            if prev_block:
                timestamps.append(prev_block.timestamp)
        
        if not timestamps:
            return 0
        
        timestamps.sort()
        return timestamps[len(timestamps) // 2]
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert block to dictionary representation.
        
        Returns:
            Block data as dictionary
        """
        return {
            'hash': self.hash.hex(),
            'height': self.height,
            'version': self.header.version,
            'prev_block_hash': self.header.prev_block_hash.hex() if self.header.prev_block_hash != b'\x00' * 32 else None,
            'merkle_root': self.header.merkle_root.hex(),
            'timestamp': self.header.timestamp,
            'bits': self.header.bits,
            'nonce': self.header.nonce,
            'size': self.get_size(),
            'tx_count': len(self.transactions),
            'total_fees': self.total_fees,
            'difficulty': self.header.get_difficulty(),
            'target': self.header.get_target(),
            'transactions': [tx.get_hash().hex() for tx in self.transactions]
        }
    
    def __eq__(self, other: object) -> bool:
        """Check equality with another Block."""
        if not isinstance(other, Block):
            return NotImplemented
        return self.hash == other.hash
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return (
            f"Block(hash={self.hash.hex()[:16]}..., "
            f"height={self.height}, "
            f"transactions={len(self.transactions)})"
        )
    
    def __hash__(self) -> int:
        """Hash for use in sets and dicts."""
        return hash(self.hash)