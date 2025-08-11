"""
Bitcoin Script implementation.

This module implements Bitcoin's stack-based scripting language used for
transaction validation. It includes opcodes, script execution, and validation.
"""

from typing import List, Optional, Union, Any
from enum import IntEnum
import struct

from ..core.types import Hash256, ValidationError, ScriptError
from ..crypto.hash import sha256, hash160, double_sha256
from ..crypto.keys import verify_signature


class OpCode(IntEnum):
    """Bitcoin script opcodes."""
    
    # Push value
    OP_0 = 0x00
    OP_FALSE = OP_0
    OP_PUSHDATA1 = 0x4c
    OP_PUSHDATA2 = 0x4d
    OP_PUSHDATA4 = 0x4e
    OP_1NEGATE = 0x4f
    OP_RESERVED = 0x50
    OP_1 = 0x51
    OP_TRUE = OP_1
    OP_2 = 0x52
    OP_3 = 0x53
    OP_4 = 0x54
    OP_5 = 0x55
    OP_6 = 0x56
    OP_7 = 0x57
    OP_8 = 0x58
    OP_9 = 0x59
    OP_10 = 0x5a
    OP_11 = 0x5b
    OP_12 = 0x5c
    OP_13 = 0x5d
    OP_14 = 0x5e
    OP_15 = 0x5f
    OP_16 = 0x60
    
    # Control
    OP_NOP = 0x61
    OP_VER = 0x62
    OP_IF = 0x63
    OP_NOTIF = 0x64
    OP_VERIF = 0x65
    OP_VERNOTIF = 0x66
    OP_ELSE = 0x67
    OP_ENDIF = 0x68
    OP_VERIFY = 0x69
    OP_RETURN = 0x6a
    
    # Stack ops
    OP_TOALTSTACK = 0x6b
    OP_FROMALTSTACK = 0x6c
    OP_2DROP = 0x6d
    OP_2DUP = 0x6e
    OP_3DUP = 0x6f
    OP_2OVER = 0x70
    OP_2ROT = 0x71
    OP_2SWAP = 0x72
    OP_IFDUP = 0x73
    OP_DEPTH = 0x74
    OP_DROP = 0x75
    OP_DUP = 0x76
    OP_NIP = 0x77
    OP_OVER = 0x78
    OP_PICK = 0x79
    OP_ROLL = 0x7a
    OP_ROT = 0x7b
    OP_SWAP = 0x7c
    OP_TUCK = 0x7d
    
    # String ops
    OP_CAT = 0x7e  # Disabled
    OP_SUBSTR = 0x7f  # Disabled
    OP_LEFT = 0x80  # Disabled
    OP_RIGHT = 0x81  # Disabled
    OP_SIZE = 0x82
    
    # Bitwise logic
    OP_INVERT = 0x83  # Disabled
    OP_AND = 0x84  # Disabled
    OP_OR = 0x85  # Disabled
    OP_XOR = 0x86  # Disabled
    OP_EQUAL = 0x87
    OP_EQUALVERIFY = 0x88
    OP_RESERVED1 = 0x89
    OP_RESERVED2 = 0x8a
    
    # Numeric
    OP_1ADD = 0x8b
    OP_1SUB = 0x8c
    OP_2MUL = 0x8d  # Disabled
    OP_2DIV = 0x8e  # Disabled
    OP_NEGATE = 0x8f
    OP_ABS = 0x90
    OP_NOT = 0x91
    OP_0NOTEQUAL = 0x92
    
    OP_ADD = 0x93
    OP_SUB = 0x94
    OP_MUL = 0x95  # Disabled
    OP_DIV = 0x96  # Disabled
    OP_MOD = 0x97  # Disabled
    OP_LSHIFT = 0x98  # Disabled
    OP_RSHIFT = 0x99  # Disabled
    
    OP_BOOLAND = 0x9a
    OP_BOOLOR = 0x9b
    OP_NUMEQUAL = 0x9c
    OP_NUMEQUALVERIFY = 0x9d
    OP_NUMNOTEQUAL = 0x9e
    OP_LESSTHAN = 0x9f
    OP_GREATERTHAN = 0xa0
    OP_LESSTHANOREQUAL = 0xa1
    OP_GREATERTHANOREQUAL = 0xa2
    OP_MIN = 0xa3
    OP_MAX = 0xa4
    
    OP_WITHIN = 0xa5
    
    # Crypto
    OP_RIPEMD160 = 0xa6
    OP_SHA1 = 0xa7
    OP_SHA256 = 0xa8
    OP_HASH160 = 0xa9
    OP_HASH256 = 0xaa
    OP_CODESEPARATOR = 0xab
    OP_CHECKSIG = 0xac
    OP_CHECKSIGVERIFY = 0xad
    OP_CHECKMULTISIG = 0xae
    OP_CHECKMULTISIGVERIFY = 0xaf
    
    # Expansion
    OP_NOP1 = 0xb0
    OP_NOP2 = 0xb1
    OP_NOP3 = 0xb2
    OP_NOP4 = 0xb3
    OP_NOP5 = 0xb4
    OP_NOP6 = 0xb5
    OP_NOP7 = 0xb6
    OP_NOP8 = 0xb7
    OP_NOP9 = 0xb8
    OP_NOP10 = 0xb9
    
    # Invalid opcodes
    OP_INVALIDOPCODE = 0xff


