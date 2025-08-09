# Docker Test Commands with GCS Authentication
# All paths configured for your setup

# Configuration
$SA_KEY_PATH = "C:\Users\manju\OneDrive\Desktop\ml-deployment-assignment2\sa-key.json"
$BUCKET_NAME = "penguin-ml-deployment-models"

Write-Host "🐳 Testing Docker Container with GCS Access" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

# Clean up any existing test container
Write-Host "Cleaning up previous containers..." -ForegroundColor Yellow
docker stop penguin-api-test 2>$null
docker stop penguin-api-sa-test 2>$null
docker rm penguin-api-test 2>$null
docker rm penguin-api-sa-test 2>$null

# Run container with GCS authentication
Write-Host "Starting container with GCS authentication..." -ForegroundColor Green
docker run -d -p 8080:8080 `
  --name penguin-api-sa-test `
  -v "${SA_KEY_PATH}:/gcp/sa-key.json:ro" `
  -e GOOGLE_APPLICATION_CREDENTIALS=/gcp/sa-key.json `
  -e GCS_BUCKET_NAME=$BUCKET_NAME `
  -e GCS_MODEL_BLOB_NAME=model.json `
  -e GCS_ENCODER_BLOB_NAME=encoder_meta.json `
  penguin-api

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Container failed to start!" -ForegroundColor Red
    exit 1
}

$containerId = docker ps -q --filter "name=penguin-api-sa-test"
if ($containerId) {
    Write-Host "✅ Container started successfully! ID: $containerId" -ForegroundColor Green
} else {
    Write-Host "❌ Container not running!" -ForegroundColor Red
    exit 1
}

# Wait for startup
Write-Host "⏳ Waiting for model loading (30 seconds)..." -ForegroundColor Yellow
Start-Sleep -Seconds 30

# Test health endpoint
Write-Host "🏥 Testing health endpoint..." -ForegroundColor Green
try {
    $healthResponse = Invoke-WebRequest -Uri "http://localhost:8080/health" -Method GET
    $healthContent = $healthResponse.Content | ConvertFrom-Json
    
    Write-Host "Health Response:" -ForegroundColor Yellow
    Write-Host "Status Code: $($healthResponse.StatusCode)" -ForegroundColor White
    Write-Host "Model Loaded: $($healthContent.model_loaded)" -ForegroundColor White
    Write-Host "Status: $($healthContent.status)" -ForegroundColor White
    
    if ($healthContent.model_loaded -eq $true) {
        Write-Host "✅ Model loaded successfully!" -ForegroundColor Green
    } else {
        Write-Host "❌ Model failed to load!" -ForegroundColor Red
        Write-Host "Checking container logs..." -ForegroundColor Yellow
        docker logs penguin-api-sa-test
        exit 1
    }
} catch {
    Write-Host "❌ Health check failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Container logs:" -ForegroundColor Yellow
    docker logs penguin-api-sa-test
    exit 1
}

# Test prediction endpoint
Write-Host ""
Write-Host "🧪 Testing prediction endpoint..." -ForegroundColor Green
$testData = @{
    bill_length_mm = 39.1
    bill_depth_mm = 18.7
    flipper_length_mm = 181
    body_mass_g = 3750
    year = 2007
    sex = "male"
    island = "Torgersen"
} | ConvertTo-Json

try {
    $predictionResponse = Invoke-WebRequest -Uri "http://localhost:8080/predict" -Method POST -Body $testData -ContentType "application/json"
    $predictionContent = $predictionResponse.Content | ConvertFrom-Json
    
    Write-Host "Prediction Response:" -ForegroundColor Yellow
    Write-Host "Status Code: $($predictionResponse.StatusCode)" -ForegroundColor White
    Write-Host "Species: $($predictionContent.species)" -ForegroundColor White
    Write-Host "Probability: $($predictionContent.probability)" -ForegroundColor White
    
    if ($predictionResponse.StatusCode -eq 200) {
        Write-Host "✅ Prediction successful!" -ForegroundColor Green
    } else {
        Write-Host "❌ Prediction failed!" -ForegroundColor Red
    }
} catch {
    Write-Host "❌ Prediction failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Test API documentation
Write-Host ""
Write-Host "📚 Testing API documentation..." -ForegroundColor Green
try {
    $docsResponse = Invoke-WebRequest -Uri "http://localhost:8080/docs" -Method GET
    if ($docsResponse.StatusCode -eq 200) {
        Write-Host "✅ API docs accessible at http://localhost:8080/docs" -ForegroundColor Green
    }
} catch {
    Write-Host "❌ API docs failed: $($_.Exception.Message)" -ForegroundColor Red
}

# Monitor container stats
Write-Host ""
Write-Host "📊 Container performance stats:" -ForegroundColor Green
docker stats penguin-api-sa-test --no-stream

# Show recent logs
Write-Host ""
Write-Host "📋 Recent container logs:" -ForegroundColor Green
docker logs --tail 20 penguin-api-sa-test

Write-Host ""
Write-Host "🎉 Docker testing completed!" -ForegroundColor Green
Write-Host ""
Write-Host "📊 Summary:" -ForegroundColor Cyan
Write-Host "- Container running with GCS authentication"
Write-Host "- Model loading tested"
Write-Host "- API endpoints tested"
Write-Host "- Performance monitored"
Write-Host ""
Write-Host "🧹 To cleanup: docker stop penguin-api-sa-test && docker rm penguin-api-sa-test" -ForegroundColor Yellow
Write-Host "🌐 API Docs: http://localhost:8080/docs" -ForegroundColor Yellow