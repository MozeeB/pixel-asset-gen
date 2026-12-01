import pytest

from engine.noise import seed_offset


@pytest.fixture(autouse=True)
def reset_seed_offset():
    """Whatever a test does to the noise seed offset, the next test starts from 0."""
    with seed_offset(0):
        yield
