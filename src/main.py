"""
Monty: A minimal, secure Python interpreter toolkit.

This module provides the main interpreter functionality for executing
Python code in a controlled, secure environment.
"""

import ast
import sys
import traceback
from contextlib import contextmanager
from io import StringIO
from typing import Any, Dict, List, Optional, Set, TextIO, Union
from types import CodeType

from .utils import SecurityValidator, OutputCapture, safe_eval


class MontyInterpreter:
    """
    A secure Python interpreter with configurable restrictions and monitoring.
    
    This interpreter provides a controlled environment for executing Python code
    with built-in security features and output capturing capabilities.
    """
    
    def __init__(
        self,
        allowed_modules: Optional[Set[str]] = None,
        max_execution_time: float = 30.0,
        max_memory_mb: int = 100,
        enable_builtins: bool = True,
        restricted_names: Optional[Set[str]] = None
    ) -> None:
        """
        Initialize the Monty interpreter.
        
        Args:
            allowed_modules: Set of module names that can be imported
            max_execution_time: Maximum execution time in seconds
            max_memory_mb: Maximum memory usage in MB
            enable_builtins: Whether to allow built-in functions
            restricted_names: Set of names that cannot be used
        """
        self.allowed_modules = allowed_modules or {
            'math', 'random', 'datetime', 'json', 're', 'collections',
            'itertools', 'functools', 'operator', 'string', 'decimal'
        }
        self.max_execution_time = max_execution_time
        self.max_memory_mb = max_memory_mb
        self.enable_builtins = enable_builtins
        self.restricted_names = restricted_names or {
            'exec', 'eval', 'compile', 'open', 'input', '__import__',
            'globals', 'locals', 'vars', 'dir', 'getattr', 'setattr',
            'delattr', 'hasattr'
        }
        
        self.validator = SecurityValidator(
            allowed_modules=self.allowed_modules,
            restricted_names=self.restricted_names
        )
        self.global_namespace: Dict[str, Any] = {}
        self._setup_namespace()
    
    def _setup_namespace(self) -> None:
        """Set up the global namespace for code execution."""
        if self.enable_builtins:
            # Create a restricted builtins dict
            safe_builtins = {
                'abs', 'all', 'any', 'bool', 'chr', 'dict', 'enumerate',
                'filter', 'float', 'int', 'len', 'list', 'map', 'max',
                'min', 'ord', 'pow', 'print', 'range', 'reversed', 'round',
                'set', 'sorted', 'str', 'sum', 'tuple', 'type', 'zip'
            }
            
            import builtins
            restricted_builtins = {
                name: getattr(builtins, name)
                for name in safe_builtins
                if hasattr(builtins, name)
            }
            
            self.global_namespace['__builtins__'] = restricted_builtins
        else:
            self.global_namespace['__builtins__'] = {}
    
    def validate_code(self, code: str) -> bool:
        """
        Validate code for security issues.
        
        Args:
            code: Python code string to validate
            
        Returns:
            True if code is safe to execute
            
        Raises:
            SecurityError: If code contains unsafe operations
        """
        return self.validator.validate(code)
    
    def execute(
        self,
        code: str,
        capture_output: bool = True,
        return_last_expr: bool = True
    ) -> Dict[str, Any]:
        """
        Execute Python code in the secure environment.
        
        Args:
            code: Python code string to execute
            capture_output: Whether to capture stdout/stderr
            return_last_expr: Whether to return the last expression value
            
        Returns:
            Dictionary containing execution results:
            - 'success': bool indicating if execution succeeded
            - 'result': return value of last expression (if any)
            - 'output': captured stdout/stderr
            - 'error': error message if execution failed
            - 'namespace': updated global namespace
        """
        result = {
            'success': False,
            'result': None,
            'output': '',
            'error': None,
            'namespace': self.global_namespace.copy()
        }
        
        try:
            # Validate code first
            self.validate_code(code)
            
            # Parse the code
            tree = ast.parse(code)
            
            # Split into statements and potential last expression
            statements = tree.body[:-1] if tree.body else []
            last_node = tree.body[-1] if tree.body else None
            
            output_capture = OutputCapture() if capture_output else None
            
            with self._execution_context(output_capture):
                # Execute all statements except the last one
                if statements:
                    exec_tree = ast.Module(body=statements, type_ignores=[])
                    exec_code = compile(exec_tree, '<monty>', 'exec')
                    exec(exec_code, self.global_namespace)
                
                # Handle the last statement/expression
                if last_node:
                    if isinstance(last_node, ast.Expr) and return_last_expr:
                        # Last node is an expression, evaluate it
                        expr_code = compile(
                            ast.Expression(body=last_node.value),
                            '<monty>',
                            'eval'
                        )
                        result['result'] = eval(expr_code, self.global_namespace)
                    else:
                        # Last node is a statement, execute it
                        stmt_tree = ast.Module(body=[last_node], type_ignores=[])
                        stmt_code = compile(stmt_tree, '<monty>', 'exec')
                        exec(stmt_code, self.global_namespace)
            
            result['success'] = True
            result['namespace'] = self.global_namespace.copy()
            
            if output_capture:
                result['output'] = output_capture.get_output()
                
        except Exception as e:
            result['error'] = f"{type(e).__name__}: {str(e)}"
            result['traceback'] = traceback.format_exc()
            
            if output_capture:
                result['output'] = output_capture.get_output()
        
        return result
    
    @contextmanager
    def _execution_context(self, output_capture: Optional[OutputCapture] = None):
        """Context manager for safe code execution."""
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        
        try:
            if output_capture:
                sys.stdout = output_capture.stdout
                sys.stderr = output_capture.stderr
            yield
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr
    
    def reset_namespace(self) -> None:
        """Reset the global namespace to initial state."""
        self.global_namespace.clear()
        self._setup_namespace()
    
    def set_variable(self, name: str, value: Any) -> None:
        """
        Set a variable in the global namespace.
        
        Args:
            name: Variable name
            value: Variable value
        """
        if name in self.restricted_names:
            raise ValueError(f"Cannot set restricted variable: {name}")
        self.global_namespace[name] = value
    
    def get_variable(self, name: str) -> Any:
        """
        Get a variable from the global namespace.
        
        Args:
            name: Variable name
            
        Returns:
            Variable value
            
        Raises:
            KeyError: If variable doesn't exist
        """
        return self.global_namespace[name]
    
    def list_variables(self) -> Dict[str, str]:
        """
        List all variables in the global namespace.
        
        Returns:
            Dictionary mapping variable names to their type names
        """
        return {
            name: type(value).__name__
            for name, value in self.global_namespace.items()
            if not name.startswith('__')
        }


