# Contributing to Bootloader Firmware Automation

Thank you for your interest in contributing! This framework aims to provide professional-grade bootloader testing capabilities.

## Development Setup

```bash
# Clone the repository
git clone https://github.com/mustafa20192/bootloader-automation-framework.git
cd bootloader-automation-framework

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -e .

# Run tests
pytest tests/ -v
```

## Code Standards

- Python 3.8+ compatible
- Follow PEP 8 style guidelines
- Type hints where applicable
- Docstrings for all public functions/classes
- Unit tests for new features
- Keep test coverage above 95%

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Write tests for your changes
4. Ensure all tests pass
5. Update documentation as needed
6. Commit with clear messages
7. Push to your fork
8. Open a Pull Request

## Testing Guidelines

- Write unit tests for all new functionality
- Include edge cases and failure scenarios
- Use descriptive test names
- Aim for >95% code coverage

## Documentation

- Update README.md for user-facing changes
- Add docstrings to new modules/functions
- Update API docs if needed
- Include usage examples

## Questions?

Open an issue for:
- Bug reports
- Feature requests
- Documentation improvements
- General questions
