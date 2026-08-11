import sys

import pytest

code = pytest.main(["--exitfirst", "-q"])
sys.exit(0 if code == 5 else code)
