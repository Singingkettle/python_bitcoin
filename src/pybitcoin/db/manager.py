"""
Database manager for the Bitcoin implementation.

This module provides database connection management, session handling,
and high-level database operations.
"""

import logging
from typing import Optional, List, Iterator, Any, Dict
from contextlib import contextmanager
from datetime import datetime

from sqlalchemy import create_engine, desc, asc, and_, or_, func
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import StaticPool

from ..core.types import Hash256, Satoshis, DatabaseError
from ..core.constants import GENESIS_BLOCK_HASH
from .models import Base, Block, Transaction, TransactionInput, TransactionOutput, WalletKey, WalletTransaction, PeerNode, ChainState

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Manages database connections and provides high-level database operations.
    
    This class handles:
    - Database initialization and schema creation
    - Connection pooling and session management
    - High-level query operations for blockchain data
    - Transaction handling and error recovery
    """
    
    def __init__(self, database_url: str, echo: bool = False):
        """
        Initialize the database manager.
        
        Args:
            database_url: SQLAlchemy database URL
            echo: Whether to echo SQL statements for debugging
        """
        self.database_url = database_url
        self.echo = echo
        
        # Create engine with appropriate settings
        engine_kwargs = {
            'echo': echo,
            'pool_pre_ping': True,  # Verify connections before use
        }
        
        # SQLite-specific settings
        if database_url.startswith('sqlite:'):
            engine_kwargs.update({
                'poolclass': StaticPool,
                'connect_args': {
                    'check_same_thread': False,
                    'timeout': 20
                }
            })
        
        self.engine = create_engine(database_url, **engine_kwargs)
        self.SessionLocal = sessionmaker(bind=self.engine)
        
        logger.info(f"Initialized database manager with URL: {database_url}")
    
    def initialize_database(self) -> None:
        """
        Initialize the database by creating all tables.
        
        This method creates all tables defined in the models if they don't exist.
        It's safe to call multiple times.
        """
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
            
            # Initialize chain state if it doesn't exist
            with self.get_session() as session:
                if not session.query(ChainState).first():
                    chain_state = ChainState(
                        best_block_hash=GENESIS_BLOCK_HASH,
                        best_block_height=-1,  # No blocks yet
                        total_work="0",
                        difficulty="1.0"
                    )
                    session.add(chain_state)
                    session.commit()
                    logger.info("Initialized chain state")
        
        except SQLAlchemyError as e:
            logger.error(f"Failed to initialize database: {e}")
            raise DatabaseError(f"Database initialization failed: {e}")
    
    @contextmanager
    def get_session(self) -> Iterator[Session]:
        """
        Get a database session with proper error handling.
        
        This context manager ensures that sessions are properly closed
        and transactions are rolled back on error.
        
        Yields:
            Database session
        """
        session = self.SessionLocal()
        try:
            yield session
        except SQLAlchemyError as e:
            logger.error(f"Database error: {e}")
            session.rollback()
            raise DatabaseError(f"Database operation failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            session.rollback()
            raise
        finally:
            session.close()
    
    def close(self) -> None:
        """Close the database connection pool."""
        try:
            self.engine.dispose()
            logger.info("Database connection pool closed")
        except Exception as e:
            logger.warning(f"Error closing database: {e}")
    
    # === Block Operations ===
    
    def save_block(self, block_data: Dict[str, Any], session: Optional[Session] = None) -> Block:
        """
        Save a block to the database.
        
        Args:
            block_data: Block data dictionary
            session: Optional database session
            
        Returns:
            Saved Block instance
        """
        def _save_block(sess: Session) -> Block:
            # Check if block already exists
            existing = sess.query(Block).filter_by(hash=block_data['hash']).first()
            if existing:
                logger.warning(f"Block {block_data['hash']} already exists")
                return existing
            
            block = Block(
                hash=block_data['hash'],
                height=block_data['height'],
                version=block_data['version'],
                prev_block_hash=block_data.get('prev_block_hash'),
                merkle_root=block_data['merkle_root'],
                timestamp=block_data['timestamp'],
                bits=block_data['bits'],
                nonce=block_data['nonce'],
                size=block_data.get('size', 0),
                tx_count=block_data.get('tx_count', 0),
                total_fees=block_data.get('total_fees', 0),
                raw_data=block_data.get('raw_data')
            )
            
            sess.add(block)
            sess.commit()
            logger.debug(f"Saved block {block.height}: {block.hash}")
            return block
        
        if session:
            return _save_block(session)
        else:
            with self.get_session() as sess:
                return _save_block(sess)
    
    def get_block_by_hash(self, block_hash: str) -> Optional[Block]:
        """Get a block by its hash."""
        with self.get_session() as session:
            return session.query(Block).filter_by(hash=block_hash).first()
    
    def get_block_by_height(self, height: int) -> Optional[Block]:
        """Get a block by its height."""
        with self.get_session() as session:
            return session.query(Block).filter_by(height=height, is_main_chain=True).first()
    
    def get_best_block(self) -> Optional[Block]:
        """Get the highest block in the main chain."""
        with self.get_session() as session:
            return session.query(Block).filter_by(is_main_chain=True).order_by(desc(Block.height)).first()
    
    def get_blocks_range(self, start_height: int, end_height: int) -> List[Block]:
        """Get blocks in a height range."""
        with self.get_session() as session:
            return session.query(Block).filter(
                and_(
                    Block.height >= start_height,
                    Block.height <= end_height,
                    Block.is_main_chain == True
                )
            ).order_by(asc(Block.height)).all()
    
    # === Transaction Operations ===
    
    def save_transaction(self, tx_data: Dict[str, Any], session: Optional[Session] = None) -> Transaction:
        """
        Save a transaction to the database.
        
        Args:
            tx_data: Transaction data dictionary
            session: Optional database session
            
        Returns:
            Saved Transaction instance
        """
        def _save_transaction(sess: Session) -> Transaction:
            # Check if transaction already exists
            existing = sess.query(Transaction).filter_by(hash=tx_data['hash']).first()
            if existing:
                logger.warning(f"Transaction {tx_data['hash']} already exists")
                return existing
            
            transaction = Transaction(
                hash=tx_data['hash'],
                version=tx_data['version'],
                lock_time=tx_data.get('lock_time', 0),
                block_id=tx_data.get('block_id'),
                block_height=tx_data.get('block_height'),
                tx_index=tx_data.get('tx_index'),
                size=tx_data.get('size', 0),
                input_count=tx_data.get('input_count', 0),
                output_count=tx_data.get('output_count', 0),
                total_input_value=tx_data.get('total_input_value', 0),
                total_output_value=tx_data.get('total_output_value', 0),
                fee=tx_data.get('fee', 0),
                is_coinbase=tx_data.get('is_coinbase', False),
                is_confirmed=tx_data.get('is_confirmed', False),
                raw_data=tx_data.get('raw_data')
            )
            
            sess.add(transaction)
            sess.commit()
            logger.debug(f"Saved transaction: {transaction.hash}")
            return transaction
        
        if session:
            return _save_transaction(session)
        else:
            with self.get_session() as sess:
                return _save_transaction(sess)
    
    def get_transaction_by_hash(self, tx_hash: str) -> Optional[Transaction]:
        """Get a transaction by its hash."""
        with self.get_session() as session:
            return session.query(Transaction).filter_by(hash=tx_hash).first()
    
    def get_unconfirmed_transactions(self, limit: int = 100) -> List[Transaction]:
        """Get unconfirmed transactions for mining."""
        with self.get_session() as session:
            return session.query(Transaction).filter_by(
                is_confirmed=False,
                block_id=None
            ).order_by(desc(Transaction.fee)).limit(limit).all()
    
    def get_mempool_size(self) -> int:
        """Get the number of unconfirmed transactions."""
        with self.get_session() as session:
            return session.query(Transaction).filter_by(is_confirmed=False, block_id=None).count()
    
    # === UTXO Operations ===
    
    def get_utxos_for_address(self, address: str, min_confirmations: int = 1) -> List[TransactionOutput]:
        """Get unspent transaction outputs for an address."""
        with self.get_session() as session:
            query = session.query(TransactionOutput).join(Transaction).filter(
                and_(
                    TransactionOutput.address == address,
                    TransactionOutput.is_spent == False
                )
            )
            
            if min_confirmations > 0:
                query = query.filter(Transaction.is_confirmed == True)
            
            return query.all()
    
    def mark_output_spent(self, tx_hash: str, output_index: int, spent_by_tx: str, spent_at_height: int) -> None:
        """Mark a transaction output as spent."""
        with self.get_session() as session:
            output = session.query(TransactionOutput).join(Transaction).filter(
                and_(
                    Transaction.hash == tx_hash,
                    TransactionOutput.output_index == output_index
                )
            ).first()
            
            if output:
                output.is_spent = True
                output.spent_by_tx_hash = spent_by_tx
                output.spent_at_height = spent_at_height
                session.commit()
    
    def get_balance_for_address(self, address: str, min_confirmations: int = 1) -> Satoshis:
        """Get the total balance for an address."""
        utxos = self.get_utxos_for_address(address, min_confirmations)
        return Satoshis(sum(utxo.value for utxo in utxos))
    
    # === Wallet Operations ===
    
    def save_wallet_key(self, key_data: Dict[str, Any]) -> WalletKey:
        """Save a wallet key to the database."""
        with self.get_session() as session:
            # Check if key already exists
            existing = session.query(WalletKey).filter_by(address=key_data['address']).first()
            if existing:
                return existing
            
            wallet_key = WalletKey(
                address=key_data['address'],
                public_key=key_data['public_key'],
                encrypted_private_key=key_data.get('encrypted_private_key'),
                label=key_data.get('label'),
                is_compressed=key_data.get('is_compressed', True),
                is_change=key_data.get('is_change', False),
                is_watching_only=key_data.get('is_watching_only', False)
            )
            
            session.add(wallet_key)
            session.commit()
            return wallet_key
    
    def get_wallet_addresses(self) -> List[str]:
        """Get all wallet addresses."""
        with self.get_session() as session:
            return [key.address for key in session.query(WalletKey).all()]
    
    def get_wallet_balance(self, min_confirmations: int = 1) -> Satoshis:
        """Get the total wallet balance."""
        addresses = self.get_wallet_addresses()
        total = Satoshis(0)
        
        for address in addresses:
            balance = self.get_balance_for_address(address, min_confirmations)
            total = Satoshis(total + balance)
        
        return total
    
    # === Chain State Operations ===
    
    def update_chain_state(self, best_hash: str, best_height: int, total_work: str, difficulty: str) -> None:
        """Update the blockchain state information."""
        with self.get_session() as session:
            chain_state = session.query(ChainState).first()
            if not chain_state:
                chain_state = ChainState()
                session.add(chain_state)
            
            chain_state.best_block_hash = best_hash
            chain_state.best_block_height = best_height
            chain_state.total_work = total_work
            chain_state.difficulty = difficulty
            chain_state.last_updated = datetime.utcnow()
            
            session.commit()
    
    def get_chain_state(self) -> Optional[ChainState]:
        """Get the current blockchain state."""
        with self.get_session() as session:
            return session.query(ChainState).first()
    
    # === Peer Operations ===
    
    def save_peer(self, peer_data: Dict[str, Any]) -> PeerNode:
        """Save or update peer node information."""
        with self.get_session() as session:
            peer = session.query(PeerNode).filter_by(
                ip_address=peer_data['ip_address'],
                port=peer_data['port']
            ).first()
            
            if not peer:
                peer = PeerNode(
                    ip_address=peer_data['ip_address'],
                    port=peer_data['port']
                )
                session.add(peer)
            
            # Update peer information
            if 'user_agent' in peer_data:
                peer.user_agent = peer_data['user_agent']
            if 'protocol_version' in peer_data:
                peer.protocol_version = peer_data['protocol_version']
            if 'services' in peer_data:
                peer.services = peer_data['services']
            
            peer.last_seen = datetime.utcnow()
            if peer_data.get('connection_successful'):
                peer.successful_connections += 1
                peer.last_success = datetime.utcnow()
            
            peer.connection_attempts += 1
            
            session.commit()
            return peer
    
    def get_good_peers(self, limit: int = 100) -> List[PeerNode]:
        """Get a list of reliable peers for connection."""
        with self.get_session() as session:
            return session.query(PeerNode).filter(
                and_(
                    PeerNode.is_banned == False,
                    or_(PeerNode.ban_until.is_(None), PeerNode.ban_until < datetime.utcnow())
                )
            ).order_by(desc(PeerNode.successful_connections)).limit(limit).all()