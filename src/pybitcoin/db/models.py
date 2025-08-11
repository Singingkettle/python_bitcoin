"""
Database models for the Bitcoin implementation.

This module defines SQLAlchemy models for storing blockchain data,
transactions, and wallet information.
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, LargeBinary, Boolean, DateTime, 
    ForeignKey, Index, BigInteger, Text, UniqueConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, Session
from sqlalchemy.dialects.postgresql import UUID
import uuid

from ..core.types import Hash256, Satoshis

Base = declarative_base()


class Block(Base):
    """Database model for blockchain blocks."""
    
    __tablename__ = 'blocks'
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Block data
    hash = Column(String(64), unique=True, nullable=False, index=True)
    height = Column(Integer, unique=True, nullable=False, index=True)
    version = Column(Integer, nullable=False)
    prev_block_hash = Column(String(64), nullable=True, index=True)
    merkle_root = Column(String(64), nullable=False)
    timestamp = Column(BigInteger, nullable=False)
    bits = Column(Integer, nullable=False)
    nonce = Column(BigInteger, nullable=False)
    
    # Metadata
    size = Column(Integer, nullable=False)
    tx_count = Column(Integer, nullable=False, default=0)
    total_fees = Column(BigInteger, nullable=False, default=0)
    
    # Processing status
    is_main_chain = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Raw block data for reconstruction
    raw_data = Column(LargeBinary, nullable=True)
    
    # Relationships
    transactions = relationship("Transaction", back_populates="block", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_block_height_main', 'height', 'is_main_chain'),
        Index('idx_block_timestamp', 'timestamp'),
    )
    
    def __repr__(self) -> str:
        return f"Block(height={self.height}, hash={self.hash[:16]}...)"


class Transaction(Base):
    """Database model for transactions."""
    
    __tablename__ = 'transactions'
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Transaction data
    hash = Column(String(64), unique=True, nullable=False, index=True)
    version = Column(Integer, nullable=False)
    lock_time = Column(BigInteger, nullable=False, default=0)
    
    # Block relationship
    block_id = Column(Integer, ForeignKey('blocks.id'), nullable=True, index=True)
    block_height = Column(Integer, nullable=True, index=True)
    tx_index = Column(Integer, nullable=True)  # Position within block
    
    # Transaction metadata
    size = Column(Integer, nullable=False)
    input_count = Column(Integer, nullable=False, default=0)
    output_count = Column(Integer, nullable=False, default=0)
    total_input_value = Column(BigInteger, nullable=False, default=0)
    total_output_value = Column(BigInteger, nullable=False, default=0)
    fee = Column(BigInteger, nullable=False, default=0)
    
    # Status
    is_coinbase = Column(Boolean, nullable=False, default=False)
    is_confirmed = Column(Boolean, nullable=False, default=False)
    confirmation_time = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Raw transaction data
    raw_data = Column(LargeBinary, nullable=True)
    
    # Relationships
    block = relationship("Block", back_populates="transactions")
    inputs = relationship("TransactionInput", back_populates="transaction", cascade="all, delete-orphan")
    outputs = relationship("TransactionOutput", back_populates="transaction", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_tx_block_index', 'block_id', 'tx_index'),
        Index('idx_tx_confirmation', 'is_confirmed', 'confirmation_time'),
    )
    
    def __repr__(self) -> str:
        return f"Transaction(hash={self.hash[:16]}..., value={self.total_output_value})"


class TransactionInput(Base):
    """Database model for transaction inputs."""
    
    __tablename__ = 'transaction_inputs'
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Transaction relationship
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, index=True)
    input_index = Column(Integer, nullable=False)
    
    # Previous output reference
    prev_tx_hash = Column(String(64), nullable=False, index=True)
    prev_output_index = Column(Integer, nullable=False)
    
    # Script and sequence
    script_sig = Column(LargeBinary, nullable=False)
    sequence = Column(BigInteger, nullable=False, default=0xffffffff)
    
    # Value being spent (denormalized for performance)
    value = Column(BigInteger, nullable=False, default=0)
    
    # Relationships
    transaction = relationship("Transaction", back_populates="inputs")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('transaction_id', 'input_index', name='uk_tx_input_index'),
        Index('idx_prevout', 'prev_tx_hash', 'prev_output_index'),
    )
    
    def __repr__(self) -> str:
        return f"TxInput(prev={self.prev_tx_hash[:16]}...:{self.prev_output_index})"


class TransactionOutput(Base):
    """Database model for transaction outputs."""
    
    __tablename__ = 'transaction_outputs'
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Transaction relationship
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, index=True)
    output_index = Column(Integer, nullable=False)
    
    # Output data
    value = Column(BigInteger, nullable=False)
    script_pub_key = Column(LargeBinary, nullable=False)
    
    # Spending status
    is_spent = Column(Boolean, nullable=False, default=False)
    spent_by_tx_hash = Column(String(64), nullable=True, index=True)
    spent_at_height = Column(Integer, nullable=True)
    
    # Address (extracted from script for easy querying)
    address = Column(String(64), nullable=True, index=True)
    
    # Relationships
    transaction = relationship("Transaction", back_populates="outputs")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('transaction_id', 'output_index', name='uk_tx_output_index'),
        Index('idx_utxo', 'is_spent', 'value'),
        Index('idx_address_value', 'address', 'value'),
    )
    
    def __repr__(self) -> str:
        return f"TxOutput(value={self.value}, address={self.address})"


class WalletKey(Base):
    """Database model for wallet keys."""
    
    __tablename__ = 'wallet_keys'
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Key data (encrypted)
    address = Column(String(64), unique=True, nullable=False, index=True)
    public_key = Column(LargeBinary, nullable=False)
    encrypted_private_key = Column(LargeBinary, nullable=True)  # Null for watch-only addresses
    
    # Key metadata
    label = Column(String(255), nullable=True)
    is_compressed = Column(Boolean, nullable=False, default=True)
    is_change = Column(Boolean, nullable=False, default=False)
    is_watching_only = Column(Boolean, nullable=False, default=False)
    
    # Creation info
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    first_seen_height = Column(Integer, nullable=True)
    
    def __repr__(self) -> str:
        return f"WalletKey(address={self.address}, label={self.label})"


class WalletTransaction(Base):
    """Database model for wallet transaction history."""
    
    __tablename__ = 'wallet_transactions'
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Transaction reference
    tx_hash = Column(String(64), nullable=False, index=True)
    block_height = Column(Integer, nullable=True, index=True)
    
    # Wallet-specific data
    net_value = Column(BigInteger, nullable=False)  # Net change to wallet (can be negative)
    fee_paid = Column(BigInteger, nullable=False, default=0)
    
    # Transaction type
    tx_type = Column(String(20), nullable=False)  # 'send', 'receive', 'self', 'coinbase'
    
    # Status
    is_confirmed = Column(Boolean, nullable=False, default=False)
    confirmations = Column(Integer, nullable=False, default=0)
    
    # Metadata
    memo = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    confirmed_at = Column(DateTime, nullable=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_wallet_tx_height', 'block_height', 'is_confirmed'),
        Index('idx_wallet_tx_type', 'tx_type', 'created_at'),
    )
    
    def __repr__(self) -> str:
        return f"WalletTx(hash={self.tx_hash[:16]}..., value={self.net_value}, type={self.tx_type})"


class PeerNode(Base):
    """Database model for network peers."""
    
    __tablename__ = 'peer_nodes'
    
    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Node info
    ip_address = Column(String(45), nullable=False)  # Supports IPv6
    port = Column(Integer, nullable=False)
    user_agent = Column(String(255), nullable=True)
    protocol_version = Column(Integer, nullable=True)
    
    # Connection history
    first_seen = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_seen = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_success = Column(DateTime, nullable=True)
    connection_attempts = Column(Integer, nullable=False, default=0)
    successful_connections = Column(Integer, nullable=False, default=0)
    
    # Node status
    is_banned = Column(Boolean, nullable=False, default=False)
    ban_until = Column(DateTime, nullable=True)
    ban_reason = Column(String(255), nullable=True)
    
    # Node services
    services = Column(BigInteger, nullable=False, default=0)
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('ip_address', 'port', name='uk_peer_address'),
        Index('idx_peer_last_seen', 'last_seen'),
        Index('idx_peer_success_rate', 'successful_connections', 'connection_attempts'),
    )
    
    def __repr__(self) -> str:
        return f"PeerNode({self.ip_address}:{self.port})"


class ChainState(Base):
    """Database model for blockchain state information."""
    
    __tablename__ = 'chain_state'
    
    # Primary key (should only have one row)
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Best chain info
    best_block_hash = Column(String(64), nullable=False)
    best_block_height = Column(Integer, nullable=False)
    total_work = Column(String(64), nullable=False)  # Stored as hex string
    
    # Network statistics
    difficulty = Column(String(32), nullable=False)
    network_hash_rate = Column(BigInteger, nullable=False, default=0)
    
    # Update tracking
    last_updated = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    def __repr__(self) -> str:
        return f"ChainState(height={self.best_block_height}, hash={self.best_block_hash[:16]}...)"