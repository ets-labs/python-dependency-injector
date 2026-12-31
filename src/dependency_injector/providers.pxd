"""Providers module."""

from asyncio import (
    CancelledError,
    Future,
    ensure_future,
    gather,
    get_event_loop,
    get_running_loop,
)
from functools import partial
from cpython.dict cimport PyDict_SetItem
from cpython.list cimport PyList_Append
from cpython.tuple cimport PyTuple_Size

cimport cython


cdef int ASYNC_MODE_UNDEFINED
cdef int ASYNC_MODE_ENABLED
cdef int ASYNC_MODE_DISABLED

cdef set __iscoroutine_typecache
cdef tuple __COROUTINE_TYPES

cdef extern from *:
    """
    static inline PyObject *type_name(PyObject *obj) {
        return PyType_GetName(Py_TYPE(obj));
    }
    static inline PyObject *type_qualname(PyObject *obj) {
        return PyType_GetQualName(Py_TYPE(obj));
    }
    """
    str type_name(object obj)
    str type_qualname(object obj)


cdef inline str type_fullname(object obj):
    # TODO: use PyType_GetFullyQualifiedName when python<3.13 EOLs
    cls = obj.__class__
    return f"{cls.__module__}.{cls.__name__}"


@cython.final
@cython.internal
cdef class PositionalInjectionsTracker:
    cdef tuple[PositionalInjection, ...] injections
    cdef tuple get(self)
    cdef bint add(self, tuple args) except -1
    cdef bint set(self, tuple args) except -1
    cdef bint clear(self) noexcept


@cython.final
@cython.internal
cdef class NamedInjectionsTracker:
    cdef tuple[NamedInjection, ...] injections
    cdef dict get(self)
    cdef bint add(self, dict kwargs) except -1
    cdef bint set(self, dict kwargs) except -1
    cdef bint clear(self) noexcept


# Base providers
cdef class Provider:
    cdef tuple _overridden
    cdef Provider _last_overriding
    cdef tuple _overrides
    cdef int _async_mode

    cpdef bint is_async_mode_enabled(self)
    cpdef bint is_async_mode_disabled(self)
    cpdef bint is_async_mode_undefined(self)

    cpdef object _provide(self, tuple args, dict kwargs)
    cpdef void _copy_overridings(self, Provider copied, dict memo)


cdef class Object(Provider):
    cdef object _provides

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class Self(Provider):
    cdef object _container
    cdef tuple _alt_names


cdef class Delegate(Provider):
    cdef object _provides

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class Aggregate(Provider):
    cdef dict _providers

    cdef Provider __get_provider(self, object provider_name)


cdef class Dependency(Provider):
    cdef object _instance_of
    cdef object _default
    cdef object _parent


cdef class ExternalDependency(Dependency):
    pass


cdef class DependenciesContainer(Object):
    cdef dict _providers
    cdef object _parent

    cpdef object _override_providers(self, object container)


# Callable providers
cdef class Callable(Provider):
    cdef object _provides

    cdef PositionalInjectionsTracker _args
    cdef NamedInjectionsTracker _kwargs

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class DelegatedCallable(Callable):
    pass


cdef class AbstractCallable(Callable):
    cpdef object _provide(self, tuple args, dict kwargs)


cdef class CallableDelegate(Delegate):
    pass


# Coroutine providers
cdef class Coroutine(Callable):
    pass


cdef class DelegatedCoroutine(Coroutine):
    pass


cdef class AbstractCoroutine(Coroutine):
    cpdef object _provide(self, tuple args, dict kwargs)


cdef class CoroutineDelegate(Delegate):
    pass


# Configuration providers
cdef class ConfigurationOption(Provider):
    cdef tuple _name
    cdef Configuration _root
    cdef dict _children
    cdef bint _required
    cdef object _required_option
    cdef object _cache


cdef class TypedConfigurationOption(Callable):
    pass


cdef class Configuration(Object):
    cdef str _name
    cdef bint __strict
    cdef dict _children
    cdef list _ini_files
    cdef list _yaml_files
    cdef list _json_files
    cdef list _pydantic_settings
    cdef object __weakref__


# Factory providers
cdef class Factory(Provider):
    cdef Callable _instantiator

    cdef NamedInjectionsTracker _attributes

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class DelegatedFactory(Factory):
    pass


cdef class AbstractFactory(Factory):
    cpdef object _provide(self, tuple args, dict kwargs)


cdef class FactoryDelegate(Delegate):
    pass


cdef class FactoryAggregate(Aggregate):
    pass


# Singleton providers
cdef class BaseSingleton(Provider):
    cdef Factory _instantiator
    cdef object _storage


