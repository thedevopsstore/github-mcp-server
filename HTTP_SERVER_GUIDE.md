# GitHub MCP Server - HTTP/SSE Support

## 🎯 Overview

The GitHub MCP Server now supports **HTTP with Server-Sent Events (SSE)** in addition to the traditional stdio protocol. This enables real-time communication over HTTP, making it perfect for web applications, microservices, and cloud deployments.

## 🚀 Quick Start

### 1. Build the Server

```bash
cd github-mcp-server
go build -o github-mcp-server ./cmd/github-mcp-server/
```

### 2. Set GitHub Token

```bash
export GITHUB_PERSONAL_ACCESS_TOKEN=your_github_token_here
```

### 3. Start HTTP Server

```bash
# Basic HTTP server
./github-mcp-server http --address=:8080 --base-url=http://localhost:8080

# With custom base path
./github-mcp-server http --address=:8080 --base-url=http://localhost:8080 --base-path=/api/mcp

# Read-only mode
./github-mcp-server http --read-only --address=:8080
```

## 📡 Endpoints

The HTTP server exposes two main endpoints:

### SSE Endpoint (Server-Sent Events)
- **URL**: `{base-url}{base-path}/sse`
- **Method**: GET
- **Purpose**: Establishes real-time connection for receiving events
- **Example**: `http://localhost:8080/mcp/sse`

### Message Endpoint (JSON-RPC)
- **URL**: `{base-url}{base-path}/message?sessionId={session-id}`
- **Method**: POST
- **Purpose**: Sends JSON-RPC requests to the server
- **Example**: `http://localhost:8080/mcp/message?sessionId=abc123`

## 🔧 Configuration Options

### Command Line Flags

| Flag | Default | Description |
|------|---------|-------------|
| `--address` | `:8080` | Address to listen on (e.g., `:8080`, `0.0.0.0:8080`) |
| `--base-url` | `""` | Base URL for the server (e.g., `http://localhost:8080`) |
| `--base-path` | `/mcp` | Base path for MCP endpoints |
| `--keep-alive` | `true` | Enable keep-alive ping messages |
| `--keep-alive-interval` | `30s` | Interval for keep-alive ping messages |

### Environment Variables

All stdio server environment variables are supported:

| Variable | Description |
|----------|-------------|
| `GITHUB_PERSONAL_ACCESS_TOKEN` | GitHub Personal Access Token (required) |
| `GITHUB_HOST` | GitHub hostname (default: github.com) |
| `GITHUB_TOOLSETS` | Comma-separated list of toolsets |
| `GITHUB_DYNAMIC_TOOLSETS` | Enable dynamic toolsets |
| `GITHUB_READ_ONLY` | Restrict to read-only operations |
| `GITHUB_LOG_FILE` | Path to log file |
| `GITHUB_ENABLE_COMMAND_LOGGING` | Enable command logging |
| `GITHUB_EXPORT_TRANSLATIONS` | Export translations to JSON |
| `GITHUB_CONTENT_WINDOW_SIZE` | Content window size |

## 🔄 Communication Flow

### 1. Establish SSE Connection

```bash
curl -N "http://localhost:8080/mcp/sse"
```

**Response Headers:**
```
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive
Access-Control-Allow-Origin: *
```

**Initial Event:**
```
event: endpoint
data: http://localhost:8080/mcp/message?sessionId=abc123
```

### 2. Send JSON-RPC Requests

```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{"roots":{"listChanged":true},"sampling":{}},"clientInfo":{"name":"test-client","version":"1.0.0"}}}' \
  "http://localhost:8080/mcp/message?sessionId=abc123"
```

**Response:**
- HTTP 202 Accepted (immediate)
- Actual response sent via SSE

### 3. Receive Responses via SSE

```
event: message
data: {"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2024-11-05","capabilities":{"roots":{"listChanged":true},"sampling":{}},"serverInfo":{"name":"github-mcp-server","version":"0.19.1"}}}
```

## 🐳 Docker Deployment

### Dockerfile

```dockerfile
FROM golang:1.23-alpine AS builder

WORKDIR /app
COPY . .
RUN go build -o github-mcp-server ./cmd/github-mcp-server/

FROM alpine:latest
RUN apk --no-cache add ca-certificates
WORKDIR /root/

COPY --from=builder /app/github-mcp-server .

EXPOSE 8080

CMD ["./github-mcp-server", "http", "--address=:8080", "--base-url=http://localhost:8080"]
```

### Docker Compose

```yaml
version: '3.8'
services:
  github-mcp-server:
    build: .
    ports:
      - "8080:8080"
    environment:
      - GITHUB_PERSONAL_ACCESS_TOKEN=${GITHUB_TOKEN}
      - GITHUB_READ_ONLY=true
    command: ["./github-mcp-server", "http", "--address=:8080", "--base-url=http://localhost:8080"]
```

