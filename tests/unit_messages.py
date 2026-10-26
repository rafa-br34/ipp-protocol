import struct
import unittest

from ipp_protocol.constants import STRUCT_IPP_HEADER
from ipp_protocol.datatypes import (
	BIN_COLLECTION,
	STR_CHARSET,
	STR_KEYWORD,
	STR_MIME_TYPE,
	STR_NAME,
	STR_NATURAL_LANG,
)
from ipp_protocol.enumerators import DelimTags, Operations, StatusCodes, ValueTags
from ipp_protocol.ipp import Request, Response
from ipp_protocol.serializer import Serializer
from tests.utilities import encode_message


class UnitRequest(unittest.TestCase):
	def test_defaults(self):
		request = Request()

		self.assertEqual((request.ver_major, request.ver_minor), (2, 0))
		self.assertEqual(request.identifier, 0)
		self.assertIsNone(request.operation)
		self.assertEqual(request.groups, {})
		self.assertIsNone(request.data)

	def test_minimal_encode(self):
		packet = Serializer()
		Request(operation = Operations.GET_PRINTER_ATTRIBUTES).encode_request(packet)

		self.assertEqual(packet.finish().hex(), "0200000b0000000003")

	def test_golden_encode(self):
		packet = Serializer()
		request = Request(
			(2, 0), 0x01020304, Operations.GET_PRINTER_ATTRIBUTES, {
				DelimTags.OPERATION_ATTRIBUTES: {
					"attributes-charset": STR_CHARSET("utf-8"),
					"attributes-natural-language": STR_NATURAL_LANG("en")
				}
			}
		)
		request.encode_request(packet)

		self.assertEqual(
			packet.finish().hex(), "0200000b01020304"
			"01"
			"470012617474726962757465732d6368617273657400057574662d38"
			"48001b617474726962757465732d6e61747572616c2d6c616e67756167650002656e"
			"03"
		)

	def test_version_and_identifier(self):
		packet = Serializer()
		Request((1, 1), 0x7ABC1234, Operations.PRINT_JOB).encode_request(packet)

		self.assertEqual(packet.finish()[:8].hex(), "010100027abc1234")

	def test_data_payload(self):
		packet = Serializer()
		Request((2, 0), 1, Operations.PRINT_JOB, data = b"hello").encode_request(packet)

		self.assertEqual(packet.finish().hex(), "02000002000000010368656c6c6f")

	def test_multiple_groups(self):
		packet = Serializer()
		Request(
			(2, 0), 1, Operations.PRINT_JOB, {
				DelimTags.OPERATION_ATTRIBUTES: {
					"attributes-charset": STR_CHARSET("utf-8")
				},
				DelimTags.JOB_ATTRIBUTES: {
					"job-name": STR_NAME("test")
				}
			}
		).encode_request(packet)

		raw = packet.finish()

		self.assertEqual(raw[8], DelimTags.OPERATION_ATTRIBUTES.value)
		self.assertIn(bytes([DelimTags.JOB_ATTRIBUTES.value]), raw)
		self.assertEqual(raw[-1], DelimTags.END_OF_ATTRIBUTES.value)
		self.assertIn(b"attributes-charset", raw)
		self.assertIn(b"job-name", raw)

	def test_multiple_values(self):
		packet = Serializer()
		Request(
			(2, 0), 1, Operations.GET_PRINTER_ATTRIBUTES, {
				DelimTags.OPERATION_ATTRIBUTES: {
					"requested-attributes": [STR_KEYWORD("all"), STR_KEYWORD("none")]
				}
			}
		).encode_request(packet)

		raw = packet.finish()

		self.assertIn(b"requested-attributes", raw)
		self.assertIn(b"all", raw)
		self.assertIn(b"none", raw)

	def test_collection(self):
		packet = Serializer()
		Request(
			(2, 0),
			1,
			Operations.PRINT_JOB, {
				DelimTags.JOB_ATTRIBUTES: {
					"media-col": BIN_COLLECTION({"media-source": STR_KEYWORD("auto")})
				}
			},
			data = b"document"
		).encode_request(packet)

		raw = packet.finish()
		index = raw.index(b"media-col")
		value_len = int.from_bytes(raw[index + len(b"media-col"):index + len(b"media-col") + 2], "big")

		self.assertEqual(value_len, 0)
		self.assertEqual(raw[index + len(b"media-col") + 2], ValueTags.STR_ATTR_NAME.value)
		self.assertIn(b"media-source", raw)
		self.assertTrue(raw.endswith(b"document"))

	def test_invalid_operation(self):
		with self.assertRaises(AssertionError):
			Request(operation = "GET_PRINTER_ATTRIBUTES").encode_request(Serializer())

	def test_invalid_group(self):
		with self.assertRaises(AssertionError):
			Request(
				operation = Operations.GET_PRINTER_ATTRIBUTES,
				groups = {
					"not-a-delimiter": {
						"requested-attributes": STR_KEYWORD("all")
					}
				}
			).encode_request(Serializer())

	def test_invalid_data(self):
		with self.assertRaises(AssertionError):
			Request(operation = Operations.PRINT_JOB, data = "not-bytes").encode_request(Serializer())


