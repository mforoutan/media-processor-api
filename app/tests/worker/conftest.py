import pytest
from unittest.mock import patch


@pytest.fixture()
def mock_subprocess_run():
    """Provides a manual handle to intercept and manipulate shell subprocess executions."""
    with patch("subprocess.run") as mock_run:
        yield mock_run
