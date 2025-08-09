# Task 3: Complete GCP Service Account & Artifact Registry Setup
# All details configured for your specific setup

# ========================================
# Your Configuration
# ========================================
$PROJECT_ID = "penguin-ml-deployment"
$SA_EMAIL = "penguin-api-sa@penguin-ml-deployment.iam.gserviceaccount.com"
$SA_KEY_PATH = "C:\Users\manju\OneDrive\Desktop\ml-deployment-assignment2\sa-key.json"
$BUCKET_NAME = "penguin-ml-deployment-models"
$REGION = "us-central1"

Write-Host "🐧 Task 3: GCP Service Account & Artifact Registry Setup" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "Project: $PROJECT_ID" -ForegroundColor White
Write-Host "Bucket: $BUCKET_NAME" -ForegroundColor White
Write-Host "Service Account: $SA_EMAIL" -ForegroundColor White
Write-Host ""

# ========================================
# Step 1: Verify Prerequisites
# ========================================
Write-Host "Step 1: Verifying prerequisites..." -ForegroundColor Green

# Check if gcloud is installed
try {
    $gcloudVersion = gcloud version --format="value(Google Cloud SDK)"
    Write-Host "✅ Google Cloud SDK installed: $gcloudVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Google Cloud SDK not found! Please install it first." -ForegroundColor Red
    exit 1
}

# Check if service account key exists
if (Test-Path $SA_KEY_PATH) {
    Write-Host "✅ Service account key found: $SA_KEY_PATH" -ForegroundColor Green
} else {
    Write-Host "❌ Service account key not found: $SA_KEY_PATH" -ForegroundColor Red
    exit 1
}

# Check if Docker is running
try {
    docker version | Out-Null
    Write-Host "✅ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker is not running! Please start Docker Desktop." -ForegroundColor Red
    exit 1
}

# ========================================
# Step 2: Authenticate with Service Account
# ========================================
Write-Host ""
Write-Host "Step 2: Authenticating with service account..." -ForegroundColor Green

# Activate service account
gcloud auth activate-service-account $SA_EMAIL --key-file="$SA_KEY_PATH"

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Service account activated successfully!" -ForegroundColor Green
} else {
    Write-Host "❌ Service account activation failed!" -ForegroundColor Red
    exit 1
}

# Set project
gcloud config set project $PROJECT_ID

# Verify authentication
Write-Host "Current authentication status:" -ForegroundColor Yellow
gcloud auth list --filter="status:ACTIVE" --format="table(account,status)"

# ========================================
# Step 3: Enable Required APIs
# ========================================
Write-Host ""
Write-Host "Step 3: Enabling required APIs..." -ForegroundColor Green

$apis = @(
    "run.googleapis.com",
    "artifactregistry.googleapis.com", 
    "storage.googleapis.com"
)

foreach ($api in $apis) {
    Write-Host "Enabling $api..." -ForegroundColor Yellow
    gcloud services enable $api
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ $api enabled" -ForegroundColor Green
    } else {
        Write-Host "⚠️  $api might already be enabled" -ForegroundColor Yellow
    }
}

# ========================================
# Step 4: Create Artifact Registry Repository
# ========================================
Write-Host ""
Write-Host "Step 4: Creating Artifact Registry repository..." -ForegroundColor Green

# Check if repository already exists
$existingRepo = gcloud artifacts repositories list --location=$REGION --filter="name:penguin-repo" --format="value(name)" 2>$null

