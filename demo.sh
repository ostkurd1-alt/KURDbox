#!/bin/bash
# Quick Start Script for KURDOST
# This script demonstrates how to use the KURDOST API

set -e

echo "🚀 KURDOST Quick Start Demo"
echo "============================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if server is running
echo -e "${BLUE}Checking if server is running...${NC}"
if ! curl -s http://localhost:8000/ > /dev/null; then
    echo -e "${YELLOW}⚠️  Server is not running!${NC}"
    echo ""
    echo "Start the server with:"
    echo "  python -m uvicorn main:app --reload"
    echo ""
    exit 1
fi
echo -e "${GREEN}✅ Server is running!${NC}"
echo ""

# Step 1: Get demo token
echo -e "${BLUE}Step 1: Getting demo token...${NC}"
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/demo-token | grep -o '"access_token":"[^"]*' | cut -d'"' -f4)
echo -e "${GREEN}✅ Token received: ${TOKEN:0:20}...${NC}"
echo ""

# Step 2: Get providers list
echo -e "${BLUE}Step 2: Getting providers list...${NC}"
curl -s -X GET http://localhost:8000/api/v1/providers \
  -H "Authorization: Bearer $TOKEN" | python -m json.tool | head -20
echo ""

# Step 3: Get health status
echo -e "${BLUE}Step 3: Checking system health...${NC}"
curl -s -X GET http://localhost:8000/api/v1/health | python -m json.tool
echo ""

# Step 4: Get stats
echo -e "${BLUE}Step 4: Getting statistics...${NC}"
curl -s -X GET http://localhost:8000/api/v1/stats \
  -H "Authorization: Bearer $TOKEN" | python -m json.tool | head -20
echo ""

echo -e "${GREEN}✅ Demo complete!${NC}"
echo ""
echo "Next steps:"
echo "1. Visit http://localhost:8000/docs for interactive API documentation"
echo "2. Try the Python SDK:"
echo "   from client import KurdostClient"
echo "   client = KurdostClient()"
echo "   client.get_demo_token()"
echo "   stats = client.get_stats()"
echo ""
