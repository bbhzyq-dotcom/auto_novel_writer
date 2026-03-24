#!/bin/bash

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

echo "=== Auto Novel Writer 启动脚本 ==="
echo ""

check_python() {
    if ! command -v python3 &> /dev/null; then
        echo "Error: Python3 not found"
        exit 1
    fi
    echo "Python: $(python3 --version)"
}

check_node() {
    if ! command -v node &> /dev/null; then
        echo "Error: Node.js not found"
        exit 1
    fi
    echo "Node.js: $(node --version)"
}

check_python
echo ""
check_node
echo ""

install_agents() {
    echo "安装 Python 智能体依赖..."
    cd "$PROJECT_ROOT/agents"
    pip install -r requirements.txt --break-system-packages
}

install_backend() {
    echo "安装 Node.js 后端依赖..."
    cd "$PROJECT_ROOT/backend"
    npm install
}

install_frontend() {
    echo "安装前端依赖..."
    cd "$PROJECT_ROOT/frontend"
    npm install
}

install_frontend
install_agents
install_backend

echo ""
echo "=== 启动服务 ==="

echo "1. 启动 Python 智能体服务 (端口 8000)..."
cd "$PROJECT_ROOT/agents"
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 &
PYTHON_PID=$!

sleep 2

echo "2. 启动 Node.js 后端服务 (端口 3001)..."
cd "$PROJECT_ROOT/backend"
npm run dev &
BACKEND_PID=$!

sleep 2

echo "3. 启动 Vue3 前端服务 (端口 3000)..."
cd "$PROJECT_ROOT/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "=== 服务已启动 ==="
echo "前端: http://localhost:3000"
echo "后端API: http://localhost:3001"
echo "Python智能体: http://localhost:8000"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo ""

trap "kill $PYTHON_PID $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT

wait
