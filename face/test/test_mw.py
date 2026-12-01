import time

import pytest

from face import face_middleware, Command, CommandGroup, Flag


def test_mw_basic_sig():
    @face_middleware(provides='time')
    def time_mw(next_):
        return next_(time=time.time())

    with pytest.raises(TypeError):
        face_middleware(bad_kwarg=True)


def test_mw_flags():
    with pytest.raises(TypeError):
        @face_middleware(provides='time', flags=['not_valid'])
        def time_mw(next_):
            return next_(time=time.time())

    # TODO: an actual flags test


def test_no_provides():
    @face_middleware
    def time_mw(next_):
        print(time.time())
        return next_()


class _NextHandler:
    def __call__(self, next_):
        return next_

    def handle(self, next_=None):
        return next_


@pytest.mark.parametrize('handler', [
    pytest.param(lambda next_: None, id='required'),
    pytest.param(lambda next_=None: None, id='defaulted'),
    pytest.param(lambda *, next_: None, id='keyword-only'),
    pytest.param(lambda *, next_=None: None, id='keyword-only-defaulted'),
    pytest.param(_NextHandler(), id='callable-instance'),
    pytest.param(_NextHandler().handle, id='bound-method'),
])
def test_next_reserved(handler):
    """Reject middleware-only dependencies before preparing or running a command."""
    with pytest.raises(TypeError, match='next_.*reserved.*middleware'):
        Command(handler, name='bad_cmd')


@pytest.mark.parametrize('parent', [Command, CommandGroup])
def test_next_reserved_subcommand(parent):
    """Adding a raw handler as a subcommand uses the same validation."""
    root = Command(None, name='root') if parent is Command else CommandGroup('group')
    with pytest.raises(TypeError, match='next_.*reserved.*middleware'):
        root.add(lambda next_: None, name='bad_cmd')


def test_next_middleware_control():
    """The reserved name still works for middleware around an ordinary handler."""
    calls = []

    @face_middleware(provides='value')
    def middleware(next_):
        calls.append('middleware')
        return next_(value=42)

    def handler(value):
        calls.append('handler')
        return value

    cmd = Command(handler, middlewares=[middleware])
    assert cmd.run(['handler']) == 42
    assert calls == ['middleware', 'handler']


def test_mw_unres():
    def unres_cmd(unresolved_arg):
        return unresolved_arg

    cmd = Command(unres_cmd)
    assert cmd.func is unres_cmd

    with pytest.raises(NameError, match="unresolved middleware or handler arguments: .*unresolved_arg.*"):
        cmd.run(['unres_cmd'])

    def inner_mw(next_, arg):
        return next_()

    @face_middleware(provides='arg', flags=[Flag('--verbose', parse_as=True)])
    def outer_mw(next_):
        return next_(arg=1)

    def ok_cmd(arg):
        return None

    cmd = Command(ok_cmd, middlewares=[outer_mw])
    cmd.add_middleware(inner_mw)

    with pytest.raises(NameError, match="unresolved middleware or handler arguments: .*arg.* check middleware order."):
        cmd.run(['ok_cmd'])
    return


def test_check_mw():
    with pytest.raises(TypeError, match='be a function'):
        face_middleware()('not a function')

    with pytest.raises(TypeError, match='take at least one argument'):
        face_middleware()(lambda: None)

    with pytest.raises(TypeError, match='as the first parameter'):
        face_middleware()(lambda bad_first_arg_name: None)

    with pytest.raises(TypeError, match=r'explicitly named arguments, not "\*a'):
        face_middleware()(lambda next_, *a: None)

    with pytest.raises(TypeError, match=r'explicitly named arguments, not "\*\*kw'):
        face_middleware()(lambda next_, **kw: None)

    with pytest.raises(TypeError, match='provides conflict with reserved face builtins'):
        face_middleware(provides='flags_')(lambda next_: None)
