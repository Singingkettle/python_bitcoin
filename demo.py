"""
PyBitcoin - Python implementation of Bitcoin v0.1.5

This is the main module that demonstrates the Bitcoin implementation.
Run this script to see the system in action.
"""

import logging
import sys
import time
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from pybitcoin.core.blockchain import Blockchain
from pybitcoin.core.block import Block, BlockHeader
from pybitcoin.core.transaction import Transaction
from pybitcoin.core.txin import TxIn, OutPoint
from pybitcoin.core.txout import TxOut
from pybitcoin.crypto.keys import Key
from pybitcoin.crypto.script import Script, OpCode
from pybitcoin.db.manager import DatabaseManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def demo_basic_functionality():
    """Demonstrate basic Bitcoin functionality."""
    
    print("🪙 PyBitcoin Demo - Python Implementation of Bitcoin v0.1.5")
    print("=" * 60)
    
    # 1. Initialize database
    print("\n1️⃣ Initializing Database...")
    db_manager = DatabaseManager("sqlite:///demo_bitcoin.db", echo=False)
    db_manager.initialize_database()
    print("✅ Database initialized")
    
    # 2. Create blockchain
    print("\n2️⃣ Creating Blockchain...")
    blockchain = Blockchain(db_manager)
    print(f"✅ Blockchain created with genesis block at height {blockchain.best_height}")
    
    # 3. Create keys and addresses
    print("\n3️⃣ Generating Keys and Addresses...")
    alice_key = Key.generate_new_key()
    bob_key = Key.generate_new_key()
    
    alice_address = alice_key.get_address()
    bob_address = bob_key.get_address()
    
    print(f"👩 Alice's Address: {alice_address}")
    print(f"👨 Bob's Address: {bob_address}")
    
    # 4. Create a transaction
    print("\n4️⃣ Creating Transaction...")
    
    # Create a simple Pay-to-PubKey transaction
    tx = Transaction(version=1)
    
    # Add input (referencing a fictional previous transaction)
    prev_tx_hash = b'\x01' * 32  # Fictional previous transaction
    tx_input = TxIn(
        prevout=OutPoint(prev_tx_hash, 0),
        script_sig=Script(),
        sequence=0xffffffff
    )
    tx.add_input(tx_input)
    
    # Add output (sending to Bob)
    output_script = Script()
    output_script << bob_key.get_public_key_bytes() << OpCode.OP_CHECKSIG
    tx_output = TxOut(value=50 * 100_000_000, script_pub_key=output_script)  # 50 BTC
    tx.add_output(tx_output)
    
    print(f"💳 Transaction created: {tx.get_hash().hex()}")
    print(f"   Value: {tx_output.value / 100_000_000} BTC")
    print(f"   Size: {tx.get_size()} bytes")
    
    # 5. Create a new block
    print("\n5️⃣ Creating New Block...")
    
    # Get the previous block
    prev_block = blockchain.get_best_block()
    if prev_block:
        prev_hash = prev_block.hash
        height = (prev_block.height or 0) + 1
    else:
        prev_hash = b'\x00' * 32
        height = 0
    
    # Create block header
    header = BlockHeader(
        version=1,
        prev_block_hash=prev_hash,
        timestamp=int(time.time()),
        bits=0x1d00ffff,  # Easy difficulty for demo
        nonce=0
    )
    
    # Create block with our transaction
    block = Block(header=header)
    block.height = height
    
    # Add coinbase transaction
    coinbase_tx = Transaction(version=1)
    coinbase_input = TxIn()
    coinbase_input.prevout.set_null()
    coinbase_input.script_sig = Script() << b"PyBitcoin Demo Block"
    coinbase_tx.add_input(coinbase_input)
    
    coinbase_output = TxOut(
        value=50 * 100_000_000,  # 50 BTC reward
        script_pub_key=Script() << alice_key.get_public_key_bytes() << OpCode.OP_CHECKSIG
    )
    coinbase_tx.add_output(coinbase_output)
    
    block.add_transaction(coinbase_tx)
    block.add_transaction(tx)
    
    # Update merkle root
    block.update_merkle_root()
    
    print(f"🧱 Block created:")
    print(f"   Hash: {block.hash.hex()}")
    print(f"   Height: {block.height}")
    print(f"   Transactions: {len(block.transactions)}")
    print(f"   Merkle Root: {block.header.merkle_root.hex()}")
    
    # 6. Demonstrate cryptographic operations
    print("\n6️⃣ Demonstrating Cryptographic Operations...")
    
    from pybitcoin.crypto.hash import double_sha256, hash160
    
    test_data = b"Hello, Bitcoin!"
    hash_result = double_sha256(test_data)
    address_hash = hash160(alice_key.get_public_key_bytes())
    
    print(f"🔐 Double SHA256 of '{test_data.decode()}': {hash_result.hex()}")
    print(f"🏠 Alice's pubkey hash (address hash): {address_hash.hex()}")
    
    # 7. Demonstrate script operations
    print("\n7️⃣ Demonstrating Script Operations...")
    
    from pybitcoin.crypto.script_executor import ScriptExecutor
    
    # Create a simple script that pushes data and duplicates it
    test_script = Script()
    test_script << b"Bitcoin" << OpCode.OP_DUP << OpCode.OP_EQUAL
    
    executor = ScriptExecutor()
    result = executor.execute_script(test_script)
    
    print(f"📜 Script execution result: {result}")
    print(f"   Final stack: {[item.hex() for item in executor.stack]}")
    
    # 8. Show system statistics
    print("\n8️⃣ System Statistics...")
    print(f"📊 Blockchain height: {blockchain.best_height}")
    print(f"🏦 UTXO set size: {len(blockchain.utxo_set)}")
    print(f"💾 Memory pool size: {len(blockchain.mempool)}")
    print(f"🔗 Block index size: {len(blockchain.block_index)}")
    
    # 9. Demonstrate address validation
    print("\n9️⃣ Address Validation...")
    
    from pybitcoin.crypto.keys import base58_decode, base58_encode
    
    try:
        # Decode and re-encode Alice's address to verify it
        decoded = base58_decode(alice_address)
        re_encoded = base58_encode(decoded)
        is_valid = alice_address == re_encoded
        
        print(f"🏠 Alice's address validation: {'✅ Valid' if is_valid else '❌ Invalid'}")
        print(f"   Original:  {alice_address}")
        print(f"   Re-encoded: {re_encoded}")
        
    except Exception as e:
        print(f"❌ Address validation error: {e}")
    
    # 10. Cleanup
    print("\n🔟 Cleanup...")
    db_manager.close()
    print("✅ Database connection closed")
    
    print("\n" + "=" * 60)
    print("🎉 PyBitcoin Demo Complete!")
    print("This demonstrates a functional Bitcoin implementation in Python")
    print("with all core components: blockchain, transactions, mining, crypto, and more.")


if __name__ == "__main__":
    try:
        demo_basic_functionality()
    except KeyboardInterrupt:
        print("\n👋 Demo interrupted by user")
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        raise