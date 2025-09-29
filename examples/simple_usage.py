#!/usr/bin/env python3
"""
Simple Usage Example for Dstack JWT Generation
"""

import sys
import os

# Add the scripts directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from generate_jwt import DstackJWTGenerator


def basic_jwt_example():
    """Generate a basic JWT with default settings"""
    print("=== Basic JWT Generation ===")
    
    generator = DstackJWTGenerator()
    
    # Generate basic JWT
    token = generator.create_jwt()
    
    if token:
        print(f"✅ Generated JWT: {token[:50]}...")
        print(f"Full token length: {len(token)} characters")
        return token
    else:
        print("❌ Failed to generate JWT")
        return None


def custom_claims_example():
    """Generate JWT with custom claims"""
    print("\n=== JWT with Custom Claims ===")
    
    generator = DstackJWTGenerator()
    
    # Custom claims for your application
    custom_claims = {
        "sub": "user123",
        "aud": "my-api-service",
        "role": "admin",
        "permissions": ["read", "write", "delete"],
        "department": "engineering",
        "email": "user@example.com"
    }
    
    token = generator.create_jwt(
        payload_claims=custom_claims,
        expiry_hours=24  # Token valid for 24 hours
    )
    
    if token:
        print(f"✅ Generated JWT with custom claims: {token[:50]}...")
        return token
    else:
        print("❌ Failed to generate JWT with custom claims")
        return None


def main():
    """Run all examples"""
    print("🚀 Dstack JWT Generation Examples")
    print("=" * 50)
    
    try:
        # Run examples
        basic_jwt_example()
        custom_claims_example()
        
        print("\n🎉 All examples completed!")
        print("\nNext steps:")
        print("1. Save one of the generated JWTs for testing")
        print("2. Use the public key to verify JWTs in your application")
        print("3. Integrate JWT generation into your authentication flow")
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Examples interrupted by user")
    except Exception as e:
        print(f"\n❌ Error running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
