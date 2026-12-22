import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from signsecure.config import ClientConfig, ConfigurationError, DEFAULT_BASE_URL
from signsecure.path_segments import encode_path_segment
from signsecure.transport import Transport


class PathSegmentTests(unittest.TestCase):
    def test_encode_and_reject_unsafe_segments(self):
        self.assertEqual(encode_path_segment("a/b ?"), "a%2Fb%20%3F")
        for value in ("", " \t", ".", "..", "a\rb", "a\nb", "a\0b"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                encode_path_segment(value)
        with self.assertRaises(TypeError):
            encode_path_segment(12)  # type: ignore[arg-type]


class TransportSecurityTests(unittest.TestCase):
    def setUp(self):
        self.transport = Transport(ClientConfig(api_key="test", base_url=DEFAULT_BASE_URL))

    def test_default_opener_registers_only_http_handlers(self):
        handlers = {type(handler).__name__ for handler in self.transport._opener.handlers}
        self.assertEqual(handlers, {"HTTPHandler", "HTTPSHandler"})

    def test_default_production_base_url(self):
        self.assertEqual(DEFAULT_BASE_URL, "https://api.signpad.signsecure.in/api/v1")

    def test_non_http_schemes_are_rejected(self):
        with self.assertRaises(ConfigurationError):
            self.transport._send_once(method="GET", url="file:///etc/passwd", data=None, headers={})
        with self.assertRaises(ConfigurationError):
            self.transport.upload_file("ftp://example.test/file", {}, b"data")

    def test_redirect_is_returned_without_following(self):
        paths = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                paths.append(self.path)
                if self.path == "/redirect":
                    self.send_response(302)
                    self.send_header("Location", "/target")
                    self.end_headers()
                else:
                    self.send_response(200)
                    self.end_headers()

            def log_message(self, *_args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            status, _body, _headers = self.transport._send_once(
                method="GET",
                url=f"http://127.0.0.1:{server.server_port}/redirect",
                data=None,
                headers={"Authorization": "Bearer secret"},
            )
            self.assertEqual(status, 302)
            self.assertEqual(paths, ["/redirect"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_multipart_parameters_cannot_inject_headers(self):
        payload = self.transport._encode_multipart(
            "boundary", {"field\r\nX-Evil: yes\"\\": "value"}, b"data",
            "C:\\tmp\\a\r\nX-Evil: yes\".pdf", "application/pdf",
        )
        self.assertNotIn(b"\r\nX-Evil:", payload)
        self.assertIn(b'filename="aX-Evil: yes\\\".pdf"', payload)
        with self.assertRaises(ValueError):
            self.transport._encode_multipart("b", {}, b"x", "a.pdf", "application/pdf\r\nX:y")


if __name__ == "__main__":
    unittest.main()
