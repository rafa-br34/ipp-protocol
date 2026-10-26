import unittest

import ipp_protocol.ipp as ipp

from ipp_protocol.enumerators import DelimTags, Operations, ResolutionType, StatusCodes, ValueTags


class UnitOperations(unittest.TestCase):
	def test_expected_values(self):
		cases = {
			Operations.PRINT_JOB: 0x0002,
			Operations.PRINT_URI: 0x0003,
			Operations.CREATE_JOB: 0x0005,
			Operations.SEND_DOCUMENT: 0x0006,
			Operations.CANCEL_JOB: 0x0008,
			Operations.GET_JOBS: 0x000A,
			Operations.GET_PRINTER_ATTRIBUTES: 0x000B,
			Operations.PAUSE_PRINTER: 0x0010,
			Operations.PURGE_JOBS: 0x0012
		}

		for operation, value in cases.items():
			with self.subTest(operation = operation.name):
				self.assertEqual(operation.value, value)

	def test_unique_values(self):
		self.assertEqual(len(Operations.__members__), len({member.value for member in Operations}))

	def test_is_enum(self):
		self.assertIsInstance(Operations.PRINT_JOB, Operations)


class UnitDelimiters(unittest.TestCase):
	def test_expected_values(self):
		cases = {
			DelimTags.OPERATION_ATTRIBUTES: 0x01,
			DelimTags.JOB_ATTRIBUTES: 0x02,
			DelimTags.END_OF_ATTRIBUTES: 0x03,
			DelimTags.PRINTER_ATTRIBUTES: 0x04,
			DelimTags.UNSUPPORTED_ATTRIBUTES: 0x05,
			DelimTags.SUBSCRIPTION_ATTRIBUTES: 0x06,
			DelimTags.EVENT_NOTIFICATION_ATTRIBUTES: 0x07,
			DelimTags.RESOURCE_ATTRIBUTES: 0x08,
			DelimTags.DOCUMENT_ATTRIBUTES: 0x09,
			DelimTags.SYSTEM_ATTRIBUTES: 0x0A
		}

		for tag, value in cases.items():
			with self.subTest(tag = tag.name):
				self.assertEqual(tag.value, value)

	def test_unique_values(self):
		self.assertEqual(len(DelimTags.__members__), len({member.value for member in DelimTags}))

	def test_all_are_delimiters(self):
		for tag in DelimTags:
			with self.subTest(tag = tag.name):
				self.assertLess(tag.value, 0x10)


class UnitValueTags(unittest.TestCase):
	def test_expected_values(self):
		cases = {
			ValueTags.OOB_UNSUPPORTED: 0x10,
			ValueTags.OOB_UNKNOWN: 0x12,
			ValueTags.OOB_NO_VALUE: 0x13,
			ValueTags.INT_INTEGER: 0x21,
			ValueTags.INT_BOOLEAN: 0x22,
			ValueTags.INT_ENUMERATOR: 0x23,
			ValueTags.BIN_UNSPECIFIED: 0x30,
			ValueTags.BIN_DATETIME: 0x31,
			ValueTags.BIN_RESOLUTION: 0x32,
			ValueTags.BIN_RANGE_OF_INT: 0x33,
			ValueTags.BIN_COLLECTION: 0x34,
			ValueTags.BIN_TEXT_WITH_LANG: 0x35,
			ValueTags.BIN_NAME_WITH_LANG: 0x36,
			ValueTags.BIN_END_COLLECTION: 0x37,
			ValueTags.STR_TEXT: 0x41,
			ValueTags.STR_NAME: 0x42,
			ValueTags.STR_KEYWORD: 0x44,
			ValueTags.STR_URI: 0x45,
			ValueTags.STR_URI_SCHEME: 0x46,
			ValueTags.STR_CHARSET: 0x47,
			ValueTags.STR_NATURAL_LANG: 0x48,
			ValueTags.STR_MIME_TYPE: 0x49,
			ValueTags.STR_ATTR_NAME: 0x4A
		}

		for tag, value in cases.items():
			with self.subTest(tag = tag.name):
				self.assertEqual(tag.value, value)

	def test_collection_alias(self):
		self.assertIs(ValueTags.BIN_COLLECTION, ValueTags.BIN_BEG_COLLECTION)
		self.assertEqual(ValueTags.BIN_COLLECTION.value, 0x34)

	def test_range_markers(self):
		self.assertEqual(ValueTags._OOB_START.value, 0x10)
		self.assertEqual(ValueTags._OOB_STOP.value, 0x13)
		self.assertEqual(ValueTags._INT_START.value, 0x20)
		self.assertEqual(ValueTags._INT_STOP.value, 0x2F)
		self.assertEqual(ValueTags._BIN_START.value, 0x30)
		self.assertEqual(ValueTags._BIN_STOP.value, 0x3F)
		self.assertEqual(ValueTags._STR_START.value, 0x40)
		self.assertEqual(ValueTags._STR_STOP.value, 0x5F)

	def test_unique_canonical_values(self):
		canonical = [tag for tag in ValueTags if not tag.name.startswith("_")]

		self.assertEqual(len(canonical), len({tag.value for tag in canonical}))


