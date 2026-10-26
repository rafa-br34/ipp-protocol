import struct
import unittest

from datetime import datetime, timedelta, timezone

from ipp_protocol import datatypes as Types

from ipp_protocol.enumerators import ResolutionType, ValueTags
from ipp_protocol.serializer import Serializer


def decode_value(cls, raw, packet = None):
	obj = cls()
	obj.decode(raw, packet)

	return obj


class UnitOobTypes(unittest.TestCase):
	def test_oob_encoding(self):
		cases = [
			(Types.OOB_UNSUPPORTED, ValueTags.OOB_UNSUPPORTED), (Types.OOB_UNKNOWN, ValueTags.OOB_UNKNOWN),
			(Types.OOB_NO_VALUE, ValueTags.OOB_NO_VALUE)
		]

		for cls, tag in cases:
			with self.subTest(cls = cls.__name__):
				obj = cls()

				self.assertEqual(obj.type, tag)
				self.assertEqual(obj.encode(), b"")

	def test_oob_decode_sets_none(self):
		for cls in (Types.OOB_UNSUPPORTED, Types.OOB_UNKNOWN, Types.OOB_NO_VALUE):
			with self.subTest(cls = cls.__name__):
				obj = cls()
				obj.value = b"something"
				obj.decode(b"", Serializer())

				self.assertIsNone(obj.value)

	def test_oob_rejects_payload(self):
		for cls in (Types.OOB_UNSUPPORTED, Types.OOB_UNKNOWN, Types.OOB_NO_VALUE):
			with self.subTest(cls = cls.__name__):
				with self.assertRaises(AssertionError):
					cls().decode(b"x", Serializer())


class UnitIntegerTypes(unittest.TestCase):
	def test_integer_golden(self):
		cases = [
			(0, "00000000"), (1, "00000001"), (-1, "ffffffff"), (2147483647, "7fffffff"), (-2147483648, "80000000")
		]

		for value, expected in cases:
			with self.subTest(value = value):
				self.assertEqual(Types.INT_INTEGER(value).encode().hex(), expected)

	def test_integer_decode(self):
		for value in (0, 1, -1, 2147483647, -2147483648):
			with self.subTest(value = value):
				raw = value.to_bytes(4, "big", signed = True)
				self.assertEqual(decode_value(Types.INT_INTEGER, raw).value, value)

	def test_integer_tag(self):
		self.assertEqual(Types.INT_INTEGER().type, ValueTags.INT_INTEGER)

	def test_boolean_encoding(self):
		self.assertEqual(Types.INT_BOOLEAN(True).encode(), b"\x01")
		self.assertEqual(Types.INT_BOOLEAN(False).encode(), b"\x00")

	def test_boolean_decode(self):
		self.assertIs(decode_value(Types.INT_BOOLEAN, b"\x01").value, True)
		self.assertIs(decode_value(Types.INT_BOOLEAN, b"\x00").value, False)

	def test_boolean_wrong_length(self):
		for raw in (b"", b"\x00\x00", b"\x00\x00\x00\x00"):
			with self.subTest(raw = raw):
				with self.assertRaises(AssertionError):
					Types.INT_BOOLEAN().decode(raw, Serializer())

	def test_enumerator_encoding(self):
		self.assertEqual(Types.INT_ENUMERATOR(ResolutionType.DPI).encode().hex(), "00000003")
		self.assertEqual(Types.INT_ENUMERATOR(7).encode().hex(), "00000007")

	def test_enumerator_decode(self):
		obj = decode_value(Types.INT_ENUMERATOR, b"\x00\x00\x00\x04")

		self.assertEqual(obj.value, 4)

	def test_enumerator_tag(self):
		self.assertEqual(Types.INT_ENUMERATOR().type, ValueTags.INT_ENUMERATOR)


