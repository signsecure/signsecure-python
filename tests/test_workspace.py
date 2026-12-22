import unittest
from unittest.mock import patch
from urllib.error import URLError

from signsecure import SignSecureClient
from signsecure.config import ConfigurationError
from signsecure.errors import NetworkError, RateLimitError, ServerError
from signsecure.errors import TimeoutError as RequestTimeoutError
from signsecure.models import CreateEnvelopeFromTemplateRequest

WORKSPACE = "X-SignSecure-Workspace-Id"
BASE = "https://api.example.test/api/v1"


class WorkspaceTest(unittest.TestCase):
    def test_authentication_and_retries(self):
        client = SignSecureClient(
            api_key="test",
            base_url=BASE,
            workspace_id="slug:acme",
            default_headers={WORKSPACE.lower(): "old", "x-api-key": "old"},
        )
        unavailable = (503, b"{}", {})
        quota = (403, b'{"message":"API key usage limit exceeded"}', {})
        responses = [unavailable, (200, b"{}", {}), unavailable, quota]
        with patch.object(client.transport, "_send_once", side_effect=responses) as send:
            with patch("signsecure.transport.time.sleep"):
                client.health.check()
                with self.assertRaises(ServerError):
                    client.templates.create_envelope(
                        "tpl", CreateEnvelopeFromTemplateRequest("Offer", [])
                    )
                with self.assertRaises(RateLimitError) as quota_error:
                    client.health.info()
                self.assertFalse(quota_error.exception.retryable)
                self.assertTrue(RateLimitError("Wait", status_code=429).retryable)

        self.assertEqual(send.call_count, 4)
        for attempt in send.call_args_list[:2]:
            self.assertEqual(attempt.kwargs["url"], BASE + "/health")
            headers = {key.lower() for key in attempt.kwargs["headers"]}
            self.assertFalse(headers & {"authorization", WORKSPACE.lower(), "x-api-key"})

        post = send.call_args_list[2].kwargs
        self.assertEqual(post["url"], BASE + "/templates/tpl/documents")
        self.assertEqual(post["method"], "POST")
        self.assertEqual(post["headers"][WORKSPACE], "slug:acme")
        self.assertEqual(post["headers"]["Authorization"], "Bearer test")

    def test_header_fallback_and_storage_upload(self):
        client = SignSecureClient(api_key="test", default_headers={WORKSPACE.lower(): "personal"})
        with patch.object(client.transport, "_send_once", return_value=(200, b"{}", {})) as send:
            client.health.info()
        self.assertEqual(send.call_args.kwargs["headers"][WORKSPACE], "personal")
        with patch.object(client.transport._opener, "open") as upload:
            upload.return_value.__enter__.return_value.getcode.return_value = 204
            client.transport.upload_file("https://storage.example.test", {}, b"pdf")
        headers = {key.lower() for key in upload.call_args.args[0].headers}
        self.assertFalse(headers & {"authorization", WORKSPACE.lower()})

    def test_network_failures_only_retry_gets(self):
        client = SignSecureClient(api_key="test", base_url=BASE, max_retries=1)
        for cause, expected in (
            (TimeoutError("timeout"), RequestTimeoutError),
            (URLError(TimeoutError("timeout")), RequestTimeoutError),
            (URLError("offline"), NetworkError),
            (ConnectionResetError("closed"), NetworkError),
        ):
            with self.subTest(cause=cause), patch.object(
                client.transport._opener, "open", side_effect=cause
            ) as send, patch("signsecure.transport.time.sleep") as sleep:
                with self.assertRaises(expected):
                    client.health.check()
                self.assertEqual(send.call_count, 2)
                with self.assertRaises(expected):
                    client.transport.request_json("POST", "/envelopes", body={})
                self.assertEqual(send.call_count, 3)
                with self.assertRaises(expected):
                    client.transport.upload_file("https://storage.example.test", {}, b"pdf")
                self.assertEqual(send.call_count, 4)
                sleep.assert_called_once()

    def test_retry_after_is_case_insensitive(self):
        client = SignSecureClient(api_key="test", base_url=BASE, max_retries=1)
        for header in ("Retry-After", "retry-after"):
            with self.subTest(header=header), patch.object(
                client.transport._opener, "open"
            ) as send, patch("signsecure.transport.time.sleep") as sleep:
                response = send.return_value.__enter__.return_value
                response.headers = {header: "10"}
                response.getcode.side_effect = [429, 200]
                response.read.return_value = b"{}"
                client.health.check()
                sleep.assert_called_once_with(10)
                self.assertEqual(send.call_count, 2)

    def test_invalid_selectors(self):
        for selector in ("", " ", "slug:", "a\r\nb", "a,b"):
            with self.subTest(selector=selector), self.assertRaises(ConfigurationError):
                SignSecureClient(api_key="test", workspace_id=selector)
