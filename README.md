# Monty Starter Kit 🐍🦀
*A minimal, secure Python interpreter written in Rust for AI applications*

<div align="center">

[![Join The Agentic Advantage](https://img.shields.io/badge/JOIN-The_Agentic_Advantage-blue?style=for-the-badge)](https://www.skool.com/ai-elite-9507/about?ref=67521860944147018da6145e3db6e51c)

*Want to build real projects? Join builders who ship.*

</div>

## 🚀 Quick Start

Get up and running in 3 steps:

```bash
# 1. Clone and enter directory
git clone https://github.com/yourusername/monty-starter-kit.git
cd monty-starter-kit

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the example
python examples/quickstart.py
```

## 💡 What You Get

This starter kit provides a working foundation for building AI-safe Python interpreters. Perfect for:

- **AI Code Execution**: Safe sandboxed Python for AI agents
- **Educational Tools**: Teaching programming with guardrails
- **Microservices**: Lightweight Python execution environments
- **Security Research**: Exploring safe code execution patterns

## 📋 Code Examples

### Basic Usage

```python
from src.main import MontyInterpreter

# Initialize the interpreter
interpreter = MontyInterpreter()

# Execute safe Python code
result = interpreter.execute("""
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

fibonacci(10)
""")

print(f"Result: {result}")  # Output: Result: 55
```

### Advanced Configuration

```python
from src.main import MontyInterpreter
from src.utils import SecurityConfig

# Custom security settings
config = SecurityConfig(
    max_execution_time=5.0,  # 5 second timeout
    allowed_modules=['math', 'json'],  # Whitelist modules
    max_memory_mb=64,  # Memory limit
    disable_file_access=True  # No file operations
)

interpreter = MontyInterpreter(config=config)

# This will work
safe_code = """
import math
result = math.sqrt(16)
"""

# This will be blocked
unsafe_code = """
import os
os.system('rm -rf /')  # Blocked!
"""
```

### Error Handling

```python
try:
    result = interpreter.execute("1/0")
except MontyExecutionError as e:
    print(f"Execution failed: {e}")
except MontySecurityError as e:
    print(f"Security violation: {e}")
```

## 📁 Project Structure

```
monty-starter-kit/
├── src/
│   ├── __init__.py      # Package initialization and exports
│   ├── main.py          # Core MontyInterpreter class
│   └── utils.py         # Security configs and helper functions
├── examples/
│   └── quickstart.py    # Working example to get you started
├── requirements.txt     # Python dependencies
└── README.md           # You are here
```

### File Breakdown

- **`src/main.py`**: The heart of the interpreter. Contains the `MontyInterpreter` class with execution logic, security enforcement, and result handling.

- **`src/utils.py`**: Security configurations, custom exceptions, and utility functions for safe code execution.

- **`src/__init__.py`**: Clean package interface exposing the main classes and functions you'll need.

- **`examples/quickstart.py`**: A complete working example showing basic usage, security features, and error handling.

## ⚙️ Configuration

### Security Settings

```python
from src.utils import SecurityConfig

config = SecurityConfig(
    # Execution limits
    max_execution_time=10.0,        # Timeout in seconds
    max_memory_mb=128,              # Memory limit
    max_output_length=10000,        # Output character limit
    
    # Module access
    allowed_modules=[               # Whitelist approach
        'math', 'json', 'datetime',
        'collections', 'itertools'
    ],
    
    # System access
    disable_file_access=True,       # Block file operations
    disable_network=True,           # Block network calls
    disable_subprocess=True,        # Block system commands
    
    # Advanced
    enable_ast_validation=True,     # Parse and validate before execution
    log_execution=True              # Log all executed code
)
```

### Environment Variables

```bash
# Optional: Set default security level
export MONTY_SECURITY_LEVEL=strict  # strict|moderate|permissive

# Optional: Default timeout
export MONTY_TIMEOUT=30

# Optional: Enable debug logging
export MONTY_DEBUG=true
```

## 🔧 Troubleshooting

### Common Issues

**Import Error: "No module named 'src'"**
```bash
# Make sure you're in the project root directory
pwd  # Should end with /monty-starter-kit
python -c "import src"  # Should work without errors
```

**Security Error: "Module 'requests' not allowed"**
```python
# Add the module to your allowed list
config = SecurityConfig(allowed_modules=['requests'])
interpreter = MontyInterpreter(config=config)
```

**Timeout Error: "Execution exceeded time limit"**
```python
# Increase the timeout
config = SecurityConfig(max_execution_time=60.0)  # 60 seconds
```

**Memory Error: "Execution exceeded memory limit"**
```python
# Increase memory limit or optimize your code
config = SecurityConfig(max_memory_mb=256)  # 256 MB
```

### Debug Mode

Enable verbose logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Now all Monty operations will be logged
interpreter = MontyInterpreter()
```

### Performance Tips

1. **Reuse interpreter instances** - Initialization has overhead
2. **Set appropriate timeouts** - Don't wait forever for bad code
3. **Limit memory early** - Prevent runaway processes
4. **Validate before execution** - Use AST validation for better errors

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🔗 Related Projects

- [pydantic/monty](https://github.com/pydantic/monty) - The inspiration for this toolkit
- [RestrictedPython](https://github.com/zopefoundation/RestrictedPython) - Another approach to safe Python execution

---

<div align="center">

## Ready to Build Something Real?

This starter kit gets you started, but **shipping requires more than code**.

**[The Agentic Advantage](https://www.skool.com/ai-elite-9507/about?ref=67521860944147018da6145e3db6e51c)** is where serious builders:

- Get **weekly implementation guides** (not theory)
- Access **proven templates** that actually work
- Connect with **builders who ship**, not talkers
- Learn the **money-making patterns** others miss

[![Join Now](https://img.shields.io/badge/JOIN-The%20Agentic%20Advantage-green?style=for-the-badge)](https://www.skool.com/ai-elite-9507/about?ref=67521860944147018da6145e3db6e51c)

**Stop collecting tools. Start building.**

</div>