class UnitStatusCodes(unittest.TestCase):
	def test_expected_values(self):
		cases = {
			StatusCodes.SUCCESSFUL_OK: 0x0000,
			StatusCodes.SUCCESSFUL_IGNORED_ATTRIBUTES: 0x0001,
			StatusCodes.SUCCESSFUL_EVENTS_COMPLETE: 0x0007,
			StatusCodes.CLIENT_BAD_REQUEST: 0x0400,
			StatusCodes.CLIENT_NOT_AUTHENTICATED: 0x0402,
			StatusCodes.CLIENT_NOT_FOUND: 0x0406,
			StatusCodes.SERVER_INTERNAL_ERROR: 0x0500,
			StatusCodes.SERVER_UNSUPPORTED_VERSION: 0x0503,
			StatusCodes.SERVER_BUSY: 0x0507,
			StatusCodes.SERVER_TOO_MANY_DOCUMENTS: 0x050C
		}

		for code, value in cases.items():
			with self.subTest(code = code.name):
				self.assertEqual(code.value, value)

	def test_unique_values(self):
		self.assertEqual(len(StatusCodes.__members__), len({member.value for member in StatusCodes}))

	def test_ranges(self):
		self.assertLess(StatusCodes.SUCCESSFUL_OK.value, 0x0100)
		self.assertGreaterEqual(StatusCodes.CLIENT_BAD_REQUEST.value, 0x0400)
		self.assertLess(StatusCodes.CLIENT_BAD_REQUEST.value, 0x0500)
		self.assertGreaterEqual(StatusCodes.SERVER_INTERNAL_ERROR.value, 0x0500)
		self.assertLess(StatusCodes.SERVER_INTERNAL_ERROR.value, 0x0600)


class UnitResolutionType(unittest.TestCase):
	def test_values(self):
		self.assertEqual(ResolutionType.DPI.value, 0x03)
		self.assertEqual(ResolutionType.DPC.value, 0x04)


class UnitHelpers(unittest.TestCase):
	def test_check_range(self):
		self.assertTrue(
			ipp.check_range(
				StatusCodes.SUCCESSFUL_OK, StatusCodes.SUCCESSFUL_OK, StatusCodes.SUCCESSFUL_EVENTS_COMPLETE
			)
		)
		self.assertFalse(
			ipp.check_range(StatusCodes.SERVER_BUSY, StatusCodes.SUCCESSFUL_OK, StatusCodes.SUCCESSFUL_EVENTS_COMPLETE)
		)
		self.assertTrue(
			ipp.check_range(
				StatusCodes.CLIENT_BAD_REQUEST, StatusCodes.CLIENT_BAD_REQUEST, StatusCodes.CLIENT_NOT_FETCHABLE
			)
		)

	def test_class_name(self):
		self.assertEqual(ipp.class_name(1), "int")
		self.assertEqual(ipp.class_name("text"), "str")
		self.assertEqual(ipp.class_name(Operations.PRINT_JOB), "Operations")


UNIT_CLASSES = [
	UnitOperations,
	UnitDelimiters,
	UnitValueTags,
	UnitStatusCodes,
	UnitResolutionType,
	UnitHelpers,
]