cdef class Singleton(BaseSingleton):

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class DelegatedSingleton(Singleton):
    pass


cdef class ThreadSafeSingleton(BaseSingleton):
    cdef object _storage_lock

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class DelegatedThreadSafeSingleton(ThreadSafeSingleton):
    pass


cdef class ThreadLocalSingleton(BaseSingleton):

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class ContextLocalSingleton(BaseSingleton):

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class DelegatedThreadLocalSingleton(ThreadLocalSingleton):
    pass


cdef class AbstractSingleton(BaseSingleton):
    pass


cdef class SingletonDelegate(Delegate):
    pass


# Miscellaneous providers

cdef class List(Provider):
    cdef PositionalInjectionsTracker _args

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class Dict(Provider):
    cdef NamedInjectionsTracker _kwargs

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class ResourceState:
    cdef object resource
    cdef object shutdowner
    cdef bint shutdowner_is_async
    cdef bint is_async
    cdef bint async_done

    cdef void from_coro(self, coro, error_callback)
    cdef void from_async_context_manager(self, acm, error_callback)
    cdef object from_context_manager(self, cm, error_callback)


cdef class BaseResource(Provider):
    cdef object _provides

    cdef PositionalInjectionsTracker _args
    cdef NamedInjectionsTracker _kwargs

    cpdef object _provide(self, tuple args, dict kwargs)
    cdef void set_state(self, ResourceState state)
    cdef ResourceState get_state(self)


cdef class Resource(BaseResource):
    cdef ResourceState _state


cdef class ContextLocalResource(BaseResource):
    cdef object _cvar


cdef class Container(Provider):
    cdef object _container_cls
    cdef dict _overriding_providers
    cdef object _container
    cdef object _parent

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class Selector(Provider):
    cdef object _selector
    cdef dict _providers

    cpdef object _provide(self, tuple args, dict kwargs)

# Provided instance

cdef class ProvidedInstance(Provider):
    cdef object _provides

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class AttributeGetter(Provider):
    cdef object _provides
    cdef object _name

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class ItemGetter(Provider):
    cdef object _provides
    cdef object _name

    cpdef object _provide(self, tuple args, dict kwargs)


cdef class MethodCaller(Provider):
    cdef object _provides
    cdef PositionalInjectionsTracker _args
    cdef NamedInjectionsTracker _kwargs

    cpdef object _provide(self, tuple args, dict kwargs)


# Injections
@cython.internal
cdef class Injection:
    cdef object _value
    cdef int _is_provider
    cdef int _is_delegated
    cdef int _call


@cython.final
@cython.internal
cdef class PositionalInjection(Injection):
    pass


@cython.final
@cython.internal
cdef class NamedInjection(Injection):
    cdef object _name


# Utils
cdef class OverridingContext:
    cdef Provider _overridden
    cdef Provider _overriding


cdef class BaseSingletonResetContext:
    cdef object _singleton


cdef class SingletonResetContext(BaseSingletonResetContext):
    pass


cdef class SingletonFullResetContext(BaseSingletonResetContext):
    pass


cdef object CLASS_TYPES


cpdef bint is_provider(object instance)


cpdef object ensure_is_provider(object instance)


cpdef bint is_delegated(object instance)


cpdef str represent_provider(object provider, object provides)


cpdef bint is_container_instance(object instance)


cpdef bint is_container_class(object instance)


cpdef object deepcopy(object instance, dict memo=*)


# Inline helper functions
cdef inline object __get_name(NamedInjection self):
    return self._name


cdef inline object __get_value(Injection self):
    if self._call == 0:
        return self._value
    return self._value()


cdef inline object __get_value_kwargs(Injection self, dict kwargs):
    if self._call == 0:
        return self._value
    return self._value(**kwargs)


cdef inline tuple __separate_prefixed_kwargs(dict kwargs):
    cdef dict plain_kwargs = {}
    cdef dict prefixed_kwargs = {}

    for key, value in kwargs.items():
        if "__" not in key:
            plain_kwargs[key] = value
            continue

        index = key.index("__")
        prefix, name = key[:index], key[index+2:]

        if prefix not in prefixed_kwargs:
            prefixed_kwargs[prefix] = {}
        prefixed_kwargs[prefix][name] = value

    return plain_kwargs, prefixed_kwargs


