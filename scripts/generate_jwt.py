#!/usr/bin/env python3
"""
Dstack Native JWT Generation Script

Generate JWT tokens using ECDSA keys derived from dstack Guest Agent RPC API.
"""

import os
import sys
import json
import time
import argparse
from typing import Dict, Optional, Any

import requests

# Compatibility fix for requests-unixsocket with requests 2.31.0
# Monkey patch to remove 'chunked' parameter
import requests_unixsocket
_original_request = requests_unixsocket.Session.request

def _patched_request(self, *args, **kwargs):
    kwargs.pop('chunked', None)
    return _original_request(self, *args, **kwargs)

requests_unixsocket.Session.request = _patched_request

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.backends import default_backend


class DstackJWTGenerator:
    """JWT generator using dstack Guest Agent API"""
    
    def __init__(self, socket_path: str = "/var/run/dstack.sock"):
        self.socket_path = socket_path
        self.session = requests_unixsocket.Session()
        self.debug = os.getenv('DEBUG', '').lower() in ('1', 'true', 'yes')
    
    def _debug_print(self, message: str):
        """Print debug message if debug mode is enabled"""
        if self.debug:
            print(f"[DEBUG] {message}")
    
    def get_dstack_key(self, path: str = "jwt/signing/key", purpose: str = "jwt-signing") -> Optional[Dict[str, Any]]:
        """
        Get ECDSA key from dstack Guest Agent
        
        Args:
            path: Key derivation path
            purpose: Key purpose identifier
            
        Returns:
            Dict containing key and signature chain, or None on error
        """
        payload = {
            "path": path,
            "purpose": purpose
        }
        
        # Convert socket path to URL format
        socket_url = f'http+unix://{self.socket_path.replace("/", "%2F")}/GetKey'
        
        try:
            self._debug_print(f"Requesting key from dstack: path={path}, purpose={purpose}")
            response = self.session.post(
                socket_url,
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            self._debug_print(f"Received key response: {len(result.get('key', ''))} hex chars")
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"Error calling dstack API: {e}")
            if self.debug:
                print(f"Socket path: {self.socket_path}")
                print(f"Socket URL: {socket_url}")
            return None
        except json.JSONDecodeError as e:
            print(f"Error parsing dstack response: {e}")
            return None
    
    def hex_to_private_key(self, hex_key: str) -> Optional[ec.EllipticCurvePrivateKey]:
        """
        Convert hex-encoded private key to cryptography PrivateKey object
        
        Args:
            hex_key: Hex-encoded private key string
            
        Returns:
            ECDSA private key object, or None on error
        """
        try:
            # Validate hex key length (should be 64 hex chars for secp256k1)
            if len(hex_key) != 64:
                print(f"Warning: Expected 64 hex chars, got {len(hex_key)}")
            
            # Convert hex to bytes
            key_bytes = bytes.fromhex(hex_key)
            self._debug_print(f"Converted hex key to {len(key_bytes)} bytes")
            
            # Create ECDSA private key (secp256k1 curve as mentioned in dstack docs)
            private_key = ec.derive_private_key(
                int.from_bytes(key_bytes, 'big'), 
                ec.SECP256K1(), 
                default_backend()
            )
            
            self._debug_print("Successfully created ECDSA private key")
            return private_key
            
        except ValueError as e:
            print(f"Error converting hex key: Invalid hex string - {e}")
            return None
        except Exception as e:
            print(f"Error converting hex key: {e}")
            return None
    
    def create_jwt(self, 
                   payload_claims: Optional[Dict[str, Any]] = None, 
                   expiry_hours: int = 1,
                   key_path: str = "jwt/signing/key",
                   key_purpose: str = "jwt-signing") -> Optional[str]:
        """
        Create JWT using dstack-derived ECDSA key
        
        Args:
            payload_claims: Custom claims to include in JWT payload
            expiry_hours: Token expiration time in hours
            key_path: Key derivation path
            key_purpose: Key purpose identifier
            
        Returns:
            Base64-encoded JWT token, or None on error
        """
        # Get key from dstack
        key_response = self.get_dstack_key(key_path, key_purpose)
        if not key_response:
            print("Failed to get key from dstack")
            return None
        
        private_key_hex = key_response.get('key')
        signature_chain = key_response.get('signature_chain', [])
        
        if not private_key_hex:
            print("No private key in dstack response")
            return None
        
        self._debug_print(f"Retrieved private key: {private_key_hex[:20]}...")
        self._debug_print(f"Signature chain length: {len(signature_chain)}")
        
        # Convert hex key to private key object
        private_key = self.hex_to_private_key(private_key_hex)
        if not private_key:
            return None
        
        # Get public key for verification
        public_key = private_key.public_key()
        
        if self.debug:
            public_pem = public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
            self._debug_print(f"Public key PEM:\n{public_pem.decode()}")
        
        # Create JWT payload
        now = int(time.time())
        payload = {
            "iat": now,
            "exp": now + (expiry_hours * 3600),
            "iss": "dstack-agent",
            "dstack_signature_chain": signature_chain,
            "dstack_key_path": key_path,
            "dstack_key_purpose": key_purpose
        }
        
        # Add custom claims if provided
        if payload_claims:
            payload.update(payload_claims)
            self._debug_print(f"Added custom claims: {list(payload_claims.keys())}")
        
        try:
            # Create JWT using ES256 algorithm (ECDSA + SHA256)
            token = jwt.encode(payload, private_key, algorithm="ES256")
            
            self._debug_print("JWT created successfully")
            
            # Verify the token
            try:
                decoded = jwt.decode(token, public_key, algorithms=["ES256"])
                self._debug_print("✓ JWT signature verification successful")
                if self.debug:
                    print(f"Decoded payload: {json.dumps(decoded, indent=2)}")
            except jwt.InvalidTokenError as e:
                print(f"✗ JWT verification failed: {e}")
                return None
            
            return token
            
        except Exception as e:
            print(f"Error creating JWT: {e}")
            return None
    
    def get_public_key_pem(self, key_path: str = "jwt/signing/key", key_purpose: str = "jwt-signing") -> Optional[str]:
        """
        Get the public key in PEM format for the given key path
        
        Args:
            key_path: Key derivation path
            key_purpose: Key purpose identifier
            
        Returns:
            PEM-encoded public key string, or None on error
        """
        key_response = self.get_dstack_key(key_path, key_purpose)
        if not key_response:
            return None
        
        private_key_hex = key_response.get('key')
        if not private_key_hex:
            return None
        
        private_key = self.hex_to_private_key(private_key_hex)
        if not private_key:
            return None
        
        public_key = private_key.public_key()
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        return public_pem.decode()


