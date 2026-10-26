import struct
import unittest

from ipp_protocol.datatypes import BIN_COLLECTION, STR_CHARSET, STR_KEYWORD
from ipp_protocol.enumerators import DelimTags, Operations, ValueTags
from ipp_protocol.serializer import Serializer


class UnitSerializerPrimitives(unittest.TestCase):
	def test_initial_state(self):
		packet = Serializer()

		self.assertEqual(packet.content, b"")
		self.assertEqual(packet.pointer, 0)
		self.assertEqual(packet.remaining(), 0)
		self.assertEqual(packet.finish(), b"")

	def test_load_resets_pointer(self):
		packet = Serializer(b"abcdef")

		self.assertEqual(packet.rd_bytes(3), b"abc")
		self.assertEqual(packet.pointer, 3)

		packet.load(b"xyz")

		self.assertEqual(packet.pointer, 0)
		self.assertEqual(packet.remaining(), 3)
		self.assertEqual(packet.rd_bytes(3), b"xyz")

	def test_clear(self):
		packet = Serializer(b"abcdef")
		packet.rd_bytes(2)
		packet.clear()

		self.assertEqual(packet.content, b"")
		self.assertEqual(packet.pointer, 0)
		self.assertEqual(packet.remaining(), 0)

	def test_remaining_tracks_reads(self):
		packet = Serializer(b"abcdef")

		self.assertEqual(packet.remaining(), 6)
		packet.rd_bytes(2)
		self.assertEqual(packet.remaining(), 4)
		packet.rd_bytes(4)
		self.assertEqual(packet.remaining(), 0)

	def test_wr_bytes_appends(self):
		packet = Serializer()

		packet.wr_bytes(b"abc")
		packet.wr_bytes(b"def")

		self.assertEqual(packet.finish(), b"abcdef")
		self.assertEqual(packet.pointer, 6)

	def test_rd_bytes_advances(self):
		packet = Serializer(b"abcdef")

		self.assertEqual(packet.rd_bytes(2), b"ab")
		self.assertEqual(packet.rd_bytes(4), b"cdef")
		self.assertEqual(packet.pointer, 6)

	def test_wr_struct_appends(self):
		packet = Serializer()

		packet.wr_bytes(b"AAAA")
		packet.wr_struct(">i", 7)

		self.assertEqual(packet.finish(), b"AAAA\x00\x00\x00\x07")
		self.assertEqual(packet.pointer, 8)

	def test_wr_struct_updates_pointer(self):
		packet = Serializer()

		packet.wr_struct(">hI", -2, 0x01020304)

		self.assertEqual(packet.pointer, 6)

	def test_rd_struct(self):
		packet = Serializer(struct.pack(">hI", -2, 0x01020304))

		self.assertEqual(packet.rd_struct(">hI"), (-2, 0x01020304))
		self.assertEqual(packet.pointer, 6)

	def test_int_roundtrip(self):
		cases = [
			(1, False, 0), (1, False, 0xFF), (1, True, -128), (1, True, 127), (2, False, 0), (2, False, 0xFFFF),
			(2, True, -32768), (2, True, 32767), (4, False, 0), (4, False, 0xFFFFFFFF), (4, True, -2147483648),
			(4, True, 2147483647)
		]

		for size, signed, value in cases:
			with self.subTest(size = size, signed = signed, value = value):
				packet = Serializer()
				packet.wr_int(value, size, signed)

				self.assertEqual(packet.finish(), value.to_bytes(size, "big", signed = signed))
				self.assertEqual(packet.pointer, size)

				packet.load(packet.finish())
				self.assertEqual(packet.rd_int(size, signed), value)
				self.assertEqual(packet.remaining(), 0)

	def test_convenience_int_methods(self):
		cases = [
			("ui8", 0xFF), ("si8", -128), ("ui16", 0xFFFF), ("si16", -32768), ("ui32", 0xFFFFFFFF),
			("si32", -2147483648)
		]

		for suffix, value in cases:
			with self.subTest(method = suffix):
				packet = Serializer()
				getattr(packet, f"wr_{suffix}")(value)
				packet.load(packet.finish())

				self.assertEqual(getattr(packet, f"rd_{suffix}")(), value)

	def test_unsigned_overflow(self):
		cases = [
			("wr_ui8", 256), ("wr_ui8", -1), ("wr_ui16", 65536), ("wr_ui16", -1), ("wr_ui32", 2 ** 32), ("wr_ui32", -1)
		]

		for method, value in cases:
			with self.subTest(method = method, value = value):
				with self.assertRaises(OverflowError):
					getattr(Serializer(), method)(value)

	def test_signed_overflow(self):
		cases = [
			("wr_si8", 128), ("wr_si8", -129), ("wr_si16", 32768), ("wr_si16", -32769), ("wr_si32", 2 ** 31),
			("wr_si32", -2 ** 31 - 1)
		]

		for method, value in cases:
			with self.subTest(method = method, value = value):
				with self.assertRaises(OverflowError):
					getattr(Serializer(), method)(value)


