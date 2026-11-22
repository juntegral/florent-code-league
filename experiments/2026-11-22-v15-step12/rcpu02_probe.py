"""Fixture for the R-CPU-02 check of tools/upload_lint.py (checks.sh copies it as main.py into a temp folder):
lines 9, 12, 16 and 20 must be reported (finally, bare except, except BaseException in a tuple, builtins.BaseException);
the `except Exception` at line 24 must not."""
class Player:
    pass
try:
    x = 1
finally:
    pass
try:
    x = 1
except:  # noqa: E722
    pass
try:
    x = 1
except (ValueError, BaseException):
    pass
try:
    x = 1
except builtins.BaseException:  # noqa: F821
    pass
try:
    x = 1
except Exception:
    pass
