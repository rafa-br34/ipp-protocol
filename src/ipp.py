import random
import urllib.parse as urlparse

import requests
from deepmerge import always_merger

import datatypes as Types
from constants import (
	TEMPLATE_CHARSET,
	TEMPLATE_IDENTITY,
	TEMPLATE_LANGUAGE,
	TEMPLATE_VERSION,
)
from enumerators import DelimTags, Operations, StatusCodes, ValueTags
from representations import str_groups
from serializer import Serializer


def check_range(enum, min_bound, max_bound):
	return enum.value >= min_bound.value and enum.value <= max_bound.value


def class_name(value):
	return getattr(value, "__name__", type(value).__name__)


class Request:
	def __init__(self, version = (2, 0), identifier = 0, operation = None, groups = None, data = None):
		self.ver_major, self.ver_minor = version
		self.identifier = identifier
		self.operation = operation
		self.groups = groups or {}
		self.data = data

	def encode_request(self, packet: Serializer):
		assert isinstance(self.operation, Operations), "Operation must be a Operations enum"

		packet.wr_header((self.ver_major, self.ver_minor), self.operation, self.identifier)

		for tag, value in self.groups.items():
			assert isinstance(tag, DelimTags), "Expected a delimiter as the group key"

			packet.wr_delimiter(tag)

			for key, item in value.items():
				packet.wr_class_attrib(key, item)

		packet.wr_delimiter(DelimTags.END_OF_ATTRIBUTES)

		if self.data:
			assert isinstance(self.data, bytes), "Data payload must be either bytes or None"
			packet.wr_bytes(self.data)


class Response:
	def __init__(self):
		self.ver_major = 2
		self.ver_minor = 0
		self.identifier = 0
		self.status = 0
		self.groups = {}
		self.data = None

	def get_status(self):
		if self.status in StatusCodes:
			return StatusCodes(self.status)
		else:
			return self.status

	def get_group(self, tag: DelimTags) -> dict | None:
		return self.groups.get(tag)

	def get_group_attr(self, tag: DelimTags, key: str, default = None):
		group = self.get_group(tag)
		return group and group.get(key, default)

	def decode_response(self, packet: Serializer):
		(self.ver_major, self.ver_minor, self.status, self.identifier) = packet.rd_header()

		groups = {}
		group = None
		items = None

		while True:
			tag = packet.rd_delimiter()

			if isinstance(tag, ValueTags):
				assert group is not None, "Received ungrouped value"

				key, val, first = packet.rd_attribute()

				obj = Types.TAG_CODEC_MAP[tag]()
				obj.decode(val, packet)

				if first:
					items = [obj]
					group[key.decode()] = items
				elif items:
					items.append(obj)
				else:
					raise ValueError("Never got a attribute marked with first.")
			else:
				if tag == DelimTags.END_OF_ATTRIBUTES:
					break

				group = {}
				groups[tag] = group

		for group in groups.values():
			for key, val in group.items():
				assert len(val) != 0, "Theoretically impossible state, empty group list"
				group[key] = len(val) != 1 and val or val[0]

		self.groups = groups
		self.data = packet.rd_bytes(packet.remaining())

	def to_string(self, pad = "  ", mul = 0):
		return str_groups(self.groups, pad, mul)

	def __repr__(self):
		status = self.get_status()
		header = "Response:\n  Version: {}.{}\n  Status: {}\n  Identifier: 0x{:08X}\nContent:\n".format(
			self.ver_major, self.ver_minor,
			isinstance(status, StatusCodes) and f"{status.name}({status.value})" or status, self.identifier
		)
		return header + self.to_string("  ", 1)


