import subprocess
import shutil
import pytest
import os


def def_is_act_installed():
    """Check if act is installed."""
    return shutil.which('act') is not None


@pytest.mark.skipif(not def_is_act_installed(), reason="act is not installed")
def test_ci_workflow_with_act():
    """
    Tests the CI workflow using 'act'.
    This test will be skipped if 'act' is not installed.
    """
    # Assuming pytest is run from the 'vibe-task-manager' directory root
    project_root = os.getcwd()
    workflow_file = os.path.join(project_root, '.github', 'workflows', 'ci.yml')

    if not os.path.exists(workflow_file):
        pytest.fail(f"Workflow file not found at {workflow_file}")

    # Command to run act for the 'build-and-test' job
    # We point it to the correct workflow file
    command = ["act", "--job", "build-and-test", "-W", workflow_file]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,  # Raises CalledProcessError if return code is non-zero
            cwd=project_root
        )
        print(result.stdout)
    except FileNotFoundError:
        pytest.fail("'act' command not found, but the skipif condition failed. Please check your PATH.")
    except subprocess.CalledProcessError as e:
        # Print stdout and stderr for easier debugging if the process fails
        print("STDOUT:\n", e.stdout)
        print("STDERR:\n", e.stderr)
        pytest.fail(f"'act' command failed with exit code {e.returncode}. See stdout/stderr above.")
