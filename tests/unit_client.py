import unittest
from unittest import mock

import requests

from ipp_protocol import ipp
from ipp_protocol.datatypes import STR_CHARSET, STR_KEYWORD, STR_NAME
from ipp_protocol.enumerators import DelimTags, Operations, StatusCodes
from tests.utilities import encode_message


class FakeResponse:
	def __init__(self, content: bytes = b"", status_code: int = 200, headers: dict | None = None):
		self.content = content
		self.status_code = status_code
		self.headers = headers or {}


class FakeSession:
	def __init__(self, responses: list):
		self.responses = list(responses)
		self.calls = []

	def post(self, **kwargs):
		self.calls.append(kwargs)
		return self.responses.pop(0)


def success_response(identifier: int, groups: dict | None = None):
	groups = groups or {DelimTags.OPERATION_ATTRIBUTES: {"attributes-charset": STR_CHARSET("utf-8")}}

	return FakeResponse(encode_message((2, 0), StatusCodes.SUCCESSFUL_OK, identifier, groups))


class UnitClientConfig(unittest.TestCase):
	def test_configuration(self):
		client = ipp.Client(
			"ipps://printer.local/ipp/print",
			version = (1, 1),
			user_name = "user",
			user_agent = "agent",
			charset = "us-ascii",
			language = "de",
			timeout = 3,
			session = False,
			verify = False
		)

		self.assertEqual((client.ver_major, client.ver_minor), (1, 1))
		self.assertEqual(client.user_name, "user")
		self.assertEqual(client.user_agent, "agent")
		self.assertEqual(client.charset, "us-ascii")
		self.assertEqual(client.language, "de")
		self.assertEqual(client.timeout, 3)
		self.assertIs(client.verify, False)
		self.assertIsNone(client.session)

	def test_url_parsing(self):
		client = ipp.Client("ipps://printer.local:8631/ipp/print", session = False)

		self.assertEqual(client.url.scheme, "ipps")
		self.assertEqual(client.url.hostname, "printer.local")
		self.assertEqual(client.url.port, 8631)
		self.assertEqual(client.url.path, "/ipp/print")

	def test_http_url_mapping(self):
		cases = [
			("ipp://printer.local:631/ipp/print", "http://printer.local:631/ipp/print"),
			("ipps://printer.local:631/ipp/print", "https://printer.local:631/ipp/print"),
			("http://printer.local:631/ipp/print", "http://printer.local:631/ipp/print"),
			("https://printer.local:631/ipp/print", "https://printer.local:631/ipp/print")
		]

		for url, expected in cases:
			with self.subTest(url = url):
				client = ipp.Client(url, session = False)
				self.assertEqual(client._build_http_url(), expected)

	def test_http_url_invalid_scheme(self):
		client = ipp.Client("ftp://printer.local/ipp/print", session = False)

		with self.assertRaises(AssertionError):
			client._build_http_url()


class UnitClientRequest(unittest.TestCase):
	def setUp(self):
		self.client = ipp.Client("ipp://localhost:631/ipp/print", session = False)

	def test_build_request_defaults(self):
		request = self.client._build_request(Operations.GET_PRINTER_ATTRIBUTES, {}, None, 0x1234)
		group = request.groups[DelimTags.OPERATION_ATTRIBUTES]

		self.assertEqual((request.ver_major, request.ver_minor), (2, 0))
		self.assertEqual(request.identifier, 0x1234)
		self.assertEqual(request.operation, Operations.GET_PRINTER_ATTRIBUTES)
		self.assertIsNone(request.data)
		self.assertEqual(
			list(group), ["attributes-charset", "attributes-natural-language", "printer-uri", "requesting-user-name"]
		)
		self.assertEqual(group["attributes-charset"].value, self.client.charset)
		self.assertEqual(group["attributes-natural-language"].value, self.client.language)
		self.assertEqual(group["printer-uri"].value, self.client.url.geturl())
		self.assertEqual(group["requesting-user-name"].value, self.client.user_name)

	def test_build_request_merges_groups(self):
		request = self.client._build_request(
			Operations.GET_PRINTER_ATTRIBUTES,
			{
				DelimTags.OPERATION_ATTRIBUTES: {
					"requested-attributes": STR_KEYWORD("all")
				},
			},
			None,
			1,
		)
		group = request.groups[DelimTags.OPERATION_ATTRIBUTES]

		self.assertEqual(len(group), 5)
		self.assertEqual(group["requested-attributes"].value, "all")

	def test_build_request_override_default(self):
		request = self.client._build_request(
			Operations.GET_PRINTER_ATTRIBUTES,
			{DelimTags.OPERATION_ATTRIBUTES: {
				"attributes-charset": STR_CHARSET("us-ascii")
			}}, None, 1
		)
		group = request.groups[DelimTags.OPERATION_ATTRIBUTES]

		self.assertEqual(group["attributes-charset"].value, "us-ascii")

	def test_build_request_extra_group(self):
		request = self.client._build_request(
			Operations.PRINT_JOB, {DelimTags.JOB_ATTRIBUTES: {
				"job-name": STR_NAME("test")
			}}, b"data", 1
		)

		self.assertEqual(request.data, b"data")
		self.assertIn(DelimTags.JOB_ATTRIBUTES, request.groups)
		self.assertEqual(request.groups[DelimTags.JOB_ATTRIBUTES]["job-name"].value, "test")
		self.assertIn(DelimTags.OPERATION_ATTRIBUTES, request.groups)


