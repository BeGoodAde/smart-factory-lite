# Contributing to Smart Factory Lite

First off, thank you for considering contributing to Smart Factory Lite! It's people like you that make this project a great learning resource for the IoT and industrial automation community.

##  How to Contribute

### Reporting Bugs

Before creating bug reports, please check the existing issues as you might find out that you don't need to create one. When you are creating a bug report, please include as many details as possible:

* **Use a clear and descriptive title**
* **Describe the exact steps to reproduce the problem**
* **Provide specific examples to demonstrate the steps**
* **Describe the behavior you observed after following the steps**
* **Explain which behavior you expected to see instead and why**
* **Include screenshots and animated GIFs if possible**

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, please include:

* **Use a clear and descriptive title**
* **Provide a step-by-step description of the suggested enhancement**
* **Provide specific examples to demonstrate the steps**
* **Describe the current behavior and explain which behavior you expected to see instead**
* **Explain why this enhancement would be useful**

### Pull Requests

1. Fork the repo and create your branch from `main`
2. If you've added code that should be tested, add tests
3. If you've changed APIs, update the documentation
4. Ensure the test suite passes
5. Make sure your code lints
6. Issue that pull request!

##  Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/BeGoodAde/smart-factory-lite.git
   cd smart-factory-lite
   ```

2. **Set up Python environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   # source venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies**
   ```bash
   pip install -r phase-1-plc/requirements.txt
   pip install -r phase-2-edge/requirements.txt
   pip install -r phase-3-mcp/requirements.txt
   ```

4. **Run tests**
   ```bash
   python test_setup.py
   ```

##  Code Style

* Follow PEP 8 for Python code
* Use meaningful variable and function names
* Add docstrings to all public functions and classes
* Keep functions focused and small
* Use type hints where appropriate

##  Commit Message Guidelines

* Use the present tense ("Add feature" not "Added feature")
* Use the imperative mood ("Move cursor to..." not "Moves cursor to...")
* Limit the first line to 72 characters or less
* Reference issues and pull requests liberally after the first line

Examples:
```
Add BLE sensor integration for Phase 6
Fix MQTT reconnection logic in edge gateway
Update documentation for Azure IoT Hub setup
```

##  Areas for Contribution

### Beginner-Friendly
- Documentation improvements
- Example configurations
- Tutorial enhancements
- Bug fixes in existing code

### Intermediate
- New sensor integrations
- Additional IoT protocols
- Enhanced error handling
- Performance optimizations

### Advanced
- Cloud platform integrations
- Security enhancements
- Machine learning features
- Scalability improvements

##  Specific Contribution Ideas

### Phase Extensions
- **Phase 4**: Complete cloud integration examples
- **Phase 5**: ESP32 firmware with more sensors
- **Phase 6**: Additional wireless protocols (LoRaWAN, NB-IoT)
- **Phase 7**: Kubernetes deployment examples

### New Features
- Web-based configuration interface
- Mobile app for monitoring
- Machine learning for predictive maintenance
- Blockchain for data integrity
- Advanced visualization dashboards

### Platform Support
- Raspberry Pi specific optimizations
- Windows IoT Core integration
- Azure IoT Edge modules
- AWS IoT Greengrass components

##  Testing

Before submitting a pull request, make sure:

1. All existing tests pass
2. New features include appropriate tests
3. Code coverage doesn't decrease significantly
4. Integration tests work with real hardware (if applicable)

##  Documentation

* Update README.md if you change functionality
* Add or update phase documentation in `docs/`
* Include code comments for complex logic
* Update API documentation for new endpoints

##  Recognition

Contributors will be recognized in:
* README.md contributors section
* Release notes for significant contributions
* Special thanks for major features or improvements

##  Getting Help

* Create an issue for bugs or questions
* Join discussions in existing issues
* Check out the documentation in `docs/`
* Review the project overview in `PROJECT_OVERVIEW.md`

##  License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for helping make Smart Factory Lite better! 🙏
