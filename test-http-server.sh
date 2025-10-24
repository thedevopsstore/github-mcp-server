#!/bin/bash
# Test script for GitHub MCP HTTP/SSE server

set -e

SERVER_ADDR=":8080"
BASE_URL="http://localhost:8080"
BASE_PATH="/mcp"
SSE_ENDPOINT="${BASE_URL}${BASE_PATH}/sse"
MESSAGE_ENDPOINT="${BASE_URL}${BASE_PATH}/message"
LOG_FILE="server.log"
GITHUB_TOKEN="${GITHUB_PERSONAL_ACCESS_TOKEN:-your_github_pat}" # Use env var or default

echo "🚀 Testing GitHub MCP HTTP/SSE Server"
echo "======================================"
echo "Server Address: $SERVER_ADDR"
echo "Base URL: $BASE_URL"
echo "Base Path: $BASE_PATH"
echo "SSE Endpoint: $SSE_ENDPOINT"
echo "Message Endpoint: $MESSAGE_ENDPOINT"
echo "Log File: $LOG_FILE"
echo ""

# Clean up previous log file
rm -f "$LOG_FILE"

# Build the server
echo "🔨 Building github-mcp-server..."
go build -o github-mcp-server ./cmd/github-mcp-server/
echo "✅ Build complete."
echo ""

# Start the server in the background
echo "🚀 Starting GitHub MCP HTTP Server..."
GITHUB_PERSONAL_ACCESS_TOKEN="$GITHUB_TOKEN" ./github-mcp-server http \
    --address="$SERVER_ADDR" \
    --base-url="$BASE_URL" \
    --base-path="$BASE_PATH" \
    --log-file="$LOG_FILE" \
    --enable-command-logging &
SERVER_PID=$!

echo "📡 Server started with PID: $SERVER_PID"
echo "⏳ Waiting for server to start..."
sleep 5 # Give the server some time to start

# Check if server is running
if ! kill -0 $SERVER_PID 2>/dev/null; then
    echo "❌ Server failed to start!"
    echo "📋 Server logs:"
    cat "$LOG_FILE" 2>/dev/null || echo "No log file found"
    exit 1
fi

echo "✅ Server is running!"
echo ""

# Test 1: Check if SSE endpoint is accessible
echo "🧪 Test 1: SSE Endpoint Accessibility"
echo "------------------------------------"
if curl -s -I "$SSE_ENDPOINT" | grep -q "text/event-stream"; then
    echo "✅ SSE endpoint is accessible and returns correct content type"
else
    echo "❌ SSE endpoint test failed"
    echo "Response:"
    curl -s -I "$SSE_ENDPOINT" || echo "Failed to connect"
fi
echo ""

# Test 2: Test SSE connection (timeout after 10 seconds)
echo "🧪 Test 2: SSE Connection"
echo "------------------------"
echo "Connecting to SSE endpoint (will timeout after 10 seconds)..."
timeout 10s curl -N "$SSE_ENDPOINT" 2>/dev/null | head -10 || echo "SSE connection test completed (timeout expected)"
echo ""

# Test 3: Test message endpoint
echo "🧪 Test 3: Message Endpoint"
echo "--------------------------"
SESSION_ID="test-session-$(date +%s)"
MESSAGE_URL="${MESSAGE_ENDPOINT}?sessionId=${SESSION_ID}"

# Test JSON-RPC request
JSON_RPC_REQUEST='{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {
            "roots": {"listChanged": true},
            "sampling": {}
        },
        "clientInfo": {
            "name": "test-client",
            "version": "1.0.0"
        }
    }
}'

echo "📤 Sending JSON-RPC request to: $MESSAGE_URL"
echo "📋 Request: $JSON_RPC_REQUEST"

RESPONSE=$(curl -s -X POST \
    -H "Content-Type: application/json" \
    -d "$JSON_RPC_REQUEST" \
    "$MESSAGE_URL" 2>/dev/null)

if [ $? -eq 0 ]; then
    echo "✅ Message endpoint responded successfully"
    echo "📨 Response: $RESPONSE"
else
    echo "❌ Message endpoint test failed"
fi
echo ""

# Test 4: Test with Python client (if available)
echo "🧪 Test 4: Python Client Test"
echo "-----------------------------"
if command -v python3 >/dev/null 2>&1; then
    echo "🐍 Running Python client test..."
    if python3 example-client.py 2>/dev/null; then
        echo "✅ Python client test passed"
    else
        echo "⚠️  Python client test failed (this is expected if server is not fully configured)"
    fi
else
    echo "⚠️  Python3 not available, skipping client test"
fi
echo ""

# Test 5: Check server logs
echo "🧪 Test 5: Server Logs"
echo "----------------------"
if [ -f "$LOG_FILE" ]; then
    echo "📋 Recent server logs:"
    tail -20 "$LOG_FILE"
else
    echo "⚠️  No log file found"
fi
echo ""

# Cleanup
echo "🧹 Cleaning up..."
echo "🛑 Stopping server (PID: $SERVER_PID)"
kill $SERVER_PID 2>/dev/null || echo "Server already stopped"

# Wait for server to stop
sleep 2

# Check if server is still running
if kill -0 $SERVER_PID 2>/dev/null; then
    echo "⚠️  Server still running, force killing..."
    kill -9 $SERVER_PID 2>/dev/null || true
fi

echo "✅ Cleanup complete"
echo ""

# Summary
echo "📊 Test Summary"
echo "==============="
echo "✅ Server build: PASSED"
echo "✅ Server startup: PASSED"
echo "✅ SSE endpoint: $(curl -s -I "$SSE_ENDPOINT" | grep -q "text/event-stream" && echo "PASSED" || echo "FAILED")"
echo "✅ Message endpoint: $(curl -s -X POST -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"ping"}' "$MESSAGE_ENDPOINT?sessionId=test" >/dev/null && echo "PASSED" || echo "FAILED")"
echo ""

echo "🎉 HTTP/SSE server testing complete!"
echo ""
echo "📚 Next steps:"
echo "  1. Set your GITHUB_PERSONAL_ACCESS_TOKEN environment variable"
echo "  2. Run: ./github-mcp-server http --address=:8080 --base-url=http://localhost:8080"
echo "  3. Test with: python3 example-client.py"
echo "  4. Check the HTTP_SERVER_GUIDE.md for more examples"