class UnitClientExecute(unittest.TestCase):
	def make_client(self, response, url = "ipp://localhost:631/ipp/print"):
		client = ipp.Client(url, session = False)
		client.session = FakeSession([response])

		return client

	def test_execute_success(self):
		identifier = 0x01020304
		client = self.make_client(success_response(identifier))

		with mock.patch("ipp_protocol.ipp.random.randint", return_value = identifier):
			response = client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

		self.assertEqual(response.status, StatusCodes.SUCCESSFUL_OK.value)
		self.assertEqual(response.identifier, identifier)
		self.assertEqual(response.get_group_attr(DelimTags.OPERATION_ATTRIBUTES, "attributes-charset").value, "utf-8")

		self.assertEqual(len(client.session.calls), 1)
		call = client.session.calls[0]

		self.assertEqual(call["url"], "http://localhost:631/ipp/print")
		self.assertEqual(call["headers"]["Content-Type"], "application/ipp")
		self.assertEqual(call["headers"]["Accept"], "application/ipp, text/plain, */*")
		self.assertEqual(call["headers"]["User-Agent"], client.user_agent)
		self.assertEqual(call["timeout"], 10)
		self.assertIs(call["verify"], True)
		self.assertEqual(call["data"][:4].hex(), "0200000b")
		self.assertEqual(call["data"][-1], DelimTags.END_OF_ATTRIBUTES.value)

	def test_execute_https(self):
		identifier = 1
		client = self.make_client(success_response(identifier), url = "ipps://printer.local/ipp/print")

		with mock.patch("ipp_protocol.ipp.random.randint", return_value = identifier):
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

		self.assertEqual(client.session.calls[0]["url"], "https://printer.local/ipp/print")

	def test_execute_payload(self):
		identifier = 1
		client = self.make_client(success_response(identifier))

		with mock.patch("ipp_protocol.ipp.random.randint", return_value = identifier):
			client.execute(Operations.PRINT_JOB, {}, data = b"payload")

		self.assertTrue(client.session.calls[0]["data"].endswith(b"payload"))

	def test_execute_session_reuse(self):
		client = ipp.Client("ipp://localhost:631/ipp/print", session = False)
		client.session = FakeSession([success_response(1), success_response(2)])

		with mock.patch("ipp_protocol.ipp.random.randint", side_effect = [1, 2]):
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

		self.assertEqual(len(client.session.calls), 2)

	def test_execute_without_session(self):
		response = success_response(1)

		with mock.patch("ipp_protocol.ipp.requests.post", return_value = response) as post: # noqa: SIM117
			with mock.patch("ipp_protocol.ipp.random.randint", return_value = 1):
				client = ipp.Client("ipp://localhost:631/ipp/print", session = False)
				client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

		post.assert_called_once()
		self.assertEqual(post.call_args.kwargs["url"], "http://localhost:631/ipp/print")

	def test_execute_401(self):
		client = self.make_client(
			FakeResponse(status_code = 401, headers = {"WWW-Authenticate": "Basic realm=\"printer\""})
		)

		with self.assertRaises(RuntimeError) as context:
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

		self.assertIn("authentication", str(context.exception))

	def test_execute_426(self):
		client = self.make_client(FakeResponse(status_code = 426, headers = {"Upgrade": "TLS/1.2"}))

		with self.assertRaises(RuntimeError) as context:
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

		self.assertIn("upgrade", str(context.exception).lower())

	def test_execute_client_error(self):
		client = self.make_client(FakeResponse(status_code = 400))

		with self.assertRaises(RuntimeError):
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

	def test_execute_server_error(self):
		client = self.make_client(FakeResponse(status_code = 500))

		with self.assertRaises(RuntimeError):
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

	def test_execute_identifier_mismatch(self):
		client = self.make_client(success_response(1))

		with mock.patch("ipp_protocol.ipp.random.randint", return_value = 2), self.assertRaises(AssertionError):
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

	def test_execute_invalid_data(self):
		client = self.make_client(success_response(1))

		with self.assertRaises(AssertionError):
			client.execute(Operations.PRINT_JOB, {}, data = "not-bytes")

		self.assertEqual(len(client.session.calls), 0)

	def test_execute_default_groups(self):
		identifier = 1
		client = self.make_client(success_response(identifier))

		with mock.patch("ipp_protocol.ipp.random.randint", return_value = identifier):
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

		request = client.session.calls[0]["data"]

		self.assertIn(b"attributes-charset", request)
		self.assertIn(b"printer-uri", request)
		self.assertIn(b"localhost:631", request)

	def test_execute_custom_headers(self):
		identifier = 1
		client = ipp.Client("ipp://localhost/ipp/print", user_agent = "custom-agent", session = False)
		client.session = FakeSession([success_response(identifier)])

		with mock.patch("ipp_protocol.ipp.random.randint", return_value = identifier):
			client.execute(Operations.GET_PRINTER_ATTRIBUTES, {})

		self.assertEqual(client.session.calls[0]["headers"]["User-Agent"], "custom-agent")


UNIT_CLASSES = [
	UnitClientConfig,
	UnitClientRequest,
	UnitClientExecute,
]
