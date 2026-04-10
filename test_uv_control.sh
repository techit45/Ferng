#!/bin/bash
# Test UV Control System

echo "🧪 Testing UV Control System"
echo "=============================="
echo ""

# Check if backend is running
echo "1. Checking backend..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "   ✅ Backend is running"
else
    echo "   ❌ Backend is NOT running"
    echo "   💡 Please start backend first:"
    echo "      cd backend && python main.py"
    exit 1
fi

echo ""
echo "2. Testing WebSocket connection..."
echo "   💡 Opening browser in 3 seconds..."
sleep 3

# Open web app
if command -v xdg-open > /dev/null; then
    xdg-open http://localhost:8000 &
elif command -v open > /dev/null; then
    open http://localhost:8000 &
else
    echo "   💡 Please open: http://localhost:8000"
fi

echo ""
echo "✅ Test Instructions:"
echo "   1. Wait for 'เชื่อมต่อแล้ว' (Connected) indicator"
echo "   2. Click the UV button (sun icon) in the header"
echo "   3. Button should turn yellow/gold when ON"
echo "   4. Click again to turn OFF"
echo "   5. Check backend terminal for UV status messages"
echo ""
echo "Expected Backend Messages:"
echo "   💡 UV Sterilization: ON (GPIO 17 → HIGH)"
echo "   💡 UV Sterilization: OFF (GPIO 17 → LOW)"
echo ""
