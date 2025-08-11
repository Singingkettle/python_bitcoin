"""
Script execution engine for Bitcoin script validation.

This module implements the stack-based virtual machine that executes
Bitcoin scripts to validate transactions.
"""

from typing import List, Optional, Tuple, Any
import hashlib

from ..core.types import Hash256, ScriptError
from ..crypto.hash import sha256, hash160, double_sha256
from ..crypto.keys import verify_signature
from .script import (
    Script, OpCode, cast_to_bool, bytes_to_bignum, bignum_to_bytes
)


class ScriptExecutor:
    """
    Bitcoin script execution engine.
    
    This class implements the stack-based virtual machine that executes
    Bitcoin scripts according to the consensus rules.
    """
    
    def __init__(self):
        """Initialize the script executor."""
        self.stack: List[bytes] = []
        self.alt_stack: List[bytes] = []
        self.if_stack: List[bool] = []
        self.op_count = 0
        self.max_ops = 201  # Maximum operations per script
    
    def execute_script(
        self, 
        script: Script, 
        transaction_hash: Optional[Hash256] = None,
        input_index: int = 0
    ) -> bool:
        """
        Execute a Bitcoin script.
        
        Args:
            script: Script to execute
            transaction_hash: Hash of the transaction being validated
            input_index: Index of the input being validated
            
        Returns:
            True if script execution succeeds and stack top is true
            
        Raises:
            ScriptError: If script execution fails
        """
        self.stack.clear()
        self.alt_stack.clear()
        self.if_stack.clear()
        self.op_count = 0
        
        try:
            for operation in script.operations:
                if not self._execute_operation(operation, transaction_hash, input_index):
                    return False
                
                self.op_count += 1
                if self.op_count > self.max_ops:
                    raise ScriptError("Script exceeded maximum operation count")
            
            # Check if execution stack is in a valid state
            if self.if_stack:
                raise ScriptError("Unmatched OP_IF/OP_ENDIF")
            
            # Script succeeds if stack is not empty and top element is true
            if not self.stack:
                return False
            
            return cast_to_bool(self.stack[-1])
            
        except Exception as e:
            if isinstance(e, ScriptError):
                raise
            else:
                raise ScriptError(f"Script execution error: {e}")
    
    def _execute_operation(
        self, 
        operation: Any, 
        transaction_hash: Optional[Hash256], 
        input_index: int
    ) -> bool:
        """Execute a single script operation."""
        
        # Check if we're in a false IF branch
        if self.if_stack and not all(self.if_stack):
            # Only execute IF/ELSE/ENDIF operations in false branches
            if isinstance(operation, int) and operation not in (
                OpCode.OP_IF, OpCode.OP_NOTIF, OpCode.OP_ELSE, OpCode.OP_ENDIF
            ):
                return True
        
        if isinstance(operation, bytes):
            # Data push
            self.stack.append(operation)
            return True
        
        # Execute opcode
        return self._execute_opcode(operation, transaction_hash, input_index)
    
    def _execute_opcode(
        self, 
        opcode: int, 
        transaction_hash: Optional[Hash256], 
        input_index: int
    ) -> bool:
        """Execute a specific opcode."""
        
        # Push value opcodes
        if opcode == OpCode.OP_0:
            self.stack.append(b'')
        elif opcode == OpCode.OP_1NEGATE:
            self.stack.append(bignum_to_bytes(-1))
        elif OpCode.OP_1 <= opcode <= OpCode.OP_16:
            value = opcode - OpCode.OP_1 + 1
            self.stack.append(bignum_to_bytes(value))
        
        # Control flow
        elif opcode == OpCode.OP_NOP:
            pass
        elif opcode == OpCode.OP_IF:
            if len(self.stack) < 1:
                raise ScriptError("OP_IF requires one stack element")
            value = cast_to_bool(self.stack.pop())
            self.if_stack.append(value)
        elif opcode == OpCode.OP_NOTIF:
            if len(self.stack) < 1:
                raise ScriptError("OP_NOTIF requires one stack element")
            value = not cast_to_bool(self.stack.pop())
            self.if_stack.append(value)
        elif opcode == OpCode.OP_ELSE:
            if not self.if_stack:
                raise ScriptError("OP_ELSE without OP_IF")
            self.if_stack[-1] = not self.if_stack[-1]
        elif opcode == OpCode.OP_ENDIF:
            if not self.if_stack:
                raise ScriptError("OP_ENDIF without OP_IF")
            self.if_stack.pop()
        elif opcode == OpCode.OP_VERIFY:
            if len(self.stack) < 1:
                raise ScriptError("OP_VERIFY requires one stack element")
            if not cast_to_bool(self.stack.pop()):
                raise ScriptError("OP_VERIFY failed")
        elif opcode == OpCode.OP_RETURN:
            raise ScriptError("OP_RETURN executed")
        
        # Stack operations
        elif opcode == OpCode.OP_DUP:
            if len(self.stack) < 1:
                raise ScriptError("OP_DUP requires one stack element")
            self.stack.append(self.stack[-1])
        elif opcode == OpCode.OP_DROP:
            if len(self.stack) < 1:
                raise ScriptError("OP_DROP requires one stack element")
            self.stack.pop()
        elif opcode == OpCode.OP_SWAP:
            if len(self.stack) < 2:
                raise ScriptError("OP_SWAP requires two stack elements")
            self.stack[-1], self.stack[-2] = self.stack[-2], self.stack[-1]
        
        # Bitwise logic
        elif opcode == OpCode.OP_EQUAL:
            if len(self.stack) < 2:
                raise ScriptError("OP_EQUAL requires two stack elements")
            a = self.stack.pop()
            b = self.stack.pop()
            self.stack.append(b'\x01' if a == b else b'')
        elif opcode == OpCode.OP_EQUALVERIFY:
            if len(self.stack) < 2:
                raise ScriptError("OP_EQUALVERIFY requires two stack elements")
            a = self.stack.pop()
            b = self.stack.pop()
            if a != b:
                raise ScriptError("OP_EQUALVERIFY failed")
        
        # Numeric operations
        elif opcode == OpCode.OP_1ADD:
            if len(self.stack) < 1:
                raise ScriptError("OP_1ADD requires one stack element")
            value = bytes_to_bignum(self.stack.pop())
            self.stack.append(bignum_to_bytes(value + 1))
        elif opcode == OpCode.OP_1SUB:
            if len(self.stack) < 1:
                raise ScriptError("OP_1SUB requires one stack element")
            value = bytes_to_bignum(self.stack.pop())
            self.stack.append(bignum_to_bytes(value - 1))
        elif opcode == OpCode.OP_ADD:
            if len(self.stack) < 2:
                raise ScriptError("OP_ADD requires two stack elements")
            b = bytes_to_bignum(self.stack.pop())
            a = bytes_to_bignum(self.stack.pop())
            self.stack.append(bignum_to_bytes(a + b))
        elif opcode == OpCode.OP_SUB:
            if len(self.stack) < 2:
                raise ScriptError("OP_SUB requires two stack elements")
            b = bytes_to_bignum(self.stack.pop())
            a = bytes_to_bignum(self.stack.pop())
            self.stack.append(bignum_to_bytes(a - b))
        
        # Crypto operations
        elif opcode == OpCode.OP_SHA256:
            if len(self.stack) < 1:
                raise ScriptError("OP_SHA256 requires one stack element")
            data = self.stack.pop()
            self.stack.append(sha256(data))
        elif opcode == OpCode.OP_HASH160:
            if len(self.stack) < 1:
                raise ScriptError("OP_HASH160 requires one stack element")
            data = self.stack.pop()
            self.stack.append(hash160(data))
        elif opcode == OpCode.OP_HASH256:
            if len(self.stack) < 1:
                raise ScriptError("OP_HASH256 requires one stack element")
            data = self.stack.pop()
            self.stack.append(double_sha256(data))
        elif opcode == OpCode.OP_CHECKSIG:
            return self._execute_checksig(transaction_hash, input_index)
        elif opcode == OpCode.OP_CHECKSIGVERIFY:
            if not self._execute_checksig(transaction_hash, input_index):
                raise ScriptError("OP_CHECKSIGVERIFY failed")
        
        # Disabled/unsupported opcodes
        elif opcode in (OpCode.OP_CAT, OpCode.OP_SUBSTR, OpCode.OP_LEFT, OpCode.OP_RIGHT,
                       OpCode.OP_INVERT, OpCode.OP_AND, OpCode.OP_OR, OpCode.OP_XOR,
                       OpCode.OP_2MUL, OpCode.OP_2DIV, OpCode.OP_MUL, OpCode.OP_DIV, OpCode.OP_MOD,
                       OpCode.OP_LSHIFT, OpCode.OP_RSHIFT):
            raise ScriptError(f"Disabled opcode: {opcode}")
        
        # NOP opcodes
        elif OpCode.OP_NOP1 <= opcode <= OpCode.OP_NOP10:
            pass
        
        else:
            raise ScriptError(f"Unknown opcode: {opcode}")
        
        return True
    
    def _execute_checksig(self, transaction_hash: Optional[Hash256], input_index: int) -> bool:
        """Execute OP_CHECKSIG operation."""
        if len(self.stack) < 2:
            raise ScriptError("OP_CHECKSIG requires two stack elements")
        
        public_key = self.stack.pop()
        signature = self.stack.pop()
        
        # For now, simplified signature verification
        # In a real implementation, this would extract the signature hash type
        # and compute the proper transaction hash for signing
        
        if transaction_hash is None:
            # Cannot verify without transaction context
            self.stack.append(b'')
            return False
        
        try:
            # Simplified verification - in reality, we'd need to:
            # 1. Extract hash type from signature
            # 2. Compute proper signature hash
            # 3. Verify signature
            
            is_valid = verify_signature(public_key, signature, transaction_hash)
            self.stack.append(b'\x01' if is_valid else b'')
            return is_valid
        except Exception:
            self.stack.append(b'')
            return False


def evaluate_script(
    script_sig: Script, 
    script_pub_key: Script,
    transaction_hash: Optional[Hash256] = None,
    input_index: int = 0
) -> bool:
    """
    Evaluate a complete script (scriptSig + scriptPubKey).
    
    Args:
        script_sig: Unlocking script (from transaction input)
        script_pub_key: Locking script (from previous transaction output)
        transaction_hash: Hash of the transaction being validated
        input_index: Index of the input being validated
        
    Returns:
        True if script evaluation succeeds
    """
    executor = ScriptExecutor()
    
    # First execute the scriptSig
    if not executor.execute_script(script_sig, transaction_hash, input_index):
        return False
    
    # Save the stack state
    stack_backup = executor.stack.copy()
    
    # Then execute the scriptPubKey with the stack from scriptSig
    try:
        return executor.execute_script(script_pub_key, transaction_hash, input_index)
    except ScriptError:
        return False