class UnitStringTypes(unittest.TestCase):
	STRINGS = [
		(Types.STR_NAME, ValueTags.STR_NAME), (Types.STR_TEXT, ValueTags.STR_TEXT),
		(Types.STR_KEYWORD, ValueTags.STR_KEYWORD), (Types.STR_URI, ValueTags.STR_URI),
		(Types.STR_URI_SCHEME, ValueTags.STR_URI_SCHEME), (Types.STR_CHARSET, ValueTags.STR_CHARSET),
		(Types.STR_NATURAL_LANG, ValueTags.STR_NATURAL_LANG), (Types.STR_MIME_TYPE, ValueTags.STR_MIME_TYPE),
		(Types.STR_ATTR_NAME, ValueTags.STR_ATTR_NAME)
	]

	def test_string_roundtrip(self):
		value = "héllo ✓"

		for cls, tag in self.STRINGS:
			with self.subTest(cls = cls.__name__):
				obj = cls(value)

				self.assertEqual(obj.type, tag)
				self.assertEqual(obj.encode(), value.encode())
				self.assertEqual(decode_value(cls, value.encode()).value, value)

	def test_string_repr(self):
		for cls, _tag in self.STRINGS:
			with self.subTest(cls = cls.__name__):
				self.assertEqual(repr(cls("hello")), f"{cls.__name__}(\"hello\")")

	def test_string_empty(self):
		for cls, _tag in self.STRINGS:
			with self.subTest(cls = cls.__name__):
				self.assertEqual(cls("").encode(), b"")
				self.assertEqual(decode_value(cls, b"").value, "")

	def test_string_encode_requires_str(self):
		for cls, _tag in self.STRINGS:
			with self.subTest(cls = cls.__name__):
				with self.assertRaises(AssertionError):
					cls(123).encode()


class UnitLanguageTypes(unittest.TestCase):
	def test_text_with_language_golden(self):
		obj = Types.BIN_TEXT_WITH_LANG("hello", "en")

		self.assertEqual(obj.encode().hex(), "0002656e000568656c6c6f")

	def test_text_with_language_decode(self):
		raw = Types.BIN_TEXT_WITH_LANG("hello", "en").encode()
		obj = decode_value(Types.BIN_TEXT_WITH_LANG, raw)

		self.assertEqual(obj.value, "hello")
		self.assertEqual(obj.lang, "en")
		self.assertEqual(obj.type, ValueTags.BIN_TEXT_WITH_LANG)

	def test_name_with_language_roundtrip(self):
		raw = Types.BIN_NAME_WITH_LANG("name", "de-DE").encode()
		obj = decode_value(Types.BIN_NAME_WITH_LANG, raw)

		self.assertEqual(obj.value, "name")
		self.assertEqual(obj.lang, "de-DE")
		self.assertEqual(obj.type, ValueTags.BIN_NAME_WITH_LANG)

	def test_language_empty_values(self):
		raw = Types.BIN_TEXT_WITH_LANG("", "").encode()
		obj = decode_value(Types.BIN_TEXT_WITH_LANG, raw)

		self.assertEqual(raw, b"\x00\x00\x00\x00")
		self.assertEqual(obj.value, "")
		self.assertEqual(obj.lang, "")

	def test_language_repr(self):
		self.assertEqual(repr(Types.BIN_TEXT_WITH_LANG("hello", "en")), "BIN_TEXT_WITH_LANG(\"hello\", \"en\")")