## ☸️ Kubernetes Deployment

### Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: github-mcp-server
spec:
  replicas: 3
  selector:
    matchLabels:
      app: github-mcp-server
  template:
    metadata:
      labels:
        app: github-mcp-server
    spec:
      containers:
      - name: github-mcp-server
        image: github-mcp-server:latest
        ports:
        - containerPort: 8080
        env:
        - name: GITHUB_PERSONAL_ACCESS_TOKEN
          valueFrom:
            secretKeyRef:
              name: github-secrets
              key: token
        command: ["./github-mcp-server", "http", "--address=:8080"]
```

### Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: github-mcp-server
spec:
  selector:
    app: github-mcp-server
  ports:
  - port: 8080
    targetPort: 8080
  type: LoadBalancer
```

## 🔒 Security Considerations

### 1. Authentication
- The server uses GitHub Personal Access Tokens for API authentication
- Consider using GitHub Apps for production deployments
- Implement additional authentication layers if needed

### 2. Network Security
- Use HTTPS in production (`--base-url=https://your-domain.com`)
- Configure proper CORS policies
- Use reverse proxy (nginx, traefik) for SSL termination

### 3. Rate Limiting
- GitHub API has rate limits
- Consider implementing client-side rate limiting
- Monitor API usage and implement backoff strategies

## 🧪 Testing

### Manual Testing

```bash
# Test SSE endpoint
curl -N "http://localhost:8080/mcp/sse"

# Test message endpoint
curl -X POST \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"ping"}' \
  "http://localhost:8080/mcp/message?sessionId=test"
```

### Automated Testing

```bash
# Run the test script
./test-http-server.sh
```

## 📊 Monitoring

### Health Check

```bash
# Check if server is running
curl -I "http://localhost:8080/mcp/sse"
```

### Logging

```bash
# Enable detailed logging
./github-mcp-server http \
  --log-file=server.log \
  --enable-command-logging \
  --address=:8080
```

## 🔄 Migration from stdio

### Before (stdio)
```bash
./github-mcp-server stdio
```

### After (HTTP)
```bash
./github-mcp-server http --address=:8080 --base-url=http://localhost:8080
```

### Client Changes

**Before (stdio):**
```python
# Direct stdin/stdout communication
```

**After (HTTP):**
```python
import requests
import sseclient

# Connect to SSE
sse_url = "http://localhost:8080/mcp/sse"
sse_client = sseclient.SSEClient(sse_url)

# Send requests
message_url = "http://localhost:8080/mcp/message?sessionId=abc123"
response = requests.post(message_url, json=jsonrpc_request)
```

## 🚀 Production Deployment

### 1. Load Balancer Configuration

```nginx
upstream github_mcp {
    server github-mcp-1:8080;
    server github-mcp-2:8080;
    server github-mcp-3:8080;
}

server {
    listen 443 ssl;
    server_name mcp.your-domain.com;
    
    location /mcp/ {
        proxy_pass http://github_mcp;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # SSE specific headers
        proxy_set_header Connection '';
        proxy_http_version 1.1;
        proxy_buffering off;
        proxy_cache off;
    }
}
```

### 2. Environment Configuration

```bash
# Production environment
export GITHUB_PERSONAL_ACCESS_TOKEN=ghp_...
export GITHUB_HOST=github.com
export GITHUB_READ_ONLY=false
export GITHUB_TOOLSETS=default,actions,security_advisories
export GITHUB_LOG_FILE=/var/log/github-mcp-server.log
export GITHUB_ENABLE_COMMAND_LOGGING=true
```

### 3. Systemd Service

```ini
[Unit]
Description=GitHub MCP HTTP Server
After=network.target

[Service]
Type=simple
User=github-mcp
WorkingDirectory=/opt/github-mcp-server
ExecStart=/opt/github-mcp-server/github-mcp-server http --address=:8080 --base-url=https://mcp.your-domain.com
Restart=always
RestartSec=5
Environment=GITHUB_PERSONAL_ACCESS_TOKEN=ghp_...

[Install]
WantedBy=multi-user.target
```

## 🎉 Benefits of HTTP/SSE

1. **Real-time Communication**: SSE provides real-time, bidirectional communication
2. **Web Integration**: Easy integration with web applications and frontends
3. **Scalability**: Can be deployed behind load balancers and reverse proxies
4. **Monitoring**: Standard HTTP monitoring and logging tools work
5. **Security**: Standard HTTP security practices apply
6. **Cloud Native**: Perfect for containerized and cloud deployments

## 📚 Additional Resources

- [MCP Protocol Specification](https://modelcontextprotocol.io/)
- [Server-Sent Events MDN Documentation](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events)
- [GitHub API Documentation](https://docs.github.com/en/rest)
- [GitHub MCP Server Repository](https://github.com/github/github-mcp-server)

---

**Happy coding with GitHub MCP Server HTTP/SSE! 🚀**