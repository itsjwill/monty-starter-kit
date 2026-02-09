"""
Utility functions for the Monty Python interpreter toolkit.

This module provides common utility functions for code analysis, validation,
security checks, and helper operations used throughout the Monty interpreter.
"""

import ast
import hashlib
import logging
import re
import sys
import time
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, TypeVar, Union

# Configure logging
logger = logging.getLogger(__name__)

# Type variables
T = TypeVar('T')
F = TypeVar('F', bound=Callable[..., Any])

# Security constants
DANGEROUS_BUILTINS = {
    'eval', 'exec', 'compile', '__import__', 'open', 'input', 'raw_input',
    'file', 'reload', 'vars', 'globals', 'locals', 'dir', 'help',
    'exit', 'quit', 'copyright', 'credits', 'license'
}

DANGEROUS_MODULES = {
    'os', 'sys', 'subprocess', 'socket', 'urllib', 'requests',
    'ftplib', 'smtplib', 'pickle', 'shelve', 'marshal',
    'importlib', 'runpy', 'code', 'codeop'
}

DANGEROUS_ATTRIBUTES = {
    '__import__', '__builtins__', '__globals__', '__locals__',
    '__dict__', '__class__', '__bases__', '__subclasses__',
    '__code__', '__func__', '__self__'
}


class SecurityError(Exception):
    """Raised when potentially dangerous code is detected."""
    pass


class ValidationError(Exception):
    """Raised when code validation fails."""
    pass


class CodeAnalysisResult:
    """Result of code analysis containing security and complexity metrics."""
    
    def __init__(
        self,
        is_safe: bool,
        complexity_score: int,
        warnings: List[str],
        errors: List[str],
        imports: Set[str],
        functions: Set[str],
        classes: Set[str]
    ):
        self.is_safe = is_safe
        self.complexity_score = complexity_score
        self.warnings = warnings
        self.errors = errors
        self.imports = imports
        self.functions = functions
        self.classes = classes


def timer(func: F) -> F:
    """
    Decorator to measure function execution time.
    
    Args:
        func: Function to be timed
        
    Returns:
        Wrapped function that logs execution time
    """
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start_time = time.perf_counter()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            end_time = time.perf_counter()
            execution_time = end_time - start_time
            logger.debug(f"{func.__name__} executed in {execution_time:.4f}s")
    
    return wrapper  # type: ignore


def validate_python_syntax(code: str) -> Tuple[bool, Optional[str]]:
    """
    Validate Python code syntax without executing it.
    
    Args:
        code: Python code string to validate
        
    Returns:
        Tuple of (is_valid, error_message)
        
    Example:
        >>> is_valid, error = validate_python_syntax("print('hello')")
        >>> assert is_valid is True
        >>> is_valid, error = validate_python_syntax("print('hello'")
        >>> assert is_valid is False
    """
    try:
        ast.parse(code)
        return True, None
    except SyntaxError as e:
        return False, f"Syntax error at line {e.lineno}: {e.msg}"
    except Exception as e:
        return False, f"Parse error: {str(e)}"


