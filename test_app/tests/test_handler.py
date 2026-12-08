import logging
import unittest
import unittest.mock

from django.http import Http404
from django.core.exceptions import PermissionDenied
from rest_framework.test import APIClient
from rest_framework import exceptions, status

from rest_framework_simplify.decorators import sensitive_rq_data, sensitive_rq_query_params
from rest_framework_simplify.exceptions import SimplifyAPIException
from rest_framework_simplify.handler import REDACT_MESSAGE


class SensitiveRequestDecoratorCompatibilityTests(unittest.TestCase):

    def test_redact_message_remains_available(self):
        self.assertEqual(
            REDACT_MESSAGE,
            '**Redacted by rest_framework_simplify.handler.exception_handler**',
        )

    def test_sensitive_rq_data_preserves_exception(self):
        expected = Exception('test exception')

        @sensitive_rq_data('password')
        def wrapped():
            raise expected

        with self.assertRaises(Exception) as raised:
            wrapped()

        self.assertIs(raised.exception, expected)
        self.assertEqual(raised.exception._sensitive_rq_data_keys, ('password',))

    def test_sensitive_rq_query_params_preserves_exception(self):
        expected = Exception('test exception')

        @sensitive_rq_query_params('token')
        def wrapped():
            raise expected

        with self.assertRaises(Exception) as raised:
            wrapped()

        self.assertIs(raised.exception, expected)
        self.assertEqual(raised.exception._sensitive_rq_query_params, ('token',))


@unittest.mock.patch('test_app.views.ThrowHandler.post')
class ThrowHandlerTests(unittest.TestCase):

    def setUp(self):
        self.api_client = APIClient()

    def test_basic_exception(self, mock_post):
        # arrange
        mock_post.side_effect = Exception('random exception')

        # act
        res = self.api_client.post('/throws')

        # assert
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(res.data['errorMessage'], exceptions.APIException.default_detail)

    def test_coerce_django_404(self, mock_post):
        # arrange
        mock_post.side_effect = Http404('custom message')

        # act
        res = self.api_client.post('/throws')

        # assert
        self.assertEqual(res.status_code, exceptions.NotFound.status_code)
        self.assertEqual(res.data['errorMessage'], exceptions.NotFound.default_detail)

    def test_coerce_django_permission_denied(self, mock_post):
        # arrange
        mock_post.side_effect = PermissionDenied('custom message')

        # act
        res = self.api_client.post('/throws')

        # assert
        self.assertEqual(res.status_code, exceptions.PermissionDenied.status_code)
        self.assertEqual(res.data['errorMessage'], exceptions.PermissionDenied.default_detail)

    def test_permission_denied_error_message(self, mock_post):
        # arrange
        mock_post.side_effect = exceptions.PermissionDenied('custom message')

        # act
        res = self.api_client.post('/throws')

        # assert
        self.assertEqual(res.status_code, exceptions.PermissionDenied.status_code)
        self.assertEqual(res.data['errorMessage'], exceptions.PermissionDenied.default_detail)

    def test_custom_exception(self, mock_post):
        # arrange
        class FooException(exceptions.APIException):
            status_code = status.HTTP_418_IM_A_TEAPOT
            default_detail = 'FooException occurred'
        mock_post.side_effect = FooException()

        # act
        res = self.api_client.post('/throws')

        # assert
        self.assertEqual(res.status_code, FooException.status_code)
        self.assertEqual(res.data['errorMessage'], FooException.default_detail)

    def test_simplify_api_exception(self, mock_post):
        # arrange
        m = 'gud error'
        mock_post.side_effect = SimplifyAPIException(m, status.HTTP_418_IM_A_TEAPOT)

        # act
        res = self.api_client.post('/throws')

        # assert
        self.assertEqual(res.status_code, status.HTTP_418_IM_A_TEAPOT)
        self.assertEqual(res.data['errorMessage'], m)

    def test_exceptions_log(self, mock_post):
        # arrange
        arg = 'custom message'
        mock_exc = exceptions.ValidationError(arg)
        mock_post.side_effect = mock_exc
        logger = logging.getLogger('rest-framework-simplify-exception')
        with unittest.mock.patch.object(logger, 'exception') as mock_log:
            # act
            res = self.api_client.post('/throws?foo=bar', {'baz': 'qux'})

            # assert
            self.assertTrue(mock_log.called)
            error_message = mock_log.call_args[0][0]
            extra = mock_log.call_args[1]['extra']
            self.assertEqual(error_message, mock_exc.default_detail)
            self.assertNotIn('query_params', extra)
            self.assertNotIn('request_data', extra)
            self.assertEqual(extra['method'], 'POST')
            self.assertEqual(extra['endpoint'], '/throws')
            self.assertEqual(extra['status_code'], res.status_code)
            self.assertEqual(extra['exception_type'], arg)
            self.assertEqual(extra['exception_detail'], mock_exc.detail)

