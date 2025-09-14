#!/usr/bin/env python3

"""
Simple Token Server for LiveKit Demo

This server generates valid JWT tokens for LiveKit authentication.
In production, this should be integrated into your authentication system.
"""

import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import urllib.parse
import time
import base64
import hashlib
import hmac
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class TokenHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        """Handle GET requests for token generation."""
        if self.path.startswith('/token'):
            self.handle_token_request()
        else:
            self.send_error(404)
    
    def do_POST(self):
        """Handle POST requests for token generation."""
        if self.path == '/token':
            self.handle_token_request()
        else:
            self.send_error(404)
    
    def handle_token_request(self):
        """Generate and return a LiveKit token."""
        try:
            # Parse query parameters for GET requests
            if self.command == 'GET':
                parsed_url = urllib.parse.urlparse(self.path)
                params = urllib.parse.parse_qs(parsed_url.query)
                room_name = params.get('room', ['demo-room'])[0]
                identity = params.get('identity', [f'user_{os.urandom(4).hex()}'])[0]
            else:
                # Parse JSON body for POST requests
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))
                room_name = data.get('room', 'demo-room')
                identity = data.get('identity', f'user_{os.urandom(4).hex()}')
            
            # Get configuration
            api_key = os.getenv('LIVEKIT_API_KEY', 'devkey')
            api_secret = os.getenv('LIVEKIT_API_SECRET', 'secret')
            
            # Generate JWT token manually
            token = self.create_jwt_token(api_key, api_secret, room_name, identity)
            
            # Return token
            response = {
                'token': token,
                'room': room_name,
                'identity': identity,
                'url': os.getenv('LIVEKIT_URL', 'ws://localhost:7880')
            }
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')  # Allow CORS for demo
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            
            self.wfile.write(json.dumps(response).encode('utf-8'))
            
            print(f"Generated token for user '{identity}' in room '{room_name}'")
            
        except Exception as e:
            print(f"Error generating token: {e}")
            self.send_error(500, f"Token generation failed: {str(e)}")
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def log_message(self, format, *args):
        """Override to reduce verbose logging."""
        pass
    
    def create_jwt_token(self, api_key, api_secret, room_name, identity):
        """Create a JWT token manually since livekit.api might not be available."""
        # JWT Header
        header = {
            "alg": "HS256",
            "typ": "JWT"
        }
        
        # JWT Payload
        now = int(time.time())
        payload = {
            "iss": api_key,
            "sub": identity,
            "iat": now,
            "exp": now + (6 * 60 * 60),  # 6 hours
            "video": {
                "room": room_name,
                "roomJoin": True
            }
        }
        
        # Encode header and payload
        header_encoded = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip('=')
        payload_encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')
        
        # Create signature
        message = f"{header_encoded}.{payload_encoded}"
        signature = hmac.new(
            api_secret.encode(),
            message.encode(),
            hashlib.sha256
        ).digest()
        signature_encoded = base64.urlsafe_b64encode(signature).decode().rstrip('=')
        
        # Complete JWT
        return f"{header_encoded}.{payload_encoded}.{signature_encoded}"

def main():
    """Start the token server."""
    port = 8080
    server = HTTPServer(('localhost', port), TokenHandler)
    print(f"🔑 Token server started on http://localhost:{port}")
    print(f"📝 Token endpoint: http://localhost:{port}/token")
    print("🌐 Ready to generate tokens for LiveKit demo clients")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Token server stopped")
        server.shutdown()

if __name__ == '__main__':
    main()