"""Shared argument injection behavior across providers."""

from copy import deepcopy
from weakref import ref

from pytest import mark

from dependency_injector import providers


@mark.parametrize(
    "tracker_cls",
    [providers.PositionalInjectionsTracker, providers.NamedInjectionsTracker],
)
class TestDeepcopy:
    def test_with_memo(self, tracker_cls):
        tracker = tracker_cls()
        memo = {}

        copied = deepcopy(tracker, memo)

        assert copied is not tracker
        assert type(copied) is tracker_cls
        assert memo[id(tracker)] is copied
        assert deepcopy(tracker, memo) is copied
        assert tracker.__deepcopy__(memo) is copied

    def test_without_memo(self, tracker_cls):
        tracker = tracker_cls()
        copies = deepcopy([tracker, tracker])

        assert copies[0] is copies[1]


def test_positional_refs_ok():
    class Value:
        pass

    value = Value()
    reference = ref(value)
    provider = providers.List(value, value)
    snapshot = provider.args

    provider.clear_args()

    del value

    assert snapshot[0] is snapshot[1] is reference()

    del snapshot

    assert reference() is None


@mark.parametrize(
    "provider_cls",
    [
        providers.Callable,
        providers.Factory,
        providers.Singleton,
        providers.Resource,
        providers.ContextLocalResource,
    ],
)
def test_args_lifecycle(provider_cls):
    dependency = providers.Object(1)
    provider = provider_cls(dict, dependency, value=dependency)
    args_snapshot = provider.args
    kwargs_snapshot = provider.kwargs

    assert provider.add_args(2).add_kwargs(value=3, extra=4) is provider
    assert provider.args == (dependency, 2)
    assert provider.kwargs == {"value": 3, "extra": 4}

    assert args_snapshot == (dependency,)
    assert kwargs_snapshot == {"value": dependency}

    assert provider.set_args(5).set_kwargs(value=6) is provider
    assert provider.args == (5,)
    assert provider.kwargs == {"value": 6}
    assert provider.clear_args().clear_kwargs() is provider
    assert provider.args == ()
    assert provider.kwargs == {}


def test_dict_kwargs_precedence():
    provider = providers.Dict({"value": 1}, value=2)

    assert provider.kwargs == {"value": 2}


def test_empty_kwargs():
    provider = providers.Dict(value=1)

    provider.add_kwargs()

    assert provider.kwargs == {"value": 1}

    provider.set_kwargs()

    assert provider.kwargs == {}


def test_empty_args():
    provider = providers.List(1, 2, 3)

    provider.add_args()

    assert provider.args == (1, 2, 3)

    provider.set_args()

    assert provider.args == ()
