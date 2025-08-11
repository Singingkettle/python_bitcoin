"""
Blockchain implementation for Bitcoin.

This module implements the core Blockchain class that manages the chain of blocks,
validates transactions, handles reorganizations, and maintains consensus rules.
"""

from typing import Dict, List, Optional, Tuple, Set
import logging
import time
from collections import defaultdict

from ..core.types import Hash256, Satoshis, ValidationError, ConsensusError, BlockHeight
from ..core.constants import (
    GENESIS_BLOCK_HASH, GENESIS_BLOCK_TIMESTAMP, GENESIS_COINBASE_TEXT,
    COINBASE_MATURITY, TARGET_TIMESPAN, TARGET_SPACING, DIFFICULTY_ADJUSTMENT_INTERVAL,
    MAX_TARGET, COIN
)
from ..core.transaction import Transaction, TxIndex
from ..core.block import Block, BlockHeader
from ..core.txin import TxIn, OutPoint
from ..core.txout import TxOut
from ..crypto.script import Script, OpCode
from ..crypto.hash import double_sha256, compute_target_from_bits, compute_bits_from_target
from ..db.manager import DatabaseManager

logger = logging.getLogger(__name__)


class BlockIndex:
    """
    Index entry for a block in the blockchain.
    
    Contains metadata about a block's position in the chain
    and relationship to other blocks.
    """
    
    def __init__(self, block: Block):
        """
        Initialize block index entry.
        
        Args:
            block: The block this index represents
        """
        self.block_hash = block.hash
        self.height = block.height or 0
        self.work = 0  # Accumulated work (difficulty)
        self.timestamp = block.timestamp
        self.bits = block.bits
        
        # Chain relationships
        self.prev: Optional['BlockIndex'] = None
        self.next: Optional['BlockIndex'] = None
        
        # Chain status
        self.is_main_chain = True
        self.is_valid = True
    
    def get_block_work(self) -> int:
        """Calculate the work (difficulty) represented by this block."""
        target = compute_target_from_bits(self.bits)
        if target <= 0:
            return 0
        # Work is approximately 2^256 / (target + 1)
        return (2 << 255) // (target + 1)
    
    def get_median_time_past(self) -> int:
        """Get the median timestamp of the previous 11 blocks."""
        timestamps = []
        current = self
        
        # Collect up to 11 timestamps (including current)
        for _ in range(11):
            if current is None:
                break
            timestamps.append(current.timestamp)
            current = current.prev
        
        timestamps.sort()
        return timestamps[len(timestamps) // 2] if timestamps else 0


class UTXO:
    """Unspent Transaction Output for tracking spendable outputs."""
    
    def __init__(self, tx_hash: Hash256, output_index: int, output: TxOut, height: int, is_coinbase: bool):
        """
        Initialize UTXO.
        
        Args:
            tx_hash: Hash of the transaction containing this output
            output_index: Index of the output in the transaction
            output: The transaction output
            height: Block height where this output was created
            is_coinbase: Whether this output comes from a coinbase transaction
        """
        self.tx_hash = tx_hash
        self.output_index = output_index
        self.output = output
        self.height = height
        self.is_coinbase = is_coinbase
    
    def get_outpoint(self) -> OutPoint:
        """Get the outpoint that references this UTXO."""
        return OutPoint(self.tx_hash, self.output_index)
    
    def is_mature(self, current_height: int) -> bool:
        """Check if this UTXO is mature enough to be spent."""
        if not self.is_coinbase:
            return True
        return current_height - self.height >= COINBASE_MATURITY
    
    def __repr__(self) -> str:
        return f"UTXO({self.tx_hash.hex()[:8]}:{self.output_index}, value={self.output.value})"


class Blockchain:
    """
    Bitcoin blockchain implementation.
    
    This class manages the chain of blocks, validates new blocks and transactions,
    handles chain reorganizations, and maintains the UTXO set.
    """
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize the blockchain.
        
        Args:
            db_manager: Database manager for persistent storage
        """
        self.db_manager = db_manager
        
        # Block storage and indexing
        self.block_index: Dict[Hash256, BlockIndex] = {}
        self.height_to_hash: Dict[int, Hash256] = {}
        
        # Chain state
        self.best_block_hash: Optional[Hash256] = None
        self.best_height: int = -1
        self.total_work: int = 0
        
        # UTXO set (in-memory for performance)
        self.utxo_set: Dict[OutPoint, UTXO] = {}
        
        # Memory pool for unconfirmed transactions
        self.mempool: Dict[Hash256, Transaction] = {}
        self.mempool_by_prev: Dict[OutPoint, Set[Hash256]] = defaultdict(set)
        
        # Initialize with genesis block if needed
        self._initialize_genesis_block()
        
        logger.info(f"Blockchain initialized at height {self.best_height}")
    
    def _initialize_genesis_block(self) -> None:
        """Initialize the blockchain with the genesis block if it doesn't exist."""
        genesis_hash = bytes.fromhex(GENESIS_BLOCK_HASH)
        
        # Check if genesis block exists in database
        if self.db_manager.get_block_by_hash(GENESIS_BLOCK_HASH):
            logger.info("Genesis block found in database")
            self._load_from_database()
            return
        
        # Create genesis block
        genesis_block = self._create_genesis_block()
        
        # Add to blockchain
        self._add_genesis_block(genesis_block)
        
        logger.info("Created and added genesis block")
    
    def _create_genesis_block(self) -> Block:
        """Create the Bitcoin genesis block."""
        # Create coinbase transaction
        coinbase_tx = Transaction(version=1)
        
        # Coinbase input with genesis message
        coinbase_input = TxIn()
        coinbase_input.prevout.set_null()
        coinbase_input.script_sig = Script()
        coinbase_input.script_sig << bytes.fromhex('04ffff001d0104')  # nBits and extra nonce
        coinbase_input.script_sig << GENESIS_COINBASE_TEXT.encode('utf-8')
        coinbase_tx.add_input(coinbase_input)
        
        # Coinbase output (50 BTC to Genesis address)
        coinbase_output = TxOut(
            value=Satoshis(50 * COIN),
            script_pub_key=Script()
        )
        # Genesis public key (from original Bitcoin)
        genesis_pubkey = bytes.fromhex(
            '04678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61deb649f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5f'
        )
        coinbase_output.script_pub_key << genesis_pubkey << OpCode.OP_CHECKSIG
        coinbase_tx.add_output(coinbase_output)
        
        # Create genesis block header
        header = BlockHeader(
            version=1,
            prev_block_hash=b'\x00' * 32,
            timestamp=GENESIS_BLOCK_TIMESTAMP,
            bits=0x1d00ffff,  # Initial difficulty
            nonce=2083236893   # Original genesis nonce
        )
        
        # Create genesis block
        genesis_block = Block(header=header)
        genesis_block.add_transaction(coinbase_tx)
        genesis_block.height = 0
        
        # Update merkle root
        genesis_block.update_merkle_root()
        
        return genesis_block
    
    def _add_genesis_block(self, genesis_block: Block) -> None:
        """Add the genesis block to the blockchain."""
        # Create block index
        block_index = BlockIndex(genesis_block)
        block_index.height = 0
        block_index.work = block_index.get_block_work()
        
        # Add to indices
        self.block_index[genesis_block.hash] = block_index
        self.height_to_hash[0] = genesis_block.hash
        
        # Update chain state
        self.best_block_hash = genesis_block.hash
        self.best_height = 0
        self.total_work = block_index.work
        
        # Add genesis UTXO (though it's unspendable in practice)
        for i, output in enumerate(genesis_block.transactions[0].outputs):
            utxo = UTXO(
                tx_hash=genesis_block.transactions[0].get_hash(),
                output_index=i,
                output=output,
                height=0,
                is_coinbase=True
            )
            self.utxo_set[utxo.get_outpoint()] = utxo
        
        # Save to database
        block_data = genesis_block.to_dict()
        block_data['raw_data'] = genesis_block.serialize()
        self.db_manager.save_block(block_data)
        
        logger.info("Genesis block added to blockchain")
    
    def _load_from_database(self) -> None:
        """Load blockchain state from database."""
        chain_state = self.db_manager.get_chain_state()
        if chain_state:
            self.best_block_hash = bytes.fromhex(chain_state.best_block_hash)
            self.best_height = chain_state.best_block_height
            logger.info(f"Loaded blockchain state: height {self.best_height}")
        
        # TODO: Load block indices and UTXO set
        # For now, we'll rebuild from stored blocks when needed
    
    def get_block_by_hash(self, block_hash: Hash256) -> Optional[Block]:
        """
        Get a block by its hash.
        
        Args:
            block_hash: Hash of the block to retrieve
            
        Returns:
            Block if found, None otherwise
        """
        # Try to get from database
        db_block = self.db_manager.get_block_by_hash(block_hash.hex())
        if db_block and db_block.raw_data:
            # Deserialize block from raw data
            # TODO: Implement block deserialization
            pass
        
        return None
    
    def get_block_by_height(self, height: int) -> Optional[Block]:
        """
        Get a block by its height in the main chain.
        
        Args:
            height: Height of the block to retrieve
            
        Returns:
            Block if found, None otherwise
        """
        if height in self.height_to_hash:
            block_hash = self.height_to_hash[height]
            return self.get_block_by_hash(block_hash)
        
        # Try database
        db_block = self.db_manager.get_block_by_height(height)
        if db_block and db_block.raw_data:
            # TODO: Deserialize block
            pass
        
        return None
    
    def get_best_block(self) -> Optional[Block]:
        """Get the current best (tip) block."""
        if self.best_block_hash:
            return self.get_block_by_hash(self.best_block_hash)
        return None
    
    def process_block(self, block: Block, from_peer: Optional[str] = None) -> bool:
        """
        Process a new block and add it to the blockchain if valid.
        
        This is the main entry point for adding blocks to the chain.
        
        Args:
            block: Block to process
            from_peer: Identifier of the peer who sent this block
            
        Returns:
            True if block was accepted, False otherwise
        """
        try:
            logger.info(f"Processing block {block.hash.hex()[:16]}... from {from_peer}")
            
            # Check if we already have this block
            if block.hash in self.block_index:
                logger.debug(f"Block {block.hash.hex()[:16]}... already known")
                return False
            
            # Basic block validation
            if not self._validate_block(block):
                logger.warning(f"Block {block.hash.hex()[:16]}... failed validation")
                return False
            
            # Check if we have the previous block
            if block.prev_block_hash not in self.block_index:
                logger.info(f"Previous block {block.prev_block_hash.hex()[:16]}... not found, treating as orphan")
                # TODO: Handle orphan blocks
                return False
            
            # Connect the block to the chain
            return self._connect_block(block)
            
        except Exception as e:
            logger.error(f"Error processing block: {e}")
            return False
    
    def _validate_block(self, block: Block) -> bool:
        """
        Validate a block according to consensus rules.
        
        Args:
            block: Block to validate
            
        Returns:
            True if valid, False otherwise
        """
        try:
            # Get the height this block would have
            if block.prev_block_hash in self.block_index:
                prev_index = self.block_index[block.prev_block_hash]
                block.height = prev_index.height + 1
            elif block.prev_block_hash == b'\x00' * 32:
                block.height = 0
            else:
                logger.error("Previous block not found for validation")
                return False
            
            # Basic block checks
            block.check_block(block.height)
            
            # Check difficulty target
            expected_bits = self._get_next_work_required(block.prev_block_hash)
            if block.bits != expected_bits:
                logger.error(f"Invalid difficulty: expected {expected_bits:08x}, got {block.bits:08x}")
                return False
            
            # Validate all transactions in context
            for tx in block.transactions:
                if not self._validate_transaction_in_block(tx, block):
                    logger.error(f"Invalid transaction {tx.get_hash().hex()}")
                    return False
            
            return True
            
        except (ValidationError, ConsensusError) as e:
            logger.error(f"Block validation failed: {e}")
            return False
    
    def _connect_block(self, block: Block) -> bool:
        """
        Connect a validated block to the blockchain.
        
        Args:
            block: Block to connect
            
        Returns:
            True if successfully connected
        """
        # Create block index
        prev_index = self.block_index[block.prev_block_hash]
        block_index = BlockIndex(block)
        block_index.prev = prev_index
        block_index.height = prev_index.height + 1
        block_index.work = prev_index.work + block_index.get_block_work()
        
        # Add to indices
        self.block_index[block.hash] = block_index
        
        # Check if this creates a new best chain
        if block_index.work > self.total_work:
            # This is the new best chain
            self._set_best_chain(block_index)
            logger.info(f"New best block: {block.hash.hex()[:16]}... at height {block_index.height}")
        else:
            # This is a side chain
            block_index.is_main_chain = False
            logger.info(f"Added side chain block: {block.hash.hex()[:16]}... at height {block_index.height}")
        
        # Update UTXO set if this is on the main chain
        if block_index.is_main_chain:
            self._update_utxo_set(block, True)
        
        # Save block to database
        block_data = block.to_dict()
        block_data['raw_data'] = block.serialize()
        self.db_manager.save_block(block_data)
        
        return True
    
    def _set_best_chain(self, new_tip: BlockIndex) -> None:
        """
        Set a new best chain tip, handling reorganization if necessary.
        
        Args:
            new_tip: The new chain tip block index
        """
        # Find the fork point
        old_tip_hash = self.best_block_hash
        fork_point = self._find_fork_point(old_tip_hash, new_tip.block_hash)
        
        # If this is just extending the current chain
        if old_tip_hash and fork_point == old_tip_hash:
            # Simple case: just extending the chain
            self.best_block_hash = new_tip.block_hash
            self.best_height = new_tip.height
            self.total_work = new_tip.work
            new_tip.is_main_chain = True
            self.height_to_hash[new_tip.height] = new_tip.block_hash
        else:
            # Reorganization required
            logger.warning(f"Chain reorganization required, fork at {fork_point.hex() if fork_point else 'genesis'}")
            self._reorganize_chain(new_tip, fork_point)
    
    def _find_fork_point(self, hash1: Optional[Hash256], hash2: Hash256) -> Optional[Hash256]:
        """Find the common ancestor of two blocks."""
        if hash1 is None:
            return None
        
        # Walk back through both chains until we find a common block
        index1 = self.block_index.get(hash1)
        index2 = self.block_index.get(hash2)
        
        if not index1 or not index2:
            return None
        
        # Make sure index1 is at the same height or lower
        if index1.height > index2.height:
            index1, index2 = index2, index1
        
        # Bring index2 down to the same level
        while index2 and index2.height > index1.height:
            index2 = index2.prev
        
        # Now walk back until we find the common ancestor
        while index1 and index2 and index1.block_hash != index2.block_hash:
            index1 = index1.prev
            index2 = index2.prev
        
        return index1.block_hash if index1 else None
    
    def _reorganize_chain(self, new_tip: BlockIndex, fork_point: Optional[Hash256]) -> None:
        """
        Perform a chain reorganization.
        
        Args:
            new_tip: New chain tip
            fork_point: Hash of the fork point block
        """
        logger.info("Performing chain reorganization")
        
        # This is a complex operation that involves:
        # 1. Disconnecting blocks from the old chain back to the fork point
        # 2. Connecting blocks from the fork point to the new tip
        # 3. Updating the UTXO set accordingly
        
        # For now, implement a simplified version
        old_indices = []
        new_indices = []
        
        # Collect blocks to disconnect (from current tip back to fork point)
        current = self.block_index.get(self.best_block_hash) if self.best_block_hash else None
        while current and current.block_hash != fork_point:
            old_indices.append(current)
            current = current.prev
        
        # Collect blocks to connect (from fork point to new tip)
        current = new_tip
        while current and current.block_hash != fork_point:
            new_indices.append(current)
            current = current.prev
        
        new_indices.reverse()  # We want to connect in forward order
        
        # Disconnect old blocks
        for index in old_indices:
            index.is_main_chain = False
            if index.height in self.height_to_hash:
                del self.height_to_hash[index.height]
        
        # Connect new blocks
        for index in new_indices:
            index.is_main_chain = True
            self.height_to_hash[index.height] = index.block_hash
        
        # Update chain state
        self.best_block_hash = new_tip.block_hash
        self.best_height = new_tip.height
        self.total_work = new_tip.work
        
        logger.info(f"Reorganization complete, new tip: {new_tip.block_hash.hex()[:16]}... at height {new_tip.height}")
    
    def _get_next_work_required(self, prev_block_hash: Hash256) -> int:
        """
        Calculate the required difficulty target for the next block.
        
        Args:
            prev_block_hash: Hash of the previous block
            
        Returns:
            Required bits value for next block
        """
        # Get the previous block index
        if prev_block_hash == b'\x00' * 32:
            # Genesis block case
            return MAX_TARGET
        
        prev_index = self.block_index.get(prev_block_hash)
        if not prev_index:
            return MAX_TARGET
        
        # Only adjust difficulty every DIFFICULTY_ADJUSTMENT_INTERVAL blocks
        if (prev_index.height + 1) % DIFFICULTY_ADJUSTMENT_INTERVAL != 0:
            return prev_index.bits
        
        # Find the first block of this interval
        first_block = prev_index
        for _ in range(DIFFICULTY_ADJUSTMENT_INTERVAL - 1):
            if first_block.prev:
                first_block = first_block.prev
            else:
                break
        
        # Calculate actual timespan
        actual_timespan = prev_index.timestamp - first_block.timestamp
        
        # Limit adjustment to 4x in either direction
        target_timespan = TARGET_TIMESPAN
        if actual_timespan < target_timespan // 4:
            actual_timespan = target_timespan // 4
        if actual_timespan > target_timespan * 4:
            actual_timespan = target_timespan * 4
        
        # Calculate new target
        old_target = compute_target_from_bits(prev_index.bits)
        new_target = (old_target * actual_timespan) // target_timespan
        
        # Ensure we don't go below the maximum target (minimum difficulty)
        max_target = compute_target_from_bits(MAX_TARGET)
        if new_target > max_target:
            new_target = max_target
        
        return compute_bits_from_target(new_target)
    
    def _validate_transaction_in_block(self, transaction: Transaction, block: Block) -> bool:
        """
        Validate a transaction within the context of a block.
        
        Args:
            transaction: Transaction to validate
            block: Block containing the transaction
            
        Returns:
            True if valid
        """
        # Basic transaction validation
        try:
            transaction.check_transaction()
        except ValueError:
            return False
        
        # TODO: Validate transaction inputs against UTXO set
        # TODO: Validate scripts
        # TODO: Check for double spending
        
        return True
    
    def _update_utxo_set(self, block: Block, connecting: bool) -> None:
        """
        Update the UTXO set when connecting or disconnecting a block.
        
        Args:
            block: Block being connected or disconnected
            connecting: True if connecting, False if disconnecting
        """
        if connecting:
            # Remove spent outputs and add new outputs
            for tx in block.transactions:
                tx_hash = tx.get_hash()
                
                # Remove spent outputs (except for coinbase)
                if not tx.is_coinbase():
                    for tx_input in tx.inputs:
                        outpoint = tx_input.prevout
                        if outpoint in self.utxo_set:
                            del self.utxo_set[outpoint]
                
                # Add new outputs
                for i, output in enumerate(tx.outputs):
                    utxo = UTXO(
                        tx_hash=tx_hash,
                        output_index=i,
                        output=output,
                        height=block.height or 0,
                        is_coinbase=tx.is_coinbase()
                    )
                    self.utxo_set[utxo.get_outpoint()] = utxo
        else:
            # Disconnecting: reverse the process
            # TODO: Implement disconnection logic
            pass
    
    def add_to_mempool(self, transaction: Transaction) -> bool:
        """
        Add a transaction to the memory pool.
        
        Args:
            transaction: Transaction to add
            
        Returns:
            True if added successfully
        """
        tx_hash = transaction.get_hash()
        
        # Check if already in mempool
        if tx_hash in self.mempool:
            return False
        
        # Basic validation
        try:
            transaction.check_transaction()
        except ValueError as e:
            logger.debug(f"Transaction {tx_hash.hex()} rejected: {e}")
            return False
        
        # TODO: Additional mempool-specific validation
        # - Check inputs exist and are unspent
        # - Validate scripts
        # - Check fees
        
        # Add to mempool
        self.mempool[tx_hash] = transaction
        
        # Index by previous outputs for conflict detection
        for tx_input in transaction.inputs:
            if not tx_input.prevout.is_null():
                self.mempool_by_prev[tx_input.prevout].add(tx_hash)
        
        logger.debug(f"Added transaction {tx_hash.hex()} to mempool")
        return True
    
    def remove_from_mempool(self, tx_hash: Hash256) -> Optional[Transaction]:
        """
        Remove a transaction from the memory pool.
        
        Args:
            tx_hash: Hash of transaction to remove
            
        Returns:
            Removed transaction if found
        """
        transaction = self.mempool.pop(tx_hash, None)
        if transaction:
            # Remove from indices
            for tx_input in transaction.inputs:
                if not tx_input.prevout.is_null():
                    self.mempool_by_prev[tx_input.prevout].discard(tx_hash)
        
        return transaction
    
    def get_mempool_transactions(self, max_count: int = 1000) -> List[Transaction]:
        """
        Get transactions from the memory pool for mining.
        
        Args:
            max_count: Maximum number of transactions to return
            
        Returns:
            List of transactions sorted by fee rate
        """
        transactions = list(self.mempool.values())
        
        # Sort by fee rate (fee per byte) in descending order
        def fee_rate(tx: Transaction) -> float:
            fee = tx.get_min_fee()
            size = tx.get_size()
            return fee / size if size > 0 else 0
        
        transactions.sort(key=fee_rate, reverse=True)
        
        return transactions[:max_count]