class UnitSerializerProtocol(unittest.TestCase):
	def test_header_golden(self):
		packet = Serializer()
		packet.wr_header((2, 0), Operations.GET_PRINTER_ATTRIBUTES, 0x12345678)

		self.assertEqual(packet.finish().hex(), "0200000b12345678")

	def test_header_roundtrip(self):
		packet = Serializer()
		packet.wr_header((2, 0), Operations.PRINT_JOB, 0x7ABC1234)
		packet.load(packet.finish())

		self.assertEqual(packet.rd_header(), (2, 0, Operations.PRINT_JOB.value, 0x7ABC1234))
		self.assertEqual(packet.remaining(), 0)

	def test_header_uses_operation_value(self):
		packet = Serializer()
		packet.wr_header((1, 1), Operations.CANCEL_JOB, 0)

		self.assertEqual(packet.finish()[0:2], b"\x01\x01")
		self.assertEqual(packet.finish()[2:4], b"\x00\x08")

	def test_delimiter_golden(self):
		for tag in DelimTags:
			with self.subTest(tag = tag.name):
				packet = Serializer()
				packet.wr_delimiter(tag)

				self.assertEqual(packet.finish(), bytes([tag.value]))

	def test_delimiter_roundtrip(self):
		packet = Serializer()

		for tag in DelimTags:
			packet.wr_delimiter(tag)

		packet.load(packet.finish())

		for tag in DelimTags:
			with self.subTest(tag = tag.name):
				self.assertIs(packet.rd_delimiter(), tag)

	def test_value_delimiter_roundtrip(self):
		for tag in ValueTags:
			with self.subTest(tag = tag.name):
				packet = Serializer()
				packet.wr_delimiter(tag)
				packet.load(packet.finish())

				decoded = packet.rd_delimiter()

				self.assertIsInstance(decoded, ValueTags)
				self.assertEqual(decoded, tag)

	def test_rd_delimiter_kind(self):
		packet = Serializer(b"\x01\x47")

		self.assertIs(packet.rd_delimiter(), DelimTags.OPERATION_ATTRIBUTES)
		self.assertIs(packet.rd_delimiter(), ValueTags.STR_CHARSET)

	def test_value_roundtrip(self):
		packet = Serializer()
		packet.wr_value(b"hello")

		self.assertEqual(packet.finish(), b"\x00\x05hello")

		packet.load(packet.finish())

		self.assertEqual(packet.rd_value(), (b"hello", 5))

	def test_value_empty(self):
		packet = Serializer()
		packet.wr_value(b"")

		self.assertEqual(packet.finish(), b"\x00\x00")

		packet.load(packet.finish())

		self.assertEqual(packet.rd_value(), (b"", 0))

	def test_attribute_golden(self):
		packet = Serializer()
		packet.wr_attribute(ValueTags.STR_CHARSET, "attributes-charset", b"utf-8")

		self.assertEqual(packet.finish().hex(), "470012617474726962757465732d6368617273657400057574662d38")

	def test_attribute_continuation_golden(self):
		packet = Serializer()
		packet.wr_attribute(ValueTags.STR_CHARSET, "attributes-charset", b"utf-8", first = False)

		self.assertEqual(packet.finish().hex(), "47000000057574662d38")

	def test_attribute_without_key(self):
		packet = Serializer()
		packet.wr_attribute(ValueTags.STR_CHARSET, None, b"utf-8")
		packet.load(packet.finish())

		self.assertIs(packet.rd_delimiter(), ValueTags.STR_CHARSET)
		self.assertEqual(packet.rd_attribute(), (b"", b"utf-8", False))

	def test_rd_attribute_first(self):
		packet = Serializer()
		packet.wr_attribute(ValueTags.STR_NAME, "printer-name", b"test")
		packet.load(packet.finish())

		self.assertIs(packet.rd_delimiter(), ValueTags.STR_NAME)
		self.assertEqual(packet.rd_attribute(), (b"printer-name", b"test", True))

	def test_wr_attributes(self):
		packet = Serializer()
		packet.wr_attributes(ValueTags.STR_KEYWORD, "requested-attributes", [b"all", b"none"])

		packet.load(packet.finish())

		self.assertIs(packet.rd_delimiter(), ValueTags.STR_KEYWORD)
		self.assertEqual(packet.rd_attribute(), (b"requested-attributes", b"all", True))

		self.assertIs(packet.rd_delimiter(), ValueTags.STR_KEYWORD)
		self.assertEqual(packet.rd_attribute(), (b"", b"none", False))

		self.assertEqual(packet.remaining(), 0)

	def test_class_attrib_single(self):
		packet = Serializer()
		packet.wr_class_attrib("attributes-charset", STR_CHARSET("utf-8"))

		self.assertEqual(packet.finish().hex(), "470012617474726962757465732d6368617273657400057574662d38")

	def test_class_attrib_iterable(self):
		packet = Serializer()
		packet.wr_class_attrib("requested-attributes", [STR_KEYWORD("all"), STR_KEYWORD("none")])

		self.assertEqual(
			packet.finish().hex(), "4400147265717565737465642d617474726962757465730003616c6c"
			"44000000046e6f6e65"
		)

	def test_class_attrib_collection(self):
		packet = Serializer()
		packet.wr_class_attrib("media-col", BIN_COLLECTION({"media-source": STR_KEYWORD("auto")}))

		self.assertEqual(
			packet.finish().hex(), "3400096d656469612d636f6c0000"
			"4a0000000c6d656469612d736f75726365"
			"44000000046175746f"
			"3700000000"
		)

	def test_class_attrib_invalid(self):
		with self.assertRaises(TypeError):
			Serializer().wr_class_attrib("key", "not a datatype")

	def test_class_attrib_tuple(self):
		packet = Serializer()
		packet.wr_class_attrib("values", (STR_KEYWORD("a"), STR_KEYWORD("b")))
		packet.load(packet.finish())

		self.assertIs(packet.rd_delimiter(), ValueTags.STR_KEYWORD)
		self.assertEqual(packet.rd_attribute(), (b"values", b"a", True))

		self.assertIs(packet.rd_delimiter(), ValueTags.STR_KEYWORD)
		self.assertEqual(packet.rd_attribute(), (b"", b"b", False))


UNIT_CLASSES = [
	UnitSerializerPrimitives,
	UnitSerializerProtocol,
]