def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(description="Generate JWT using dstack Guest Agent")
    parser.add_argument("--socket", default="/var/run/dstack.sock", 
                       help="Path to dstack socket (default: /var/run/dstack.sock)")
    parser.add_argument("--key-path", default="jwt/signing/key",
                       help="Key derivation path (default: jwt/signing/key)")
    parser.add_argument("--purpose", default="jwt-signing",
                       help="Key purpose (default: jwt-signing)")
    parser.add_argument("--expiry", type=int, default=1,
                       help="Token expiry in hours (default: 1)")
    parser.add_argument("--subject", help="JWT subject claim")
    parser.add_argument("--audience", help="JWT audience claim")
    parser.add_argument("--output", help="Output file for JWT token")
    parser.add_argument("--public-key", action="store_true",
                       help="Also output the public key in PEM format")
    parser.add_argument("--debug", action="store_true",
                       help="Enable debug output")
    
    args = parser.parse_args()
    
    # Set debug mode
    if args.debug:
        os.environ['DEBUG'] = '1'
    
    # Create generator
    generator = DstackJWTGenerator(args.socket)
    
    # Build custom claims
    custom_claims = {}
    if args.subject:
        custom_claims["sub"] = args.subject
    if args.audience:
        custom_claims["aud"] = args.audience
    
    # Generate JWT
    print("Generating dstack native JWT...")
    token = generator.create_jwt(
        payload_claims=custom_claims if custom_claims else None,
        expiry_hours=args.expiry,
        key_path=args.key_path,
        key_purpose=args.purpose
    )
    
    if token:
        print(f"✅ JWT generated successfully!")
        print(f"Token: {token}")
        
        # Save to file if requested
        if args.output:
            with open(args.output, 'w') as f:
                f.write(token)
            print(f"Token saved to: {args.output}")
        
        # Output public key if requested
        if args.public_key:
            public_pem = generator.get_public_key_pem(args.key_path, args.purpose)
            if public_pem:
                print(f"\nPublic Key (PEM):\n{public_pem}")
                
                if args.output:
                    pub_file = args.output + ".pub"
                    with open(pub_file, 'w') as f:
                        f.write(public_pem)
                    print(f"Public key saved to: {pub_file}")
        
        return 0
    else:
        print("❌ Failed to generate JWT")
        return 1


if __name__ == "__main__":
    sys.exit(main())
