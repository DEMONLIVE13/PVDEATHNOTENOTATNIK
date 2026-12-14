import json
import socket
import unittest
from unittest.mock import patch, MagicMock
from notatnik.assistant import LocalNoteAssistant, AIError
from notatnik.config import AIConfig


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.patcher = patch('notatnik.assistant.http.client.HTTPConnection')
        self.factory = self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.connection = self.factory.return_value
        self.response = self.connection.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = json.dumps({'done': True, 'message': {'content': '  Krótki wynik  '}}).encode()
        self.assistant = LocalNoteAssistant(AIConfig())

    def test_request_and_response(self):
        self.assertEqual(self.assistant.summarize("Zażółć O'Brien"), 'Krótki wynik')
        self.factory.assert_called_with('127.0.0.1', 11434, timeout=60)
        args = self.connection.request.call_args.args
        self.assertEqual(args[:2], ('POST', '/api/chat'))
        data = json.loads(args[2])
        self.assertFalse(data['stream'])
        self.assertEqual(data['options']['num_ctx'], 4096)
        self.assertIn("Zażółć O'Brien", data['messages'][1]['content'])
        self.connection.close.assert_called_once()

    def test_unavailable_server(self):
        self.connection.request.side_effect = ConnectionRefusedError()
        with self.assertRaisesRegex(AIError, 'ollama serve'):
            self.assistant.summarize('Treść')
        self.connection.close.assert_called_once()

    def test_missing_model(self):
        self.response.status = 404
        with self.assertRaisesRegex(AIError, 'ollama pull qwen3:0.6b'):
            self.assistant.summarize('Treść')

    def test_server_error(self):
        self.response.status = 500
        with self.assertRaisesRegex(AIError, 'HTTP 500'):
            self.assistant.summarize('Treść')

    def test_timeout(self):
        self.connection.getresponse.side_effect = socket.timeout()
        with self.assertRaisesRegex(AIError, 'czas oczekiwania'):
            self.assistant.summarize('Treść')

    def test_malformed_and_empty_responses(self):
        values = [b'not json', b'\xff', b'[]', b'{}', b'{"done":true,"message":null}', b'{"done":false,"message":{"content":"text"}}', b'{"done":true,"message":{"content":42}}', b'{"done":true,"message":{"content":"  "}}']
        for raw in values:
            with self.subTest(raw=raw):
                self.response.read.return_value = raw
                with self.assertRaises(AIError): self.assistant.summarize('Treść')

    def test_response_limits(self):
        self.response.read.return_value = b'x' * 1_000_001
        with self.assertRaises(AIError): self.assistant.summarize('Treść')
        self.response.read.return_value = json.dumps({'done': True, 'message': {'content': 'x' * 10001}}).encode()
        with self.assertRaises(AIError): self.assistant.summarize('Treść')

    def test_input_limits(self):
        for text in [' ', 'x' * 2801, 'ą' * 1401]:
            with self.assertRaises(AIError): self.assistant.summarize(text)
        self.connection.request.assert_not_called()

    def test_config_validation(self):
        for timeout in [0, -1, float('nan'), float('inf'), True, '60', 601]:
            with self.subTest(timeout=timeout):
                with self.assertRaises(ValueError): AIConfig(timeout_seconds=timeout)
        for model in ['', ' ', 'model:cloud']:
            with self.assertRaises(ValueError): AIConfig(model=model)
