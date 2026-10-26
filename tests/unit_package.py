import unittest

import ipp_protocol

from ipp_protocol import (
	Client,
	DelimTags,
	Operations,
	Request,
	Response,
	Serializer,
	StatusCodes,
	Types,
	ValueTags,
)


class UnitPackage(unittest.TestCase):
	def test_version(self):
		self.assertEqual(ipp_protocol.__version__, "0.1.0")

	def test_public_exports(self):
		exports = {
			"Client": Client,
			"DelimTags": DelimTags,
			"Operations": Operations,
			"Request": Request,
			"Response": Response,
			"Serializer": Serializer,
			"StatusCodes": StatusCodes,
			"Types": Types,
			"ValueTags": ValueTags
		}

		for name, value in exports.items():
			with self.subTest(name = name):
				self.assertIs(getattr(ipp_protocol, name), value)

	def test_all_exports_exist(self):
		for name in ipp_protocol.__all__:
			with self.subTest(name = name):
				self.assertTrue(hasattr(ipp_protocol, name))

	def test_types_is_datatypes(self):
		self.assertIs(Types, ipp_protocol.datatypes)


UNIT_CLASSES = [
	UnitPackage,
]
