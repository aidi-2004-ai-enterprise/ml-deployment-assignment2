#!/bin/bash

# Docker Testing Script for Penguin API
# Run this script to test your Docker container locally

set -e  # Exit on any error

IMAGE_NAME="penguin-api"
CONTAINER_NAME="penguin-api-test"

echo "🐳 Docker Testing Script for Penguin API"
echo "========================================"

# Function to cleanup
cleanup() {
    echo "🧹 Cleaning up..."
    docker stop $CONTAINER_NAME 2>/dev/null || true
    docker rm $CONTAINER_NAME 2>/dev/null || true
}

# Cleanup on script exit
trap cleanup EXIT

echo ""
echo "📦 Step 1: Building Docker image..."
docker build -t $IMAGE_NAME .

echo ""
echo "🔍 Step 2: Analyzing image layers and size..."
echo "Image size:"
docker images $IMAGE_NAME

echo ""
echo "Image layers:"
docker history $IMAGE_NAME

echo ""
echo "💾 Step 3: Detailed image inspection..."
docker inspect $IMAGE_NAME > docker_inspect_output.json
echo "✅ Docker inspect output saved to docker_inspect_output.json"

echo ""
echo "🚀 Step 4: Starting container..."
docker run -d -p 8080:8080 --name $CONTAINER_NAME $IMAGE_NAME

echo ""
echo "⏳ Waiting for container to start..."
sleep 10

echo ""
echo "🏥 Step 5: Testing health endpoint..."
curl -f http://localhost:8080/health || echo "❌ Health check failed"

echo ""
echo "📊 Step 6: Testing API documentation..."
curl -f http://localhost:8080/docs >/dev/null && echo "✅ API docs accessible" || echo "❌ API docs failed"

echo ""
echo "🧪 Step 7: Testing prediction endpoint..."
curl -X POST "http://localhost:8080/predict" \
     -H "Content-Type: application/json" \
     -d '{
       "bill_length_mm": 39.1,
       "bill_depth_mm": 18.7,
       "flipper_length_mm": 181,
       "body_mass_g": 3750,
       "year": 2007,
       "sex": "male",
       "island": "Torgersen"
     }' && echo ""

echo ""
echo "📈 Step 8: Monitoring container stats (5 seconds)..."
timeout 5 docker stats $CONTAINER_NAME --no-stream

echo ""
echo "📋 Step 9: Container logs..."
echo "Last 20 lines of container logs:"
docker logs --tail 20 $CONTAINER_NAME

echo ""
echo "✅ Docker testing completed!"
echo ""
echo "📊 Summary:"
echo "- Image built successfully"
echo "- Container started and running"
echo "- Health endpoint tested"
echo "- API endpoints tested"
echo "- Performance stats collected"
echo "- Logs reviewed"
echo ""
echo "🔍 Check docker_inspect_output.json for detailed image analysis"