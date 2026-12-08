from functools import wraps


def sensitive_rq_data(*keys):
    """
    Retained for compatibility with applications that mark request body fields as sensitive.

    The exception handler no longer logs request bodies, so these annotations are not currently
    consumed by rest_framework_simplify.
    """
    def decorator(func):
        @wraps(func)
        def inner(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as ex:
                ex._sensitive_rq_data_keys = keys
                raise
        return inner
    return decorator


def sensitive_rq_query_params(*keys):
    """
    Retained for compatibility with applications that mark query parameters as sensitive.

    The exception handler no longer logs query parameters, so these annotations are not currently
    consumed by rest_framework_simplify.
    """
    def decorator(func):
        @wraps(func)
        def inner(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as ex:
                ex._sensitive_rq_query_params = keys
                raise
        return inner
    return decorator