class UnitResponse(unittest.TestCase):
	def test_decode_minimal(self):
		response = Response()
		response.decode_response(Serializer(bytes.fromhex("020000000000000103")))

		self.assertEqual((response.ver_major, response.ver_minor), (2, 0))
		self.assertEqual(response.status, 0)
		self.assertEqual(response.identifier, 1)
		self.assertEqual(response.groups, {})
		self.assertEqual(response.data, b"")

	def test_decode_group_attribute(self):
		raw = encode_message(
			(2, 0), StatusCodes.SUCCESSFUL_OK, 0x01020304,
			{DelimTags.PRINTER_ATTRIBUTES: {
				"printer-name": STR_NAME("test")
			}}
		)
		response = Response()
		response.decode_response(Serializer(raw))

		self.assertEqual((response.ver_major, response.ver_minor), (2, 0))
		self.assertEqual(response.identifier, 0x01020304)
		self.assertEqual(response.get_group_attr(DelimTags.PRINTER_ATTRIBUTES, "printer-name").value, "test")
		self.assertIsInstance(response.get_group_attr(DelimTags.PRINTER_ATTRIBUTES, "printer-name"), STR_NAME)

	def test_decode_multiple_values(self):
		raw = encode_message(
			(2, 0), StatusCodes.SUCCESSFUL_OK, 1, {
				DelimTags.PRINTER_ATTRIBUTES: {
					"document-format-supported": [STR_MIME_TYPE("application/pdf"),
													STR_MIME_TYPE("text/plain")]
				}
			}
		)
		response = Response()
		response.decode_response(Serializer(raw))

		values = response.get_group_attr(DelimTags.PRINTER_ATTRIBUTES, "document-format-supported")

		self.assertIsInstance(values, list)
		self.assertEqual([value.value for value in values], ["application/pdf", "text/plain"])

	def test_decode_multiple_groups(self):
		raw = encode_message(
			(2, 0), StatusCodes.SUCCESSFUL_OK, 1, {
				DelimTags.OPERATION_ATTRIBUTES: {
					"attributes-charset": STR_CHARSET("utf-8")
				},
				DelimTags.PRINTER_ATTRIBUTES: {
					"printer-name": STR_NAME("test")
				}
			}
		)
		response = Response()
		response.decode_response(Serializer(raw))

		self.assertEqual(response.get_group_attr(DelimTags.OPERATION_ATTRIBUTES, "attributes-charset").value, "utf-8")
		self.assertEqual(response.get_group_attr(DelimTags.PRINTER_ATTRIBUTES, "printer-name").value, "test")

	def test_decode_unsupported_group(self):
		raw = encode_message(
			(2, 0), StatusCodes.SUCCESSFUL_OK, 1,
			{DelimTags.UNSUPPORTED_ATTRIBUTES: {
				"requested-attributes": STR_KEYWORD("all")
			}}
		)
		response = Response()
		response.decode_response(Serializer(raw))

		self.assertEqual(response.get_group_attr(DelimTags.UNSUPPORTED_ATTRIBUTES, "requested-attributes").value, "all")

	def test_decode_payload(self):
		raw = encode_message((2, 0), StatusCodes.SUCCESSFUL_OK, 1, data = b"hello")
		response = Response()
		response.decode_response(Serializer(raw))

		self.assertEqual(response.data, b"hello")

	def test_status_enum(self):
		raw = encode_message((2, 0), StatusCodes.SERVER_BUSY, 1)
		response = Response()
		response.decode_response(Serializer(raw))

		self.assertEqual(response.get_status(), StatusCodes.SERVER_BUSY)
		self.assertIn("SERVER_BUSY(1287)", repr(response))

	def test_status_unknown(self):
		raw = encode_message((2, 0), 0x0999, 1)
		response = Response()
		response.decode_response(Serializer(raw))

		self.assertEqual(response.get_status(), 0x0999)
		self.assertIsInstance(response.get_status(), int)

	def test_get_group_missing(self):
		response = Response()

		self.assertIsNone(response.get_group(DelimTags.PRINTER_ATTRIBUTES))
		self.assertEqual(response.get_group_attr(DelimTags.PRINTER_ATTRIBUTES, "printer-name", "default"), "default")

	def test_get_group_attr_missing_key(self):
		raw = encode_message(
			(2, 0), StatusCodes.SUCCESSFUL_OK, 1, {DelimTags.PRINTER_ATTRIBUTES: {
				"printer-name": STR_NAME("test")
			}}
		)
		response = Response()
		response.decode_response(Serializer(raw))

		self.assertEqual(
			response.get_group_attr(DelimTags.PRINTER_ATTRIBUTES, "unknown-attribute", "default"), "default"
		)

	def test_repr(self):
		raw = encode_message(
			(2, 0), StatusCodes.SUCCESSFUL_OK, 0x01020304,
			{DelimTags.PRINTER_ATTRIBUTES: {
				"printer-name": STR_NAME("test")
			}}
		)
		response = Response()
		response.decode_response(Serializer(raw))
		text = repr(response)

		self.assertIn("Version: 2.0", text)
		self.assertIn("Status: SUCCESSFUL_OK(0)", text)
		self.assertIn("Identifier: 0x01020304", text)
		self.assertIn("printer-name: STR_NAME(\"test\")", text)

	def test_to_string(self):
		raw = encode_message(
			(2, 0), StatusCodes.SUCCESSFUL_OK, 1, {DelimTags.PRINTER_ATTRIBUTES: {
				"printer-name": STR_NAME("test")
			}}
		)
		response = Response()
		response.decode_response(Serializer(raw))

		self.assertEqual(
			response.to_string("  ", 0), "DelimTags.PRINTER_ATTRIBUTES: {\n  printer-name: STR_NAME(\"test\")\n}"
		)

	def test_ungrouped_value(self):
		packet = Serializer()
		packet.wr_struct(STRUCT_IPP_HEADER, 2, 0, 0, 0)
		packet.wr_attribute(ValueTags.STR_CHARSET, "attributes-charset", b"utf-8")
		packet.wr_delimiter(DelimTags.END_OF_ATTRIBUTES)

		with self.assertRaises(AssertionError):
			Response().decode_response(Serializer(packet.finish()))

	def test_continuation_without_first(self):
		packet = Serializer()
		packet.wr_struct(STRUCT_IPP_HEADER, 2, 0, 0, 0)
		packet.wr_delimiter(DelimTags.OPERATION_ATTRIBUTES)
		packet.wr_attribute(ValueTags.STR_KEYWORD, None, b"all", first = False)
		packet.wr_delimiter(DelimTags.END_OF_ATTRIBUTES)

		with self.assertRaises(ValueError):
			Response().decode_response(Serializer(packet.finish()))

	def test_collection(self):
		raw = encode_message(
			(2, 0), StatusCodes.SUCCESSFUL_OK, 1,
			{DelimTags.PRINTER_ATTRIBUTES: {
				"media-col": BIN_COLLECTION({"media-source": STR_KEYWORD("auto")})
			}}
		)
		response = Response()
		response.decode_response(Serializer(raw))

		collection = response.get_group_attr(DelimTags.PRINTER_ATTRIBUTES, "media-col")

		self.assertIsInstance(collection, BIN_COLLECTION)
		self.assertEqual(collection.value["media-source"].value, "auto")

	def test_header_short(self):
		with self.assertRaises(struct.error):
			Response().decode_response(Serializer(b"\x02\x00"))


UNIT_CLASSES = [
	UnitRequest,
	UnitResponse,
]
