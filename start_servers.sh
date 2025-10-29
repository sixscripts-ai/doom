#!/bin/bash
# REAPER Platform Server Startup Script

echo "🚀 Starting REAPER Platform Servers..."

# Kill any existing servers
echo "Stopping existing servers..."
pkill -f "python3.*terminal_server.py" 2>/dev/null
pkill -f "python3.*http.server.*12000" 2>/dev/null
pkill -f "python3.*server.py" 2>/dev/null

# Wait a moment for cleanup
sleep 2

# Start WebSocket Terminal Server
echo "Starting WebSocket Terminal Server on port 8765..."
cd /workspace/project
python3 terminal_server.py > terminal_server.log 2>&1 &
TERMINAL_PID=$!

# Wait for terminal server to start
sleep 2

# Start HTTP Server
echo "Starting HTTP Server on port 12000..."
python3 -m http.server 12000 --bind 0.0.0.0 > http_server.log 2>&1 &
HTTP_PID=$!

# Wait for servers to start
sleep 3

# Check if servers are running
if ps -p $TERMINAL_PID > /dev/null; then
    echo "✅ Terminal Server running (PID: $TERMINAL_PID)"
else
    echo "❌ Terminal Server failed to start"
fi

if ps -p $HTTP_PID > /dev/null; then
    echo "✅ HTTP Server running (PID: $HTTP_PID)"
else
    echo "❌ HTTP Server failed to start"
fi

echo ""
echo "🌐 REAPER Platform URLs:"
echo "   Main Platform: https://work-1-wjpoywryjstviecc.prod-runtime.all-hands.dev"
echo "   REAPER Interface: https://work-1-wjpoywryjstviecc.prod-runtime.all-hands.dev/web-interface/"
echo "   Terminal: https://work-1-wjpoywryjstviecc.prod-runtime.all-hands.dev/web-interface/terminal.html"
echo "   Script Library: https://work-1-wjpoywryjstviecc.prod-runtime.all-hands.dev/scripts/"
echo ""
echo "📊 Server Status:"
echo "   HTTP Server: http://localhost:12000"
echo "   WebSocket Server: ws://localhost:8765"
echo ""
echo "📝 Logs:"
echo "   Terminal Server: tail -f terminal_server.log"
echo "   HTTP Server: tail -f http_server.log"
echo ""
echo "🛑 To stop servers: pkill -f 'python3.*terminal_server.py' && pkill -f 'python3.*http.server.*12000'"