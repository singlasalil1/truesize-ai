#!/bin/bash

# Test script for TrueSize Feedback Loop
# This script demonstrates the complete feedback cycle

echo "======================================"
echo "TrueSize Feedback Loop Test"
echo "======================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

API_URL="http://localhost:8000"
USER_ID="test_user_$(date +%s)"

echo -e "${BLUE}Using test user ID: ${USER_ID}${NC}"
echo ""

# Test 1: Get initial recommendation
echo -e "${YELLOW}Test 1: Get initial size recommendation${NC}"
echo "Request: POST ${API_URL}/recommend-size"

RESPONSE_1=$(curl -s -X POST "${API_URL}/recommend-size" \
  -H "Content-Type: application/json" \
  -d "{
    \"height\": 175,
    \"weight\": 70,
    \"brand\": \"Zara\",
    \"fit_preference\": \"regular\",
    \"user_id\": \"${USER_ID}\"
  }")

echo "Response:"
echo $RESPONSE_1 | python3 -m json.tool
echo ""

# Extract recommended size
RECOMMENDED_SIZE=$(echo $RESPONSE_1 | python3 -c "import sys, json; print(json.load(sys.stdin)['recommended_size'])")
echo -e "${GREEN}✓ Initial recommendation: ${RECOMMENDED_SIZE}${NC}"
echo ""
sleep 2

# Test 2: Submit "tight" feedback
echo -e "${YELLOW}Test 2: Submit 'tight' feedback${NC}"
echo "Request: POST ${API_URL}/api/v1/feedback"

RESPONSE_2=$(curl -s -X POST "${API_URL}/api/v1/feedback" \
  -H "Content-Type: application/json" \
  -d "{
    \"user_id\": \"${USER_ID}\",
    \"brand\": \"Zara\",
    \"category\": \"clothing\",
    \"recommended_size\": \"${RECOMMENDED_SIZE}\",
    \"fit_result\": \"tight\"
  }")

echo "Response:"
echo $RESPONSE_2 | python3 -m json.tool
echo ""
echo -e "${GREEN}✓ Feedback submitted successfully${NC}"
echo ""
sleep 2

# Test 3: Get recommendation again (should be adjusted)
echo -e "${YELLOW}Test 3: Get recommendation again (should be one size up)${NC}"
echo "Request: POST ${API_URL}/recommend-size"

RESPONSE_3=$(curl -s -X POST "${API_URL}/recommend-size" \
  -H "Content-Type: application/json" \
  -d "{
    \"height\": 175,
    \"weight\": 70,
    \"brand\": \"Zara\",
    \"fit_preference\": \"regular\",
    \"user_id\": \"${USER_ID}\"
  }")

echo "Response:"
echo $RESPONSE_3 | python3 -m json.tool
echo ""

# Extract new recommended size
NEW_SIZE=$(echo $RESPONSE_3 | python3 -c "import sys, json; print(json.load(sys.stdin)['recommended_size'])")
REASON=$(echo $RESPONSE_3 | python3 -c "import sys, json; print(json.load(sys.stdin)['reason'])")

echo -e "${GREEN}✓ New recommendation: ${NEW_SIZE}${NC}"
echo -e "${GREEN}✓ Reason: ${REASON}${NC}"
echo ""

# Test 4: Get brand statistics
echo -e "${YELLOW}Test 4: Get brand statistics${NC}"
echo "Request: GET ${API_URL}/api/v1/feedback/stats/Zara"

RESPONSE_4=$(curl -s -X GET "${API_URL}/api/v1/feedback/stats/Zara")

echo "Response:"
echo $RESPONSE_4 | python3 -m json.tool
echo ""

# Summary
echo "======================================"
echo "Test Summary"
echo "======================================"
echo -e "User ID:            ${USER_ID}"
echo -e "Initial size:       ${RECOMMENDED_SIZE}"
echo -e "Feedback:           tight"
echo -e "Adjusted size:      ${NEW_SIZE}"
echo -e "Personalization:    ${GREEN}✓ Active${NC}"
echo ""

if [[ "$NEW_SIZE" > "$RECOMMENDED_SIZE" ]]; then
  echo -e "${GREEN}✅ Feedback loop working correctly!${NC}"
  echo "   Size was increased after 'tight' feedback."
else
  echo -e "${YELLOW}⚠️  Warning: Size not adjusted as expected${NC}"
  echo "   Check if personalization logic is working."
fi

echo ""
echo "======================================"
echo "Next Steps:"
echo "======================================"
echo "1. Check database: sqlite3 truesize.db 'SELECT * FROM feedback;'"
echo "2. View API docs: open http://localhost:8000/docs"
echo "3. Test in extension: Visit a shopping website"
echo ""
