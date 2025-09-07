# Py-Flask Vibe-Certified Example

This example demonstrates a complete, Vibe-Certified implementation of a simple web application using Python and Flask.

## Reproducibility

To reproduce the application and its full proof bundle from scratch, follow these steps:

### 1. Prerequisites: Docker Permissions

This project's test suite automatically manages a Redis dependency using Docker. The user running the tests must have permission to interact with the Docker daemon. On most Linux systems, you can grant this permission by adding your user to the `docker` group:

```bash
sudo usermod -aG docker $USER
```

**Important**: You will need to log out and log back in for this change to take effect.

### 2. Set Up the Environment

```bash
# Navigate to this example's directory
cd examples/py-flask

# Create and activate a Python virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Run the CI Pipeline

The `run_ci.sh` script automates the entire process of testing, evidence generation, and proof bundle creation. It is designed to be run from within the `examples/py-flask` directory.

```bash
./run_ci.sh .
```

This will run all tests, generate the complete proof bundle in the `proof_bundle/` directory, and verify its integrity. The test suite will automatically handle starting and stopping the Redis container.
