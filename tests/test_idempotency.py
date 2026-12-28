import unittest
from unittest.mock import patch

from sign_pad import RecipientInput, SignatureMethod, SignSecureClient
from sign_pad.config import ConfigurationError
from sign_pad.errors import ConflictError
from sign_pad.models import Recipient

OK = (200, b"{}", {})
KEY = "Idempotency-Key"


def keys(send):
    """The idempotency headers of each request, whatever their letter case."""
    return [
        [v for k, v in call.kwargs["headers"].items() if k.lower() == KEY.lower()]
        for call in send.call_args_list
    ]


class IdempotencyTest(unittest.TestCase):
    def test_key_goes_with_posts_only(self):
        client = SignSecureClient(
            api_key="test", workspace_id="slug:acme", default_headers={KEY.lower(): "old"}
        )
        once = client.with_idempotency_key("order-1042-send")
        with patch("sign_pad.transport.Transport._send_once", return_value=OK) as send:
            once.transport.request_json("POST", "/envelopes/env/send", body={})
            once.transport.request_json("PATCH", "/envelopes/env", body={})
            once.transport.request_json("GET", "/envelopes/env")
            client.transport.request_json("POST", "/envelopes/env/send", body={})
        self.assertEqual(keys(send), [["order-1042-send"], ["old"], ["old"], ["old"]])
        headers = send.call_args_list[0].kwargs["headers"]
        self.assertEqual(headers["Authorization"], "Bearer test")
        self.assertEqual(headers["X-SignSecure-Workspace-Id"], "slug:acme")
        self.assertIsNone(client.config.idempotency_key)

    def test_resources_use_the_key_and_a_write_is_sent_once(self):
        client = SignSecureClient(api_key="test")
        busy = (409, b'{"code":"IDEMPOTENCY_IN_PROGRESS","message":"Still running"}', {})
        with patch("sign_pad.transport.Transport._send_once", return_value=busy) as send:
            with self.assertRaises(ConflictError) as failure:
                client.with_idempotency_key("k").envelopes.send("env")
        self.assertEqual(failure.exception.code, "IDEMPOTENCY_IN_PROGRESS")
        self.assertEqual(keys(send), [["k"]])

    def test_key_is_never_sent_to_storage(self):
        client = SignSecureClient(api_key="test").with_idempotency_key("create-1")
        with patch.object(client.transport._opener, "open") as upload:
            upload.return_value.__enter__.return_value.getcode.return_value = 204
            client.transport.upload_file("https://storage.example.test", {}, b"pdf")
        self.assertNotIn(KEY.lower(), {k.lower() for k in upload.call_args.args[0].headers})

    def test_invalid_keys(self):
        client = SignSecureClient(api_key="test")
        for key in ("", " ", "a b", "a\r\nb", "a\n", "caf\u00e9", "x" * 256):
            with self.subTest(key=key), self.assertRaises(ConfigurationError):
                client.with_idempotency_key(key)
        client.with_idempotency_key("x" * 255)

    def test_signature_methods(self):
        choice = [SignatureMethod.AADHAAR_OTP, SignatureMethod.AADHAAR_BIOMETRIC]
        wire = ["aadhaar_otp", "aadhaar_biometric"]
        body = RecipientInput(
            name="Asha", signature_method=SignatureMethod.ALL, signature_methods=choice
        ).to_dict()
        self.assertEqual(body["signatureMethods"], wire)
        self.assertEqual(RecipientInput.from_dict(body).signature_methods, choice)
        self.assertNotIn("signatureMethods", RecipientInput(name="Asha").to_dict())
        data = {"id": "r", "signatureMethod": "all", "signatureMethods": [*wire, "newer"]}
        recipient = Recipient.from_dict(data)
        self.assertEqual(recipient.signature_methods, [*choice, "newer"])
        self.assertEqual(recipient.to_dict()["signatureMethods"], [*wire, "newer"])
        unlimited = Recipient.from_dict({"id": "r", "signatureMethods": None})
        self.assertIsNone(unlimited.signature_methods)
        self.assertNotIn("signatureMethods", unlimited.to_dict())


if __name__ == "__main__":
    unittest.main()