@cython.boundscheck(False)
@cython.wraparound(False)
cdef inline object __provide_positional_args(
        tuple args,
        tuple inj_args,
        int async_mode,
):
    cdef Py_ssize_t inj_args_len = PyTuple_Size(inj_args)
    cdef Py_ssize_t future_args_len = 0
    cdef list positional_args
    cdef list future_args
    cdef PositionalInjection injection
    cdef object value

    if inj_args_len == 0:
        return args

    positional_args = []

    for index in range(inj_args_len):
        injection = <PositionalInjection>inj_args[index]
        value = __get_value(injection)

        PyList_Append(positional_args, value)

        if async_mode != ASYNC_MODE_DISABLED and __is_future_or_coroutine(value):
            p = (index, value)

            if future_args_len == 0:
                future_args = [p]
            else:
                PyList_Append(future_args, p)

            future_args_len += 1

    positional_args.extend(args)

    if future_args_len > 0:
        return __combine_future_injections(positional_args, future_args)

    return positional_args


@cython.boundscheck(False)
@cython.wraparound(False)
cdef inline object __provide_keyword_args(
        dict kwargs,
        tuple inj_kwargs,
        int async_mode,
):
    cdef Py_ssize_t index
    cdef Py_ssize_t inj_kwargs_len = PyTuple_Size(inj_kwargs)
    cdef Py_ssize_t future_kwargs_len = 0
    cdef object name
    cdef object value
    cdef dict prefixed
    cdef list future_kwargs
    cdef NamedInjection kw_injection

    if len(kwargs) == 0:
        for index in range(inj_kwargs_len):
            kw_injection = <NamedInjection>inj_kwargs[index]
            name = __get_name(kw_injection)
            value = __get_value(kw_injection)

            PyDict_SetItem(kwargs, name, value)

            if async_mode != ASYNC_MODE_DISABLED and __is_future_or_coroutine(value):
                p = (name, value)

                if future_kwargs_len == 0:
                    future_kwargs = [p]
                else:
                    PyList_Append(future_kwargs, p)

                future_kwargs_len += 1
    else:
        kwargs, prefixed = __separate_prefixed_kwargs(kwargs)

        for index in range(inj_kwargs_len):
            kw_injection = <NamedInjection>inj_kwargs[index]
            name = __get_name(kw_injection)

            if name in kwargs:
                continue

            if name in prefixed:
                value = __get_value_kwargs(kw_injection, prefixed[name])
            else:
                value = __get_value(kw_injection)

            PyDict_SetItem(kwargs, name, value)

            if async_mode != ASYNC_MODE_DISABLED and __is_future_or_coroutine(value):
                p = (name, value)

                if future_kwargs_len == 0:
                    future_kwargs = [p]
                else:
                    PyList_Append(future_kwargs, p)

                future_kwargs_len += 1

    if future_kwargs_len > 0:
        return __combine_future_injections(kwargs, future_kwargs)

    return kwargs


cdef inline object __combine_future_injections(object injections, list future_injections):
    future_result = Future()

    injections_ready = gather(*[value for _, value in future_injections])
    future_result.add_done_callback(partial(__cancel_future, injections_ready))
    injections_ready.add_done_callback(
        partial(
            __async_prepare_args_kwargs_callback,
            future_result,
            injections,
            future_injections,
        ),
    )
    return future_result


cdef inline void __async_prepare_args_kwargs_callback(
        object future_result,
        object args,
        object future_args_kwargs,
        object future,
):
    if __propagate_cancellation(future_result, future):
        return

    try:
        result = future.result()
        for value, (key, _) in zip(result, future_args_kwargs):
            args[key] = value
    except Exception as exception:
        future_result.set_exception(exception)
    else:
        future_result.set_result(args)


@cython.boundscheck(False)
@cython.wraparound(False)
cdef inline object __provide_attributes(tuple attributes):
    cdef Py_ssize_t attributes_len = len(attributes)

    if attributes_len == 0:
        return {}

    cdef Py_ssize_t index
    cdef NamedInjection attr_injection
    cdef dict attribute_injections = {}
    cdef list future_attributes = []

    for index in range(attributes_len):
        attr_injection = <NamedInjection>attributes[index]
        name = __get_name(attr_injection)
        value = __get_value(attr_injection)
        attribute_injections[name] = value
        if __is_future_or_coroutine(value):
            future_attributes.append((name, value))

    if future_attributes:
        return __combine_future_injections(attribute_injections, future_attributes)

    return attribute_injections


cdef inline object __async_inject_attributes(future_instance, future_attributes):
    future_result = Future()

    attributes_ready = gather(future_instance, future_attributes)
    future_result.add_done_callback(partial(__cancel_future, attributes_ready))
    attributes_ready.add_done_callback(
        partial(
            __async_inject_attributes_callback,
            future_result,
        ),
    )
    return future_result