class Script:
    """
    Represents a Bitcoin script.
    
    A script is a list of operations (opcodes and data pushes) that define
    the conditions for spending a transaction output.
    """
    
    def __init__(self, operations: Optional[List[Union[int, bytes]]] = None):
        """
        Initialize a script.
        
        Args:
            operations: List of opcodes (int) and data pushes (bytes)
        """
        self.operations = operations or []
    
    def __lshift__(self, operation: Union[int, bytes, 'Script']) -> 'Script':
        """
        Add an operation to the script using << operator.
        
        Args:
            operation: Opcode, data, or another script to append
            
        Returns:
            Self for chaining
        """
        if isinstance(operation, Script):
            self.operations.extend(operation.operations)
        else:
            self.operations.append(operation)
        return self
    
    def serialize(self) -> bytes:
        """
        Serialize the script to bytes.
        
        Returns:
            Serialized script
        """
        result = b""
        
        for op in self.operations:
            if isinstance(op, int):
                # It's an opcode
                result += bytes([op])
            elif isinstance(op, bytes):
                # It's data to push
                data_len = len(op)
                if data_len <= 75:  # OP_PUSHDATA0
                    result += bytes([data_len])
                elif data_len <= 255:  # OP_PUSHDATA1
                    result += bytes([OpCode.OP_PUSHDATA1, data_len])
                elif data_len <= 65535:  # OP_PUSHDATA2
                    result += bytes([OpCode.OP_PUSHDATA2]) + struct.pack("<H", data_len)
                else:  # OP_PUSHDATA4
                    result += bytes([OpCode.OP_PUSHDATA4]) + struct.pack("<I", data_len)
                result += op
        
        return result
    
    @classmethod
    def deserialize(cls, data: bytes) -> 'Script':
        """
        Deserialize a script from bytes.
        
        Args:
            data: Serialized script data
            
        Returns:
            Script instance
        """
        operations = []
        i = 0
        
        while i < len(data):
            opcode = data[i]
            i += 1
            
            if opcode <= OpCode.OP_PUSHDATA4:
                # Data push operation
                if opcode <= 75:  # Direct push
                    push_size = opcode
                elif opcode == OpCode.OP_PUSHDATA1:
                    push_size = data[i]
                    i += 1
                elif opcode == OpCode.OP_PUSHDATA2:
                    push_size = struct.unpack("<H", data[i:i+2])[0]
                    i += 2
                elif opcode == OpCode.OP_PUSHDATA4:
                    push_size = struct.unpack("<I", data[i:i+4])[0]
                    i += 4
                
                # Extract the data
                push_data = data[i:i+push_size]
                operations.append(push_data)
                i += push_size
            else:
                # Regular opcode
                operations.append(opcode)
        
        return cls(operations)
    
    def is_pay_to_pubkey(self) -> bool:
        """Check if this is a pay-to-pubkey script (pubkey OP_CHECKSIG)."""
        return (len(self.operations) == 2 and
                isinstance(self.operations[0], bytes) and
                self.operations[1] == OpCode.OP_CHECKSIG)
    
    def is_pay_to_pubkey_hash(self) -> bool:
        """Check if this is a pay-to-pubkey-hash script."""
        return (len(self.operations) == 5 and
                self.operations[0] == OpCode.OP_DUP and
                self.operations[1] == OpCode.OP_HASH160 and
                isinstance(self.operations[2], bytes) and
                len(self.operations[2]) == 20 and
                self.operations[3] == OpCode.OP_EQUALVERIFY and
                self.operations[4] == OpCode.OP_CHECKSIG)
    
    def get_pubkey_hash(self) -> Optional[bytes]:
        """Extract the pubkey hash from a P2PKH script."""
        if self.is_pay_to_pubkey_hash():
            return self.operations[2]
        return None
    
    def __eq__(self, other: object) -> bool:
        """Check equality with another Script."""
        if not isinstance(other, Script):
            return NotImplemented
        return self.operations == other.operations
    
    def __repr__(self) -> str:
        """String representation for debugging."""
        return f"Script({self.operations})"
    
    def __hash__(self) -> int:
        """Hash for use in sets and dicts."""
        return hash(tuple(self.operations))


def cast_to_bool(data: bytes) -> bool:
    """
    Cast script data to boolean.
    
    In Bitcoin script, false is represented by empty data or zero,
    everything else is true.
    
    Args:
        data: Script data
        
    Returns:
        Boolean value
    """
    if not data:
        return False
    
    # Check if all bytes are zero
    for byte in data:
        if byte != 0:
            return True
    
    return False


def bytes_to_bignum(data: bytes) -> int:
    """Convert bytes to a big number (little-endian)."""
    if not data:
        return 0
    
    # Handle negative numbers (if the most significant bit is set)
    is_negative = (data[-1] & 0x80) != 0
    
    if is_negative:
        # Remove the sign bit and convert
        data_copy = bytearray(data)
        data_copy[-1] &= 0x7f
        value = int.from_bytes(data_copy, 'little')
        return -value
    else:
        return int.from_bytes(data, 'little')


def bignum_to_bytes(value: int) -> bytes:
    """Convert a big number to bytes (little-endian)."""
    if value == 0:
        return b''
    
    is_negative = value < 0
    abs_value = abs(value)
    
    # Calculate the number of bytes needed
    byte_length = (abs_value.bit_length() + 7) // 8
    
    # Convert to bytes
    result = abs_value.to_bytes(byte_length, 'little')
    
    # Handle negative numbers
    if is_negative:
        # If the most significant bit is already set, we need an extra byte
        if result[-1] & 0x80:
            result += b'\x80'
        else:
            # Set the sign bit
            result = result[:-1] + bytes([result[-1] | 0x80])
    else:
        # If positive but the sign bit is set, add a zero byte
        if result[-1] & 0x80:
            result += b'\x00'
    
    return result