class Client:
	def __init__(
		self,
		url,
		version = TEMPLATE_VERSION,
		user_name = TEMPLATE_IDENTITY,
		user_agent = TEMPLATE_IDENTITY,
		charset = TEMPLATE_CHARSET,
		language = TEMPLATE_LANGUAGE,
		timeout = 10,
		session = True,
		verify = True
	):
		self.ver_major, self.ver_minor = version
		self.user_agent = user_agent
		self.user_name = user_name
		self.language = language
		self.charset = charset
		self.timeout = timeout
		self.session = session and requests.session() or None
		self.verify = verify
		self.url = urlparse.urlparse(url)

	def _build_request(self, operation, groups, data, identifier):
		base_params = {
			# @note Do not change the order, otherwise it might cause some printers to refuse the request.
			DelimTags.OPERATION_ATTRIBUTES: {
				"attributes-charset": Types.STR_CHARSET(self.charset),
				"attributes-natural-language": Types.STR_NATURAL_LANG(self.language),
				"printer-uri": Types.STR_URI(urlparse.urlunparse(self.url)),
				"requesting-user-name": Types.STR_NAME(self.user_name)
			}
		}

		return Request(
			(self.ver_major, self.ver_minor), identifier, operation, always_merger.merge(base_params, groups), data
		)

	def _build_http_url(self):
		url = self.url
		url = url._replace(scheme = {"ipp": "http", "ipps": "https"}.get(url.scheme, url.scheme))

		assert url.scheme in ["http", "https"], "Unknown protocol"

		return urlparse.urlunparse(url)

	def execute(self, operation, groups, data = None):
		identifier = random.randint(0x00000001, 0x7FFFFFFF) # RFC 8011 @ 4.1.2
		packet = Serializer()

		request = self._build_request(operation, groups, data, identifier)
		request.encode_request(packet)

		if self.session:
			handler = self.session
		else:
			handler = requests

		http_response = handler.post(
			url = self._build_http_url(),
			data = packet.finish(),
			verify = self.verify,
			timeout = self.timeout,
			headers = {
				"User-Agent": self.user_agent,
				"Content-Type": "application/ipp",
				"Accept": "application/ipp, text/plain, */*"
			}
		)

		status = http_response.status_code
		print(http_response.content, http_response.headers.get("WWW-Authenticate"))

		if status == 426:
			raise RuntimeError("Server requires a connection upgrade.", http_response.headers.get("Upgrade"))

		if status == 401:
			# @todo Implement RFC 2617 and RFC 6750
			raise RuntimeError("Server requires authentication", http_response.headers.get("WWW-Authenticate"))

		if status // 100 in (4, 5):
			raise RuntimeError("Server returned a error code", status)

		packet.load(http_response.content)

		response = Response()
		response.decode_response(packet)

		assert response.identifier == identifier, "Received a incorrect identifier in the response"

		return response


client = Client("ipp://<host>:631/ipp/print", (2, 0), "ipp-protocol", timeout = 5)

response = client.execute(
	Operations.GET_PRINTER_ATTRIBUTES,
	{DelimTags.OPERATION_ATTRIBUTES: {
		"requested-attributes": Types.STR_KEYWORD("all"),
	}}
)
print(response)

import pathlib
"""
response = client.execute(
	Operations.PRINT_JOB,
	{
		DelimTags.OPERATION_ATTRIBUTES: {
			"attributes-charset":          Types.STR_CHARSET("utf-8"),
			"attributes-natural-language": Types.STR_NATURAL_LANG("en"),
			"requesting-user-name":        Types.STR_NAME("ipp-protocol"),
			"document-format":             Types.STR_MIME_TYPE("image/jpeg"),
			"job-name":                    Types.STR_NAME("job-name-test-123")
		},
		#DelimTags.JOB_ATTRIBUTES: {
			#"job-accounting-user-id": Types.STR_NAME("accounting-user-id-123"),
			#"job-account-id":         Types.STR_NAME("account-id-123"),

			#"media-col": Types.BIN_COLLECTION({
			#	"media-source": Types.STR_KEYWORD("auto")
			#})
		#}
	},
	pathlib.Path("message.jpg").read_bytes()
)
print(response)
#"""

#"""
response = client.execute(
	Operations.GET_JOBS,
	{
		DelimTags.OPERATION_ATTRIBUTES: {
			"attributes-charset": Types.STR_CHARSET("utf-8"),
			"attributes-natural-language": Types.STR_NATURAL_LANG("en"),
			"requesting-user-name": Types.STR_NAME("ipp-protocol"),
			"requested-attributes": Types.STR_KEYWORD("all"),
			"which-jobs": Types.STR_KEYWORD("all"),
			"my-jobs": Types.INT_BOOLEAN(True)
		}
	},
)
print(response)
#"""

#print(f"Data sent: {packet.finish()}\n")
#print(f"Data received: {response.content}\n")

#resp = Response()
#resp.decode_response(Serializer(response.content))
