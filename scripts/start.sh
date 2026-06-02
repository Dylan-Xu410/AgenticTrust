#!/bin/bash
# AgenticTrust — Full Stack Startup
# Starts both backend API and frontend dev server

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "🚀 AgenticTrust — Starting Full Stack"
echo "======================================"

# 1. Start backend API
echo ""
echo "📡 Starting Backend API (port 8420)..."
cd "$PROJECT_DIR"
PYTHONPATH="$PROJECT_DIR" python -m agentic_trust.api.server &
BACKEND_PID=$!
echo "   Backend PID: $BACKEND_PID"

# Wait for backend to be ready
echo "   Waiting for backend..."
for i in $(seq 1 15); do
    if curl -s http://localhost:8420/api/stats > /dev/null 2>&1; then
        echo "   ✅ Backend ready"
        break
    fi
    sleep 1
done

# 2. Start frontend
echo ""
echo "🎨 Starting Frontend (port 3000)..."
cd "$PROJECT_DIR/web"

# Install deps if needed
if [ ! -d "node_modules" ]; then
    echo "   Installing frontend dependencies..."
    npm install --legacy-peer-deps 2>&1 | tail -3
fi

npm run dev &
FRONTEND_PID=$!
echo "   Frontend PID: $FRONTEND_PID"

echo ""
echo "======================================"
echo "✅ AgenticTrust is running!"
echo ""
echo "   Frontend: http://localhost:3000"
echo "   Backend:  http://localhost:8420"
echo "   API Docs: http://localhost:8420/docs"
echo "   GraphQL:  http://localhost:8420/graphql"
echo ""
echo "Press Ctrl+C to stop all services"
echo "======================================"

# Cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping services..."
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    wait
    echo "✅ All services stopped"
}
trap cleanup EXIT INT TERM

# Wait for either process to exit
wait
