"""Marks shared by the tests, working with or without pytest.

``xfail(reason)``: the test fails because the code is wrong against SPEC.md (the reason starts
with the promise id). It is strict: a test that starts passing fails the run, so the mark is
taken off when the code is fixed. Under pytest it is ``pytest.mark.xfail(strict=True)``; under
plain unittest it is ``unittest.expectedFailure`` (an unexpected success fails the run too).
"""
import unittest

try:
    import pytest
except ImportError:          # pytest is not installed on this laptop: unittest runs the suite
    pytest = None


def xfail(reason):
    def mark(fn):
        if pytest is not None:
            return pytest.mark.xfail(reason=reason, strict=True)(fn)
        fn = unittest.expectedFailure(fn)
        fn.xfail_reason = reason
        return fn
    return mark