class UnitBinaryTypes(unittest.TestCase):
	def test_unspecified_roundtrip(self):
		obj = Types.BIN_UNSPECIFIED(b"\x00\x01\x02")

		self.assertEqual(obj.type, ValueTags.BIN_UNSPECIFIED)
		self.assertEqual(obj.encode(), b"\x00\x01\x02")
		self.assertEqual(decode_value(Types.BIN_UNSPECIFIED, b"\x00\x01\x02").value, b"\x00\x01\x02")

	def test_datetime_naive_golden(self):
		obj = Types.BIN_DATETIME(datetime(2026, 10, 25, 12, 0, 0))

		self.assertEqual(obj.encode().hex(), "07ea0a190c0000002b0000")

	def test_datetime_decode_naive(self):
		value = decode_value(Types.BIN_DATETIME, bytes.fromhex("07ea0a190c0000002b0000")).value

		self.assertEqual(value.replace(tzinfo = None), datetime(2026, 10, 25, 12, 0, 0))
		self.assertEqual(value.utcoffset(), timedelta(0))

	def test_datetime_utc(self):
		value = datetime(2026, 10, 25, 12, 0, 0, tzinfo = timezone.utc)
		raw = Types.BIN_DATETIME(value).encode()
		decoded = decode_value(Types.BIN_DATETIME, raw).value

		self.assertEqual(raw.hex(), "07ea0a190c0000002b0000")
		self.assertEqual(decoded, value)

	def test_datetime_negative_offset(self):
		value = datetime(2026, 10, 25, 12, 0, 0, tzinfo = timezone(timedelta(hours = -3)))
		raw = Types.BIN_DATETIME(value).encode()
		decoded = decode_value(Types.BIN_DATETIME, raw).value

		self.assertEqual(raw.hex(), "07ea0a190c0000002d0300")
		self.assertEqual(decoded.utcoffset(), timedelta(hours = -3))
		self.assertEqual(decoded.replace(tzinfo = None), value.replace(tzinfo = None))

	def test_datetime_positive_offset_with_minutes(self):
		offset = timedelta(hours = 5, minutes = 30)
		value = datetime(2026, 10, 25, 12, 0, 0, tzinfo = timezone(offset))
		raw = Types.BIN_DATETIME(value).encode()
		decoded = decode_value(Types.BIN_DATETIME, raw).value

		self.assertEqual(raw.hex(), "07ea0a190c0000002b051e")
		self.assertEqual(decoded.utcoffset(), offset)

	def test_datetime_negative_offset_with_minutes(self):
		offset = timedelta(hours = -3, minutes = -30)
		value = datetime(2026, 10, 25, 12, 0, 0, tzinfo = timezone(offset))
		raw = Types.BIN_DATETIME(value).encode()
		decoded = decode_value(Types.BIN_DATETIME, raw).value

		self.assertEqual(raw.hex(), "07ea0a190c0000002d031e")
		self.assertEqual(decoded.utcoffset(), offset)

	def test_datetime_december(self):
		raw = struct.pack(">hbbbbbbbbb", 2026, 12, 1, 10, 0, 0, 0, ord("+"), 0, 0)
		value = decode_value(Types.BIN_DATETIME, raw).value

		self.assertEqual(value.replace(tzinfo = None), datetime(2026, 12, 1, 10, 0, 0))

	def test_datetime_deci_seconds(self):
		value = datetime(2026, 10, 25, 12, 0, 0, 900000)
		raw = Types.BIN_DATETIME(value).encode()

		self.assertEqual(raw[7], 9)
		self.assertEqual(decode_value(Types.BIN_DATETIME, raw).value.microsecond, 900000)

	def test_datetime_offset_roundtrip(self):
		offsets = [
			timedelta(0),
			timedelta(hours = 5, minutes = 30),
			timedelta(hours = -3),
			timedelta(hours = -3, minutes = -30),
			timedelta(hours = 12, minutes = 45)
		]

		for offset in offsets:
			with self.subTest(offset = offset):
				value = datetime(2026, 10, 25, 12, 0, 0, tzinfo = timezone(offset))
				decoded = decode_value(Types.BIN_DATETIME, Types.BIN_DATETIME(value).encode()).value

				self.assertEqual(decoded.utcoffset(), offset)
				self.assertEqual(decoded.replace(tzinfo = None), value.replace(tzinfo = None))

	def test_datetime_requires_datetime(self):
		with self.assertRaises(AssertionError):
			Types.BIN_DATETIME("2026-10-25").encode()

	def test_datetime_wrong_length(self):
		with self.assertRaises(AssertionError):
			Types.BIN_DATETIME().decode(b"\x00" * 10, Serializer())

	def test_datetime_invalid_month(self):
		raw = struct.pack(">hbbbbbbbbb", 2026, 13, 1, 0, 0, 0, 0, ord("+"), 0, 0)

		with self.assertRaises(ValueError):
			Types.BIN_DATETIME().decode(raw, Serializer())

	def test_datetime_invalid_day(self):
		raw = struct.pack(">hbbbbbbbbb", 2026, 2, 32, 0, 0, 0, 0, ord("+"), 0, 0)

		with self.assertRaises(ValueError):
			Types.BIN_DATETIME().decode(raw, Serializer())

	def test_datetime_invalid_offset_sign(self):
		raw = struct.pack(">hbbbbbbbbb", 2026, 10, 25, 12, 0, 0, 0, 0, 0, 0)

		with self.assertRaises(ValueError):
			Types.BIN_DATETIME().decode(raw, Serializer())

	def test_datetime_invalid_offset_minutes(self):
		raw = struct.pack(">hbbbbbbbbb", 2026, 10, 25, 12, 0, 0, 0, ord("+"), 5, 60)

		with self.assertRaises(ValueError):
			Types.BIN_DATETIME().decode(raw, Serializer())

	def test_resolution_golden(self):
		obj = Types.BIN_RESOLUTION(300, 600, ResolutionType.DPI)

		self.assertEqual(obj.encode().hex(), "0000012c0000025803")

	def test_resolution_decode(self):
		raw = struct.pack(">iib", 300, 600, ResolutionType.DPC.value)
		obj = decode_value(Types.BIN_RESOLUTION, raw)

		self.assertEqual(obj.x_feed, 300)
		self.assertEqual(obj.y_feed, 600)
		self.assertEqual(obj.resolution, ResolutionType.DPC)
		self.assertEqual(obj.type, ValueTags.BIN_RESOLUTION)

	def test_resolution_float_truncated(self):
		raw = Types.BIN_RESOLUTION(300.9, 600.1, ResolutionType.DPI).encode()

		self.assertEqual(raw, struct.pack(">iib", 300, 600, ResolutionType.DPI.value))

	def test_resolution_invalid_type(self):
		with self.assertRaises(AssertionError):
			Types.BIN_RESOLUTION(300, 600, 3).encode()

	def test_resolution_invalid_units(self):
		with self.assertRaises(ValueError):
			Types.BIN_RESOLUTION().decode(struct.pack(">iib", 300, 600, 9), Serializer())

	def test_resolution_repr(self):
		self.assertEqual(
			repr(Types.BIN_RESOLUTION(300, 600, ResolutionType.DPI)), "BIN_RESOLUTION(300, 600, ResolutionType.DPI)"
		)

	def test_range_golden(self):
		obj = Types.BIN_RANGE_OF_INT(1, 100)

		self.assertEqual(obj.encode().hex(), "0000000100000064")

	def test_range_decode(self):
		obj = decode_value(Types.BIN_RANGE_OF_INT, struct.pack(">ii", -5, 10))

		self.assertEqual(obj.minimum, -5)
		self.assertEqual(obj.maximum, 10)
		self.assertEqual(obj.type, ValueTags.BIN_RANGE_OF_INT)

	def test_range_wrong_length(self):
		with self.assertRaises(AssertionError):
			Types.BIN_RANGE_OF_INT().decode(b"\x00" * 4, Serializer())

	def test_range_repr(self):
		self.assertEqual(repr(Types.BIN_RANGE_OF_INT(1, 100)), "BIN_RANGE_OF_INT(1, 100)")


