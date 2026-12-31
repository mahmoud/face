import getpass
import sys

import pytest

from face import Command, CommandChecker


@pytest.mark.parametrize("stream_name", ["stdout", "stderr"])
@pytest.mark.parametrize("mix_stderr", [False, True])
def test_closed_output_restores_process_streams(stream_name, mix_stderr):
    def close_output():
        getattr(sys, stream_name).close()

    originals = (sys.stdin, sys.stdout, sys.stderr, getpass.getpass)
    checker = CommandChecker(Command(close_output, name="app"), mix_stderr=mix_stderr)
    try:
        with pytest.raises(ValueError, match="closed file"):
            checker.run(["app"])
        assert (sys.stdin, sys.stdout, sys.stderr, getpass.getpass) == originals
        next_checker = CommandChecker(Command(lambda: print("next"), name="next"))
        assert next_checker.run(["next"]).stdout == "next\n"
    finally:
        sys.stdin, sys.stdout, sys.stderr, getpass.getpass = originals