cdef inline void __async_inject_attributes_callback(object future_result, object future):
    if __propagate_cancellation(future_result, future):
        return

    try:
        instance, attributes = future.result()

        for name, value in attributes.items():
            setattr(instance, name, value)
    except Exception as exception:
        future_result.set_exception(exception)
    else:
        future_result.set_result(instance)


cdef inline void __inject_attributes(object instance, dict attributes):
    for name, value in attributes.items():
        setattr(instance, name, value)


cdef inline object __call(
        object call,
        tuple context_args,
        tuple injection_args,
        dict context_kwargs,
        tuple injection_kwargs,
        int async_mode,
):
    cdef object args = __provide_positional_args(
        context_args,
        injection_args,
        async_mode,
    )
    cdef object kwargs = __provide_keyword_args(
        context_kwargs,
        injection_kwargs,
        async_mode,
    )

    if async_mode == ASYNC_MODE_DISABLED:
        return call(*args, **kwargs)

    cdef bint is_future_args = __is_future_or_coroutine(args)
    cdef bint is_future_kwargs = __is_future_or_coroutine(kwargs)

    if is_future_args or is_future_kwargs:
        future_args = args if is_future_args else __future_result(args)
        future_kwargs = kwargs if is_future_kwargs else __future_result(kwargs)

        future_result = Future()

        args_kwargs_ready = gather(future_args, future_kwargs)
        future_result.add_done_callback(partial(__cancel_future, args_kwargs_ready))
        args_kwargs_ready.add_done_callback(
            partial(
                __async_call_callback,
                future_result,
                call,
            ),
        )
        return future_result

    return call(*args, **kwargs)


cdef inline void __async_call_callback(object future_result, object call, object future):
    if __propagate_cancellation(future_result, future):
        return

    try:
        args, kwargs = future.result()
        result = call(*args, **kwargs)
    except Exception as exception:
        future_result.set_exception(exception)
    else:
        if __is_future_or_coroutine(result):
            result = ensure_future(result)
            future_result.add_done_callback(partial(__cancel_future, result))
            result.add_done_callback(partial(__async_result_callback, future_result))
            return
        future_result.set_result(result)


cdef inline object __async_result_callback(object future_result, object future):
    if __propagate_cancellation(future_result, future):
        return

    try:
        result = future.result()
    except Exception as exception:
        future_result.set_exception(exception)
    else:
        future_result.set_result(result)


cdef inline void __cancel_future(object source, object result):
    if result.cancelled():
        source.cancel()


cdef inline bint __propagate_cancellation(object result, object source) except -1:
    if source.cancelled() or isinstance(source.exception(), CancelledError):
        result.cancel()
        return True

    return result.done()


cdef inline object __callable_call(Callable self, tuple args, dict kwargs, ):
    return __call(
        self._provides,
        args,
        self._args.injections,
        kwargs,
        self._kwargs.injections,
        self._async_mode,
    )


cdef inline object __factory_call(Factory self, tuple args, dict kwargs):
    cdef object instance
    instance = __call(
        self._instantiator._provides,
        args,
        self._instantiator._args.injections,
        kwargs,
        self._instantiator._kwargs.injections,
        self._async_mode,
    )

    if self._attributes.injections:
        attributes = __provide_attributes(self._attributes.injections)

        is_future_instance = __is_future_or_coroutine(instance)
        is_future_attributes = __is_future_or_coroutine(attributes)

        if is_future_instance or is_future_attributes:
            future_instance = instance if is_future_instance else __future_result(instance)
            future_attributes = attributes if is_future_attributes else __future_result(attributes)
            return __async_inject_attributes(future_instance, future_attributes)

        __inject_attributes(instance, attributes)

    return instance


cdef inline bint __is_future_or_coroutine(object instance):
    return __isfuture(instance) or __iscoroutine(instance)


cdef inline bint __isfuture(object obj):
    return hasattr(obj.__class__, "_asyncio_future_blocking") and obj._asyncio_future_blocking is not None


cdef inline bint __iscoroutine(object obj):
    if type(obj) in __iscoroutine_typecache:
        return True

    if isinstance(obj, __COROUTINE_TYPES):
        # Just in case we don't want to cache more than 100
        # positive types.  That shouldn't ever happen, unless
        # someone stressing the system on purpose.
        if len(__iscoroutine_typecache) < 100:
            __iscoroutine_typecache.add(type(obj))
        return True
    else:
        return False


cdef inline object __future_result(object instance):
    future_result = Future()
    future_result.set_result(instance)
    return future_result


cdef class NullAwaitable:
    pass


cdef NullAwaitable NULL_AWAITABLE
