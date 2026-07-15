from sw_connect import get_com_member


class FakeDispatch:
    _oleobj_ = object()

    def __init__(self):
        self.called = False

    def __call__(self):
        self.called = True
        raise AssertionError("a returned COM object must not be called again")


class Holder:
    def __init__(self):
        self.ComProperty = FakeDispatch()

    def Method(self, value=None):
        return "no-args" if value is None else value


def test_returns_callable_com_property_without_invoking_default_member():
    holder = Holder()
    assert get_com_member(holder, "ComProperty") is holder.ComProperty
    assert not holder.ComProperty.called


def test_calls_regular_methods_with_and_without_arguments():
    holder = Holder()
    assert get_com_member(holder, "Method") == "no-args"
    assert get_com_member(holder, "Method", 42) == 42