def analyze_code_security(code: str) -> CodeAnalysisResult:
    """
    Analyze Python code for security risks and complexity.
    
    Args:
        code: Python code string to analyze
        
    Returns:
        CodeAnalysisResult with security and complexity analysis
        
    Raises:
        ValidationError: If code cannot be parsed
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise ValidationError(f"Invalid Python syntax: {e}")
    
    warnings = []
    errors = []
    imports = set()
    functions = set()
    classes = set()
    complexity_score = 0
    
    class SecurityAnalyzer(ast.NodeVisitor):
        def visit_Import(self, node: ast.Import) -> None:
            for alias in node.names:
                module_name = alias.name
                imports.add(module_name)
                if module_name in DANGEROUS_MODULES:
                    errors.append(f"Dangerous module import: {module_name}")
            self.generic_visit(node)
        
        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            if node.module:
                imports.add(node.module)
                if node.module in DANGEROUS_MODULES:
                    errors.append(f"Dangerous module import: {node.module}")
            self.generic_visit(node)
        
        def visit_Call(self, node: ast.Call) -> None:
            nonlocal complexity_score
            complexity_score += 1
            
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
                if func_name in DANGEROUS_BUILTINS:
                    errors.append(f"Dangerous builtin function: {func_name}")
            
            self.generic_visit(node)
        
        def visit_Attribute(self, node: ast.Attribute) -> None:
            if node.attr in DANGEROUS_ATTRIBUTES:
                warnings.append(f"Potentially dangerous attribute access: {node.attr}")
            self.generic_visit(node)
        
        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            nonlocal complexity_score
            functions.add(node.name)
            complexity_score += len(node.body)
            self.generic_visit(node)
        
        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            nonlocal complexity_score
            functions.add(node.name)
            complexity_score += len(node.body)
            self.generic_visit(node)
        
        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            nonlocal complexity_score
            classes.add(node.name)
            complexity_score += len(node.body)
            self.generic_visit(node)
        
        def visit_For(self, node: ast.For) -> None:
            nonlocal complexity_score
            complexity_score += 2  # Loops add complexity
            self.generic_visit(node)
        
        def visit_While(self, node: ast.While) -> None:
            nonlocal complexity_score
            complexity_score += 2  # Loops add complexity
            self.generic_visit(node)
        
        def visit_If(self, node: ast.If) -> None:
            nonlocal complexity_score
            complexity_score += 1  # Conditionals add complexity
            self.generic_visit(node)
    
    analyzer = SecurityAnalyzer()
    analyzer.visit(tree)
    
    # Determine if code is safe
    is_safe = len(errors) == 0
    
    return CodeAnalysisResult(
        is_safe=is_safe,
        complexity_score=complexity_score,
        warnings=warnings,
        errors=errors,
        imports=imports,
        functions=functions,
        classes=classes
    )


def sanitize_code(code: str) -> str:
    """
    Basic code sanitization to remove potentially dangerous patterns.
    
    Args:
        code: Python code string to sanitize
        
    Returns:
        Sanitized code string
    """
    # Remove comments that might contain injection attempts
    lines = code.split('\n')
    sanitized_lines = []
    
    for line in lines:
        # Remove inline comments but preserve string literals
        if '#' in line:
            # Simple check - this could be improved with proper parsing
            in_string = False
            quote_char = None
            for i, char in enumerate(line):
                if char in ['"', "'"] and (i == 0 or line[i-1] != '\\'):
                    if not in_string:
                        in_string = True
                        quote_char = char
                    elif char == quote_char:
                        in_string = False
                        quote_char = None
                elif char == '#' and not in_string:
                    line = line[:i]
                    break
        
        sanitized_lines.append(line.rstrip())
    
    return '\n'.join(sanitized_lines)


def calculate_code_hash(code: str) -> str:
    """
    Calculate SHA-256 hash of code for caching and integrity checks.
    
    Args:
        code: Python code string
        
    Returns:
        Hexadecimal hash string
    """
    return hashlib.sha256(code.encode('utf-8')).hexdigest()


def extract_imports(code: str) -> List[str]:
    """
    Extract all import statements from Python code.
    
    Args:
        code: Python code string
        
    Returns:
        List of imported module names
        
    Raises:
        ValidationError: If code cannot be parsed
    """
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise ValidationError(f"Invalid Python syntax: {e}")
    
    imports = []
    
    class ImportExtractor(ast.NodeVisitor):
        def visit_Import(self, node: ast.Import) -> None:
            for alias in node.names:
                imports.append(alias.name)
        
        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            if node.module:
                imports.append(node.module)
    
    extractor = ImportExtractor()
    extractor.visit(tree)
    
    return imports


def limit_execution_time(seconds: int) -> Callable[[F], F]:
    """
    Decorator to limit function execution time.
    
    Args:
        seconds: Maximum execution time in seconds
        
    Returns:
        Decorator function
        
    Note:
        This is a simple timeout implementation. For production use,
        consider using more robust timeout mechanisms.
    """
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            import signal
            
            def timeout_handler(signum: int, frame: Any) -> None:
                raise TimeoutError(f"Function {func.__name__} timed out after {seconds} seconds")
            
            # Set up signal handler for timeout
            old_handler = signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(seconds)
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                signal.alarm(0)  # Cancel the alarm
                signal.signal(signal.SIGALRM, old_handler)  # Restore old handler
        
        return wrapper  # type: ignore
    
    return decorator


def safe_eval(
    expression: str,
    allowed_names: Optional[Dict[str, Any]] = None,
    allowed_functions: Optional[Set[str]] = None
) -> Any:
    """
    Safely evaluate a Python expression with restricted namespace.
    
    Args:
        expression: Python expression to evaluate
        allowed_names: Dictionary of allowed variable names and values
        allowed_functions: Set of allowed function names
        
    Returns:
        Result of expression evaluation
        
    Raises:
        SecurityError: If expression contains dangerous operations
        ValidationError: If expression is invalid
        
    Example:
        >>> result = safe_eval("2 + 3")
        >>> assert result == 5
        >>> safe_eval("__import__('os')")  # Raises SecurityError
    """
    if allowed_names is None:
        allowed_names = {}
    
    if allowed_functions is None:
        allowed_functions = {
            'abs', 'min', 'max', 'len', 'sum', 'round', 'sorted',
            'reversed', 'enumerate', 'zip', 'range', 'bool', 'int',
            'float', 'str', 'list', 'dict', 'set', 'tuple'
        }
    
    # Validate syntax first
    is_valid, error = validate_python_syntax(expression)
    if not is_valid:
        raise ValidationError(f"Invalid expression: {error}")
    
    # Analyze for security risks
    analysis = analyze_code_security(expression)
    if not analysis.is_safe:
        raise SecurityError(f"Unsafe expression: {', '.join(analysis.errors)}")
    
    # Create restricted namespace
    safe_builtins = {name: __builtins__[name] for name in allowed_functions 
                    if name in __builtins__}
    
    namespace = {
        '__builtins__': safe_builtins,
        **allowed_names
    }
    
    try:
        return eval(expression, namespace)
    except Exception as e:
        raise ValidationError(f"Evaluation error: {e}")


def format_code_output(
    result: Any,
    max_length: int = 1000,
    max_lines: int = 50
) -> str:
    """
    Format code execution result for safe display.
    
    Args:
        result: Result object to format
        max_length: Maximum string length
        max_lines: Maximum number of lines
        
    Returns:
        Formatted string representation
    """
    try:
        output = str(result)
    except Exception:
        output = f"<{type(result).__name__} object>"
    
    # Limit length
    if len(output) > max_length:
        output = output[:max_length] + "... (truncated)"
    
    # Limit lines
    lines = output.split('\n')
    if len(lines) > max_lines:
        lines = lines[:max_lines] + ["... (truncated)"]
        output = '\n'.join(lines)
    
    return output


def get_python_version_info() -> Dict[str, Any]:
    """
    Get comprehensive Python version and environment information.
    
    Returns:
        Dictionary with Python version details
    """
    return {
        'version': sys.version,
        'version_info': {
            'major': sys.version_info.major,
            'minor': sys.version_info.minor,
            'micro': sys.version_info.micro,
            'releaselevel': sys.version_info.releaselevel,
            'serial': sys.version_info.serial
        },
        'executable': sys.executable,
        'platform': sys.platform,
        'path': sys.path[:5],  # First 5 paths only for security
        'modules': len(sys.modules)
    }


# Example usage and testing
if __name__ == "__main__":
    # Test code validation
    print("Testing code validation...")
    
    valid_code = """
def hello(name):
    return f"Hello, {name}!"

result = hello("World")
print(result)
"""
    
    invalid_code = """
import os
os.system("rm -rf /")
"""
    
    # Test syntax validation
    is_valid, error = validate_python_syntax(valid_code)
    print(f"Valid code syntax check: {is_valid}")
    
    is_valid, error = validate_python_syntax("print('hello'")
    print(f"Invalid syntax check: {is_valid}, Error: {error}")
    