if ($existingRepo) {
    Write-Host "✅ Artifact Registry repository 'penguin-repo' already exists" -ForegroundColor Green
} else {
    Write-Host "Creating new repository..." -ForegroundColor Yellow
    gcloud artifacts repositories create penguin-repo `
        --repository-format=docker `
        --location=$REGION `
        --description="Repository for penguin API Docker images"
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Artifact Registry repository created!" -ForegroundColor Green
    } else {
        Write-Host "❌ Failed to create Artifact Registry repository" -ForegroundColor Red
        exit 1
    }
}

# List repositories to verify
Write-Host "Current repositories:" -ForegroundColor Yellow
gcloud artifacts repositories list --location=$REGION --format="table(name,format,description)"

# ========================================
# Step 5: Configure Docker Authentication
# ========================================
Write-Host ""
Write-Host "Step 5: Configuring Docker authentication..." -ForegroundColor Green

gcloud auth configure-docker "$REGION-docker.pkg.dev"

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Docker authentication configured!" -ForegroundColor Green
} else {
    Write-Host "❌ Docker authentication failed!" -ForegroundColor Red
    exit 1
}

# ========================================
# Step 6: Test Cloud Storage Access
# ========================================
Write-Host ""
Write-Host "Step 6: Testing Cloud Storage access..." -ForegroundColor Green

# Test bucket access
Write-Host "Testing bucket access..." -ForegroundColor Yellow
gsutil ls "gs://$BUCKET_NAME/"

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Bucket access successful!" -ForegroundColor Green
} else {
    Write-Host "❌ Bucket access failed!" -ForegroundColor Red
    Write-Host "Check your service account permissions for Cloud Storage" -ForegroundColor Yellow
    exit 1
}

# Test specific files
Write-Host "Testing model files..." -ForegroundColor Yellow
gsutil ls "gs://$BUCKET_NAME/model.json"
gsutil ls "gs://$BUCKET_NAME/encoder_meta.json"

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Model files accessible!" -ForegroundColor Green
} else {
    Write-Host "❌ Model files not found!" -ForegroundColor Red
    exit 1
}

# ========================================
# Step 7: Set Environment Variables
# ========================================
Write-Host ""
Write-Host "Step 7: Setting environment variables for this session..." -ForegroundColor Green

$env:GOOGLE_APPLICATION_CREDENTIALS = $SA_KEY_PATH
$env:GCS_BUCKET_NAME = $BUCKET_NAME
$env:GCS_MODEL_BLOB_NAME = "model.json"
$env:GCS_ENCODER_BLOB_NAME = "encoder_meta.json"

Write-Host "Environment variables set:" -ForegroundColor Yellow
Write-Host "✅ GOOGLE_APPLICATION_CREDENTIALS: $env:GOOGLE_APPLICATION_CREDENTIALS" -ForegroundColor Green
Write-Host "✅ GCS_BUCKET_NAME: $env:GCS_BUCKET_NAME" -ForegroundColor Green
Write-Host "✅ GCS_MODEL_BLOB_NAME: $env:GCS_MODEL_BLOB_NAME" -ForegroundColor Green
Write-Host "✅ GCS_ENCODER_BLOB_NAME: $env:GCS_ENCODER_BLOB_NAME" -ForegroundColor Green

# ========================================
# Step 8: Test Commands Ready
# ========================================
Write-Host ""
Write-Host "🎉 Task 3 Setup Complete!" -ForegroundColor Green
Write-Host "=========================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps to test your setup:" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Test GCS Connection:" -ForegroundColor Yellow
Write-Host "   python test_gcs_connection.py" -ForegroundColor White
Write-Host ""
Write-Host "2. Test Local App:" -ForegroundColor Yellow
Write-Host "   python -m uvicorn app.main:app --host 0.0.0.0 --port 8080" -ForegroundColor White
Write-Host ""
Write-Host "3. Test Docker Container:" -ForegroundColor Yellow
$dockerCommand = @"
docker run -d -p 8080:8080 ``
  --name penguin-api-sa-test ``
  -v "$SA_KEY_PATH":/gcp/sa-key.json:ro ``
  -e GOOGLE_APPLICATION_CREDENTIALS=/gcp/sa-key.json ``
  -e GCS_BUCKET_NAME=$BUCKET_NAME ``
  -e GCS_MODEL_BLOB_NAME=model.json ``
  -e GCS_ENCODER_BLOB_NAME=encoder_meta.json ``
  penguin-api
"@
Write-Host $dockerCommand -ForegroundColor White
Write-Host ""
Write-Host "4. Test Health Endpoint:" -ForegroundColor Yellow
Write-Host "   curl http://localhost:8080/health" -ForegroundColor White
Write-Host ""
Write-Host "5. Test Prediction:" -ForegroundColor Yellow
Write-Host '   Invoke-WebRequest -Uri "http://localhost:8080/predict" -Method POST -Body $testData -ContentType "application/json"' -ForegroundColor White
Write-Host ""
Write-Host "🎯 All GCP services configured and ready!" -ForegroundColor Green