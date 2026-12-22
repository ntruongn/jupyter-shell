import socket
import unittest
from unittest.mock import patch

from jupyter_shell import server_urls


class ServerUrlsTest(unittest.TestCase):
    url = 'http://master.iec:5173/sessions/example/lab'

    def test_private_hostname(self):
        with patch('socket.getaddrinfo', return_value=[(2, 1, 6, '', ('192.168.50.171', 5173))]):
            self.assertEqual(server_urls(self.url, True), (
                'http://master.iec:5173/sessions/example',
                'http://192.168.50.171:5173/sessions/example'))

    def test_mixed_dns(self):
        records = [(2, 1, 6, '', (ip, 5173)) for ip in ('10.0.0.1', '203.0.113.2')]
        with patch('socket.getaddrinfo', return_value=records):
            with self.assertRaisesRegex(ValueError, 'private LAN'):
                server_urls(self.url, True)

    def test_unresolved(self):
        with patch('socket.getaddrinfo', side_effect=socket.gaierror()):
            with self.assertRaisesRegex(ValueError, 'Cannot resolve master.iec'):
                server_urls(self.url, True)

    def test_http_requires_opt_in(self):
        with self.assertRaisesRegex(ValueError, 'HTTPS required'):
            server_urls(self.url)

    def test_literals(self):
        for url in ('https://example.org', 'http://localhost:8888', 'http://172.16.0.1'):
            self.assertEqual(server_urls(url, True), (url, url))
        with self.assertRaisesRegex(ValueError, 'private LAN'):
            server_urls('http://203.0.113.2', True)
