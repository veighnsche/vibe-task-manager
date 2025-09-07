#!/bin/bash

# Exit immediately if a command exits with a non-zero status.
set -e

# --- Validate Input ---
if [ -z "$1" ]; then
    echo "Usage: $0 <path_to_project_dir>"
    exit 1
fi

PROJECT_DIR=$1

# --- Configuration ---
PROOF_BUNDLE_DIR="$PROJECT_DIR/proof_bundle"

# --- 1. Pre-flight Checks ---
echo "[CI] Verifying Docker permissions..."
if ! docker ps > /dev/null 2>&1; then
    echo "[CI] FATAL: Could not connect to Docker daemon."
    echo "[CI] Please ensure Docker is running and that your user has permissions."
    echo "[CI] On Linux, this usually means adding your user to the 'docker' group: sudo usermod -aG docker $USER"
    echo "[CI] IMPORTANT: You must log out and log back in for this change to take effect."
    exit 1
fi
echo "[CI] Docker permissions verified."

# --- 2. Clean and Prepare Environment ---
echo "[CI] Cleaning up old artifacts..."
rm -rf $PROOF_BUNDLE_DIR
mkdir -p $PROOF_BUNDLE_DIR/screenshots $PROOF_BUNDLE_DIR/logs

echo "[CI] Activating virtual environment..."
source venv/bin/activate

pip install -q -r requirements.txt

# --- 2. Run Tests ---
trap "" EXIT

echo "[CI] Running all tests (unit, integration, E2E)..."
# This command runs pytest, generates an HTML report, and measures code coverage.
# The application log (app.log) and screenshots are generated during the E2E tests.
./venv/bin/pytest $PROJECT_DIR/tests --html=$PROOF_BUNDLE_DIR/test_report.html --cov=$PROJECT_DIR/src --cov-report=html:$PROOF_BUNDLE_DIR/coverage

# Move the app log into the logs directory
mv $PROOF_BUNDLE_DIR/app.log $PROOF_BUNDLE_DIR/logs/app.log

# --- 3. Policy and Separation Checks ---
echo "[CI] Verifying separation of concerns (no test code in 'src')..."
if grep -r -q "pytest" $PROJECT_DIR/src/; then
    echo "[CI] FATAL: Test code (pytest) found in 'src' directory. Build failed."
    exit 1
fi

if grep -r -q "selenium" $PROJECT_DIR/src/; then
    echo "[CI] FATAL: Test code (selenium) found in 'src' directory. Build failed."
    exit 1
fi
echo "[CI] Separation check passed."

# --- 4. Generate Provenance and Manifests ---
echo "[CI] Generating provenance and artifact manifest..."

# Create a machine-readable manifest of all artifacts and their checksums
(cd $PROOF_BUNDLE_DIR && find . -type f -exec sha256sum {} + > manifest.sha256)

# Create a detailed provenance file
GIT_REV=$(git rev-parse HEAD)
BUILD_DATE=$(date -u -Iseconds)

cat <<EOF > $PROOF_BUNDLE_DIR/provenance.json
{
  "schema_version": "1.0",
  "revision": "$GIT_REV",
  "build_timestamp_utc": "$BUILD_DATE",
  "ci_environment": {
    "runner": "local_script",
    "python_version": "$(python --version)"
  },
  "artifacts_checksum_file": "manifest.sha256"
}
EOF

# --- 5. Create Human-Readable Summary Page ---
python $PROJECT_DIR/tests/scripts/generate_summary.py $PROOF_BUNDLE_DIR

echo "[CI] Proof bundle successfully generated in '$PROOF_BUNDLE_DIR' directory."
exit 0
