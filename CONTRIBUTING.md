# ProofGrid — Contributing Guide

## How to contribute

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Make your changes
4. Run the test suite (`pytest tests`)
5. Run the smoke test (`python smoke_test.py`)
6. Commit your changes (`git commit -m "feat: your feature"`)
7. Push to your fork (`git push origin feature/your-feature`)
8. Open a Pull Request

## Development setup

```bash
uv venv
uv pip install -e . --no-deps
cp .env.example .env
python -m proofgrid.cli db init
```

## Testing

```bash
PYTHONPATH=src .venv/Scripts/python.exe -m pytest tests -v
```

Run the smoke test for end-to-end verification:

```bash
PYTHONPATH=src .venv/Scripts/python.exe smoke_test.py
```

## Code style

- Follow PEP 8
- Use type hints
- Write docstrings for public functions
- Add tests for new features
- Never commit secrets or API keys

## Security

If you discover a security vulnerability, please do not open a public issue.
Contact the maintainer directly.
