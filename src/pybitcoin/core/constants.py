"""
Core constants used throughout the Bitcoin implementation.

This module defines all the fundamental constants that match the original
Bitcoin v0.1.5 implementation by Satoshi Nakamoto.
"""

from typing import Final

# === Currency Constants ===
COIN: Final[int] = 100_000_000  # 1 BTC = 100,000,000 satoshis
CENT: Final[int] = 1_000_000    # 1 cent = 1,000,000 satoshis

# === Block Constants ===
MAX_BLOCK_SIZE: Final[int] = 0x02000000  # 32MB (original limit)
COINBASE_MATURITY: Final[int] = 100       # blocks before coinbase can be spent

# === Mining Constants ===
TARGET_TIMESPAN: Final[int] = 14 * 24 * 60 * 60    # 2 weeks in seconds
TARGET_SPACING: Final[int] = 10 * 60                # 10 minutes per block
DIFFICULTY_ADJUSTMENT_INTERVAL: Final[int] = 2016   # blocks

# Maximum target (minimum difficulty) - corresponds to difficulty 1
MAX_TARGET: Final[int] = 0x1d00ffff

# === Network Constants ===
PROTOCOL_VERSION: Final[int] = 209
DEFAULT_PORT: Final[int] = 8333
MAX_CONNECTIONS: Final[int] = 8

# Network magic bytes for different networks
MAINNET_MAGIC: Final[bytes] = b'\xf9\xbe\xb4\xd9'
TESTNET_MAGIC: Final[bytes] = b'\xfa\xbf\xb5\xda'
DEVNET_MAGIC: Final[bytes] = b'\xfb\xbf\xb5\xda'

# === Genesis Block ===
GENESIS_BLOCK_HASH: Final[str] = (
    "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
)

GENESIS_BLOCK_TIMESTAMP: Final[int] = 1231006505
GENESIS_COINBASE_TEXT: Final[str] = (
    "The Times 03/Jan/2009 Chancellor on brink of second bailout for banks"
)

# === Script Constants ===
MAX_SCRIPT_SIZE: Final[int] = 10000
MAX_SCRIPT_ELEMENT_SIZE: Final[int] = 520

# === Transaction Constants ===
MAX_MONEY: Final[int] = 21_000_000 * COIN
MIN_TX_FEE: Final[int] = 10000  # minimum transaction fee in satoshis
FREE_TX_THRESHOLD: Final[int] = 10000  # under 10KB is free for first 100 tx

# === Database Constants ===
DB_VERSION: Final[int] = 1

# === Hash Constants ===
HASH_LENGTH: Final[int] = 32  # SHA256 produces 32-byte hashes
NULL_HASH: Final[bytes] = b'\x00' * HASH_LENGTH