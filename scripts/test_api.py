#!/usr/bin/env python3
"""
Test Script for Dstack JWT API Integration
"""

import sys
import os
import json
import time

# Add the scripts directory to the path
sys.path.insert(0, os.path.dirname(__file__))

from generate_jwt import DstackJWTGenerator


def test_dstack_connection():
    """Test connection to dstack Guest Agent"""
    print("🔌 Testing Dstack Connection")
    print("-" * 30)
    
    generator = DstackJWTGenerator()
    
    try:
        # Test basic key retrieval
        key_response = generator.get_dstack_key("test/connection", "connection-test")
        
        if key_response:
            print("✅ Successfully connected to dstack Guest Agent")
            print(f"   Key length: {len(key_response.get('key', ''))} hex characters")
            print(f"   Signature chain: {len(key_response.get('signature_chain', []))} entries")
            return True
        else:
            print("❌ Failed to connect to dstack Guest Agent")
            return False
    
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False


def test_jwt_generation():
    """Test JWT generation with various configurations"""
    print("\n🎫 Testing JWT Generation")
    print("-" * 30)
    
    generator = DstackJWTGenerator()
    
    # Test basic JWT generation
    print("\n📝 Test 1: Basic JWT")
    token = generator.create_jwt()
    
    if token:
        print(f"✅ Generated: {token[:50]}...")
        parts = token.split('.')
        if len(parts) == 3:
            print("   ✓ Token has correct structure (header.payload.signature)")
        else:
            print("   ❌ Invalid token structure")
    else:
        print("❌ Failed to generate token")
    
    return token is not None


def main():
    """Run all tests"""
    print("🧪 Dstack JWT API Test Suite")
    print("=" * 50)
    
    # Check environment
    socket_path = os.getenv('DSTACK_SOCKET_PATH', '/var/run/dstack.sock')
    print(f"Using dstack socket: {socket_path}")
    
    if not os.path.exists(socket_path):
        print(f"⚠️  Warning: Socket not found at {socket_path}")
        print("Make sure dstack Guest Agent is running")
    
    # Run tests
    try:
        connection_ok = test_dstack_connection()
        generation_ok = test_jwt_generation()
        
        if connection_ok and generation_ok:
            print("\n🎉 All tests passed! Your dstack JWT setup is working correctly.")
            return 0
        else:
            print("\n⚠️  Some tests failed. Check the details above.")
            return 1
    
    except KeyboardInterrupt:
        print("\n\n⏹️  Tests interrupted by user")
        return 130
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
