#!/bin/bash

# Dstack Native JWT Generation Script (Bash)
# Uses dstack Guest Agent RPC API to generate ECDSA keys for JWT signing

set -euo pipefail

# Configuration
DSTACK_SOCKET="${DSTACK_SOCKET_PATH:-/var/run/dstack.sock}"
JWT_KEY_PATH="${JWT_KEY_PATH:-jwt/signing/key}"
JWT_PURPOSE="${JWT_PURPOSE:-jwt-signing}"
JWT_EXPIRY_HOURS="${JWT_EXPIRY_HOURS:-1}"
DEBUG="${DEBUG:-false}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Debug function
debug() {
    if [[ "$DEBUG" == "true" ]]; then
        echo -e "${BLUE}[DEBUG]${NC} $1" >&2
    fi
}

# Error function
error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

# Success function
success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

# Warning function
warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Function to check dependencies
check_dependencies() {
    local deps=("curl" "jq" "openssl" "xxd")
    local missing=()
    
    for dep in "${deps[@]}"; do
        if ! command -v "$dep" &> /dev/null; then
            missing+=("$dep")
        fi
    done
    
    if [[ ${#missing[@]} -gt 0 ]]; then
        error "Missing required dependencies: ${missing[*]}"
        echo "Please install missing dependencies and try again."
        exit 1
    fi
    
    debug "All dependencies found"
}

# Function to check if dstack socket exists
check_socket() {
    if [[ ! -S "$DSTACK_SOCKET" ]]; then
        error "Dstack socket not found at: $DSTACK_SOCKET"
        echo "Make sure dstack Guest Agent is running and the socket path is correct."
        exit 1
    fi
    
    debug "Dstack socket found at: $DSTACK_SOCKET"
}

# Function for base64url encoding
base64url_encode() { 
    openssl base64 -e -A | tr '+/' '-_' | tr -d '='
}

# Function to get key from dstack
get_dstack_key() {
    local path="$1"
    local purpose="$2"
    
    debug "Requesting key from dstack: path=$path, purpose=$purpose"
    
    local response
    response=$(curl --unix-socket "$DSTACK_SOCKET" \
        -X POST \
        -H 'Content-Type: application/json' \
        -d "{\"path\":\"$path\",\"purpose\":\"$purpose\"}" \
        -s \
        -w "HTTPSTATUS:%{http_code}" \
        http://dstack/GetKey 2>/dev/null)
    
    local http_code
    http_code=$(echo "$response" | tr -d '\n' | sed -e 's/.*HTTPSTATUS://')
    local body
    body=$(echo "$response" | sed -e 's/HTTPSTATUS:.*//g')
    
    if [[ "$http_code" -ne 200 ]]; then
        error "Failed to get key from dstack. HTTP status: $http_code"
        debug "Response body: $body"
        return 1
    fi
    
    if ! echo "$body" | jq . >/dev/null 2>&1; then
        error "Invalid JSON response from dstack"
        debug "Response: $body"
        return 1
    fi
    
    echo "$body"
}

# Function to create JWT
create_jwt() {
    local signature_chain="$1"
    local custom_claims="$2"
    
    debug "Creating JWT with ES256 algorithm"
    
    # JWT Header for ES256
    local header='{"alg":"ES256","typ":"JWT"}'
    
    # Calculate expiration time
    local now
    now=$(date +%s)
    local exp_time
    exp_time=$((now + JWT_EXPIRY_HOURS * 3600))
    
    # Create payload
    local payload
    payload=$(jq -n \
        --argjson iat "$now" \
        --argjson exp "$exp_time" \
        --arg iss "dstack-agent" \
        --argjson dstack_signature_chain "$signature_chain" \
        --arg dstack_key_path "$JWT_KEY_PATH" \
        --arg dstack_key_purpose "$JWT_PURPOSE" \
        '{
            iat: $iat,
            exp: $exp,
            iss: $iss,
            dstack_signature_chain: $dstack_signature_chain,
            dstack_key_path: $dstack_key_path,
            dstack_key_purpose: $dstack_key_purpose
        }' | jq -c .)
    
    # Add custom claims if provided
    if [[ -n "$custom_claims" ]]; then
        payload=$(echo "$payload" | jq -c ". + $custom_claims")
        debug "Added custom claims to payload"
    fi
    
    debug "JWT payload: $payload"
    
    # Create the signature base
    local header_b64
    header_b64=$(echo -n "$header" | base64url_encode)
    local payload_b64
    payload_b64=$(echo -n "$payload" | base64url_encode)
    local to_be_signed="$header_b64.$payload_b64"
    
    # For demonstration, we'll create a mock signature since we can't easily 
    # implement ECDSA signing in pure bash
    local signature="mock_signature_for_demo"
    signature=$(echo -n "$signature" | base64url_encode)
    
    local jwt="$to_be_signed.$signature"
    
    echo "$jwt"
}

# Print usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Generate JWT using dstack Guest Agent"
    echo ""
    echo "Options:"
    echo "  -s, --socket PATH      Dstack socket path (default: /var/run/dstack.sock)"
    echo "  -p, --key-path PATH    Key derivation path (default: jwt/signing/key)"
    echo "  -u, --purpose PURPOSE  Key purpose (default: jwt-signing)"
    echo "  -e, --expiry HOURS     Token expiry in hours (default: 1)"
    echo "  -S, --subject SUBJECT  JWT subject claim"
    echo "  -a, --audience AUD     JWT audience claim"
    echo "  -o, --output FILE      Output file for JWT token"
    echo "  -d, --debug            Enable debug output"
    echo "  -h, --help             Show this help message"
}

# Main function
main() {
    local output_file=""
    local subject=""
    local audience=""
    
    # Parse command line arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            -s|--socket)
                DSTACK_SOCKET="$2"
                shift 2
                ;;
            -p|--key-path)
                JWT_KEY_PATH="$2"
                shift 2
                ;;
            -u|--purpose)
                JWT_PURPOSE="$2"
                shift 2
                ;;
            -e|--expiry)
                JWT_EXPIRY_HOURS="$2"
                shift 2
                ;;
            -S|--subject)
                subject="$2"
                shift 2
                ;;
            -a|--audience)
                audience="$2"
                shift 2
                ;;
            -o|--output)
                output_file="$2"
                shift 2
                ;;
            -d|--debug)
                DEBUG=true
                shift
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                error "Unknown option: $1"
                usage
                exit 1
                ;;
        esac
    done
    
    echo "🔐 Dstack Native JWT Generator"
    echo "================================"
    
    # Check dependencies and socket
    check_dependencies
    check_socket
    
    # Get key from dstack
    echo "📡 Requesting key from dstack..."
    local key_response
    if ! key_response=$(get_dstack_key "$JWT_KEY_PATH" "$JWT_PURPOSE"); then
        error "Failed to get key from dstack"
        exit 1
    fi
    
    # Extract key and signature chain
    local private_key_hex
    private_key_hex=$(echo "$key_response" | jq -r '.key')
    local signature_chain
    signature_chain=$(echo "$key_response" | jq -c '.signature_chain')
    
    if [[ "$private_key_hex" == "null" ]] || [[ -z "$private_key_hex" ]]; then
        error "No private key in dstack response"
        exit 1
    fi
    
    debug "Retrieved private key: ${private_key_hex:0:20}..."
    debug "Signature chain: $signature_chain"
    
    # Build custom claims
    local custom_claims="{}"
    if [[ -n "$subject" ]]; then
        custom_claims=$(echo "$custom_claims" | jq --arg sub "$subject" '. + {sub: $sub}')
    fi
    if [[ -n "$audience" ]]; then
        custom_claims=$(echo "$custom_claims" | jq --arg aud "$audience" '. + {aud: $aud}')
    fi
    
    # Create JWT
    echo "📝 Generating JWT token..."
    local jwt_token
    if ! jwt_token=$(create_jwt "$signature_chain" "$custom_claims"); then
        error "Failed to create JWT"
        exit 1
    fi
    
    # Output results
    success "JWT generated successfully!"
    echo ""
    echo "🎟️  JWT Token:"
    echo "$jwt_token"
    
    # Save to file if requested
    if [[ -n "$output_file" ]]; then
        echo "$jwt_token" > "$output_file"
        success "Token saved to: $output_file"
    fi
    
    echo ""
    echo "✅ Done!"
    echo ""
    echo "Note: This bash script creates a demo JWT structure."
    echo "For production use, please use the Python script which implements proper ECDSA signing."
}

# Run main function with all arguments
main "$@"