class UnitCollectionType(unittest.TestCase):
	def test_collection_empty(self):
		obj = Types.BIN_COLLECTION({})
		raw = obj.encode()

		self.assertEqual(raw.hex(), "3700000000")

		decoded = Types.BIN_COLLECTION()
		decoded.decode(b"", Serializer(raw))

		self.assertEqual(decoded.value, {})

	def test_collection_golden(self):
		obj = Types.BIN_COLLECTION({"media-source": Types.STR_KEYWORD("auto")})

		self.assertEqual(obj.encode().hex(), "4a0000000c6d656469612d736f75726365"
							"44000000046175746f"
							"3700000000")

	def test_collection_simple_decode(self):
		obj = Types.BIN_COLLECTION({"media-source": Types.STR_KEYWORD("auto")})
		decoded = Types.BIN_COLLECTION()
		decoded.decode(b"", Serializer(obj.encode()))

		self.assertIsInstance(decoded.value["media-source"], Types.STR_KEYWORD)
		self.assertEqual(decoded.value["media-source"].value, "auto")

	def test_collection_multiple_values(self):
		obj = Types.BIN_COLLECTION({"requested-attributes": [Types.STR_KEYWORD("all"), Types.STR_KEYWORD("none")]})
		decoded = Types.BIN_COLLECTION()
		decoded.decode(b"", Serializer(obj.encode()))

		values = decoded.value["requested-attributes"]

		self.assertIsInstance(values, list)
		self.assertEqual([value.value for value in values], ["all", "none"])

	def test_collection_nested(self):
		obj = Types.BIN_COLLECTION({"media-col": Types.BIN_COLLECTION({"media-source": Types.STR_KEYWORD("auto")})})
		decoded = Types.BIN_COLLECTION()
		decoded.decode(b"", Serializer(obj.encode()))

		nested = decoded.value["media-col"]

		self.assertIsInstance(nested, Types.BIN_COLLECTION)
		self.assertEqual(nested.value["media-source"].value, "auto")

	def test_collection_type(self):
		self.assertEqual(Types.BIN_COLLECTION().type, ValueTags.BIN_BEG_COLLECTION)

	def test_collection_requires_dict(self):
		with self.assertRaises(AssertionError):
			Types.BIN_COLLECTION([]).encode()

	def test_collection_decode_without_name(self):
		raw = b"\x44\x00\x00\x00\x04auto\x37\x00\x00\x00\x00"

		with self.assertRaises(RuntimeError):
			Types.BIN_COLLECTION().decode(b"", Serializer(raw))

	def test_collection_decode_delimiter(self):
		with self.assertRaises(RuntimeError):
			Types.BIN_COLLECTION().decode(b"", Serializer(b"\x01"))

	def test_collection_repr(self):
		self.assertEqual(repr(Types.BIN_COLLECTION({"a": "b"})), "BIN_COLLECTION({'a': 'b'})")

	def test_collection_to_string_empty(self):
		self.assertEqual(Types.BIN_COLLECTION({}).to_string("  ", 0), "BIN_COLLECTION({})")

	def test_collection_to_string(self):
		obj = Types.BIN_COLLECTION({"media-source": Types.STR_KEYWORD("auto")})

		self.assertEqual(obj.to_string("  ", 0), "BIN_COLLECTION({\n  media-source: STR_KEYWORD(\"auto\")\n})")


