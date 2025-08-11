"""
PyBitcoin - A Python implementation of Bitcoin v0.1.5

This package provides a faithful Python implementation of Satoshi Nakamoto's
original Bitcoin software, with modern software engineering practices.

Author: Python Bitcoin Team
License: MIT
Version: 0.1.5
"""

__version__ = "0.1.5"
__author__ = "Python Bitcoin Team"
__email__ = "team@pybitcoin.org"

from .core.blockchain import Blockchain
from .core.block import Block
from .core.transaction import Transaction
from .wallet.wallet import Wallet
from .network.node import Node

__all__ = [
    "Blockchain",
    "Block", 
    "Transaction",
    "Wallet",
    "Node",
    "__version__",
]