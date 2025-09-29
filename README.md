# Dstack Native JWT Generator

Generate JWT tokens using dstack's Guest Agent RPC API with ECDSA keys derived from dstack's application key infrastructure.

## Overview

This project replaces traditional OpenSSL RSA key generation with dstack's native `GetKey` endpoint, providing:

- **Attestation**: Cryptographic proof that JWTs are generated within a verified dstack environment
- **Key Management**: Deterministic key derivation from dstack application keys
- **Security**: Integration with dstack's TEE (Trusted Execution Environment) features
- **Reproducibility**: Consistent key generation across sessions

## Prerequisites

- dstack Guest Agent running with Unix socket at `/var/run/dstack.sock`
- Python 3.8+ (for Python scripts)
- curl and openssl (for bash scripts)
- Docker and Docker Compose (optional, for testing)

## Installation

```bash
# Install Python dependencies
pip install -r requirements.txt

# Make bash scripts executable
chmod +x scripts/*.sh
chmod +x setup.sh
```

## Quick Start

### Generate JWT with Python

```bash
python scripts/generate_jwt.py
```

### Generate JWT with Bash

```bash
./scripts/generate_jwt.sh
```

### Test API Integration

```bash
python scripts/test_api.py
```

## Configuration

Copy the example environment file and customize:

```bash
cp .env.example .env
```

## Usage Examples

### Basic JWT Generation

```python
from scripts.generate_jwt import DstackJWTGenerator

# Generate JWT with default settings
generator = DstackJWTGenerator()
token = generator.create_jwt()
print(f"JWT: {token}")
```

### Custom Claims

```python
custom_claims = {
    "sub": "user123",
    "aud": "my-api",
    "role": "admin",
    "permissions": ["read", "write"]
}

token = generator.create_jwt(payload_claims=custom_claims, expiry_hours=24)
```

### API Client Example

```python
from examples.api_client_example import DstackJWTClient

client = DstackJWTClient("https://api.example.com")
response = client.get("/protected-endpoint")
```

## Testing

Run the test suite:

```bash
python -m pytest tests/
```

Run manual tests:

```bash
# Test JWT generation
python examples/simple_usage.py

# Test API integration
python examples/api_client_example.py
```

## Using Make Commands

```bash
make setup          # Full setup
make test           # Run tests
make generate-jwt   # Generate a JWT
make run-examples   # Run all examples
make docker         # Start Docker environment
make clean          # Clean up
```

## Docker Compose Setup

For testing with a containerized environment:

```bash
docker-compose up -d
```

## Security Considerations

1. **Socket Security**: Ensure `/var/run/dstack.sock` has proper permissions
2. **Key Rotation**: Use different `path` values for key rotation
3. **Token Expiration**: Set appropriate expiration times for your use case
4. **Signature Verification**: Always verify JWT signatures on the receiving end

## Troubleshooting

### Common Issues

1. **Socket Connection Error**
   ```
   curl: (7) Couldn't connect to server
   ```
   - Ensure dstack Guest Agent is running
   - Check socket permissions: `ls -la /var/run/dstack.sock`

2. **Invalid Key Format**
   ```
   Error converting hex key
   ```
   - Verify dstack is returning valid hex-encoded keys
   - Check that the key length is correct (64 hex chars for secp256k1)

### Debug Mode

Enable debug logging:

```bash
export DEBUG=1
python scripts/generate_jwt.py
```

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes and add tests
4. Run tests: `python -m pytest`
5. Submit a pull request

## License

MIT License

## Support

- 📖 Documentation: [docs/API_USAGE.md](docs/API_USAGE.md)
- 🧪 Run tests: `python scripts/test_api.py`
