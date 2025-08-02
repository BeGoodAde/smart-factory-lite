# 📚 Development Notes

## Import Warnings Resolution

### Pylance Import Warnings
If you see import warnings like "Import 'pymodbus.client' could not be resolved" in VS Code, this is expected when the packages aren't installed in your current Python environment.

### Why These Warnings Appear
- Pylance (Python language server) checks imports before packages are installed
- The warnings will disappear once you install the required packages
- Our code uses try/except blocks for compatibility with different pymodbus versions

### How to Resolve
1. **Install dependencies in a virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   
   pip install -r phase-1-plc/requirements.txt
   pip install -r phase-2-edge/requirements.txt
   pip install -r phase-3-mcp/requirements.txt
   ```

2. **Configure VS Code to use your virtual environment:**
   - Press `Ctrl+Shift+P` (Windows) or `Cmd+Shift+P` (Mac)
   - Type "Python: Select Interpreter"
   - Choose the interpreter from your `venv` folder

### PyModbus Version Compatibility
Our code is designed to work with both:
- **PyModbus 2.x** (older, stable version)
- **PyModbus 3.x** (newer version with different import paths)

The try/except import blocks automatically handle version differences:
```python
try:
    # Try newer pymodbus version (3.x+)
    from pymodbus.client import ModbusTcpClient
except ImportError:
    # Fallback to older pymodbus version (2.x)
    from pymodbus.client.tcp import ModbusTcpClient
```

### VS Code Python Extension Setup
1. Install the Python extension by Microsoft
2. Install Pylance (usually bundled with Python extension)
3. Configure your workspace to use the virtual environment
4. Reload VS Code after installing packages

### Testing Without Warnings
Once packages are installed correctly, run our test script:
```bash
python test_setup.py
```

This will verify all imports work correctly and show you a clean status.

---

## 🔧 Development Environment Tips

### Recommended VS Code Extensions
- **Python** (ms-python.python) - Essential for Python development
- **Pylance** (ms-python.vscode-pylance) - Advanced Python language support
- **Python Docstring Generator** (njpwerner.autodocstring) - Auto-generate docstrings
- **Docker** (ms-azuretools.vscode-docker) - Container support
- **YAML** (redhat.vscode-yaml) - Configuration file support

### Git Best Practices
- Always work in feature branches for new development
- Use clear commit messages following our CONTRIBUTING.md guidelines
- Test your changes before committing
- Keep commits focused and atomic

### Testing Strategy
1. **Unit Tests**: Test individual components
2. **Integration Tests**: Test component interactions
3. **System Tests**: Test the full stack end-to-end
4. **Hardware Tests**: Test with real devices when available

---

*This file documents common development issues and their solutions. Update it as you encounter new scenarios during development.*