def create_interpreter(**kwargs) -> MontyInterpreter:
    """
    Factory function to create a MontyInterpreter instance.
    
    Args:
        **kwargs: Arguments to pass to MontyInterpreter constructor
        
    Returns:
        Configured MontyInterpreter instance
    """
    return MontyInterpreter(**kwargs)


def quick_execute(code: str, **interpreter_kwargs) -> Dict[str, Any]:
    """
    Quick execution of Python code with default security settings.
    
    Args:
        code: Python code string to execute
        **interpreter_kwargs: Additional arguments for interpreter
        
    Returns:
        Execution result dictionary
    """
    interpreter = create_interpreter(**interpreter_kwargs)
    return interpreter.execute(code)


if __name__ == "__main__":
    # Example usage and testing
    print("Monty Python Interpreter - Example Usage")
    print("=" * 50)
    
    # Create interpreter
    interpreter = create_interpreter()
    
    # Example 1: Simple arithmetic
    result = interpreter.execute("2 + 2")
    print(f"2 + 2 = {result['result']}")
    print(f"Success: {result['success']}")
    
    # Example 2: Variable assignment and usage
    code = """
x = 10
y = 20
z = x + y
print(f"x + y = {z}")
z
"""
    result = interpreter.execute(code)
    print(f"\nOutput: {result['output']}")
    print(f"Result: {result['result']}")
    
    # Example 3: Error handling
    result = interpreter.execute("1 / 0")
    print(f"\nError handling test:")
    print(f"Success: {result['success']}")
    print(f"Error: {result['error']}")
    
    # Example 4: Security validation
    try:
        result = interpreter.execute("import os; os.system('ls')")
        print(f"\nSecurity test result: {result}")
    except Exception as e:
        print(f"\nSecurity validation caught: {e}")
    
    # Example 5: List variables
    interpreter.set_variable("test_var", 42)
    variables = interpreter.list_variables()
    print(f"\nVariables in namespace: {variables}")
    
    # Example 6: Quick execute
    result = quick_execute("sum([1, 2, 3, 4, 5])")
    print(f"\nQuick execute sum: {result['result']}")