class UnitTypeRegistry(unittest.TestCase):
	def test_registry_covers_value_tags(self):
		for tag in ValueTags:
			if tag.name.startswith("_") or tag == ValueTags.BIN_END_COLLECTION:
				continue

			with self.subTest(tag = tag.name):
				self.assertIn(tag, Types.TAG_CODEC_MAP)

	def test_registry_types_match(self):
		for tag, cls in Types.TAG_CODEC_MAP.items():
			if tag == ValueTags.BIN_END_COLLECTION:
				continue

			with self.subTest(tag = tag.name):
				self.assertEqual(cls().type, tag)

	def test_end_collection_mapping_raises(self):
		factory = Types.TAG_CODEC_MAP[ValueTags.BIN_END_COLLECTION]

		with self.assertRaises(Types.MappingException) as context:
			factory()

		self.assertEqual(context.exception.message, "No proper mapping for BIN_END_COLLECTION")


class UnitBaseTypes(unittest.TestCase):
	def test_base_type_is_abstract(self):
		obj = Types.BaseType(ValueTags.STR_NAME)

		with self.assertRaises(NotImplementedError):
			obj.encode()

		with self.assertRaises(NotImplementedError):
			obj.decode(b"", None)

		with self.assertRaises(NotImplementedError):
			repr(obj)

	def test_base_value_repr(self):
		obj = Types.BaseValue(ValueTags.STR_NAME, "value")

		self.assertEqual(repr(obj), "BaseValue(value)")
		self.assertEqual(obj.to_string("  ", 0), "BaseValue(value)")


UNIT_CLASSES = [
	UnitOobTypes,
	UnitIntegerTypes,
	UnitStringTypes,
	UnitLanguageTypes,
	UnitBinaryTypes,
	UnitCollectionType,
	UnitTypeRegistry,
	UnitBaseTypes,
]
