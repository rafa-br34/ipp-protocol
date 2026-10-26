import unittest

from ipp_protocol.enumerators import DelimTags
from ipp_protocol.representations import str_groups, str_item, str_list, str_values


class Dummy:
	def __init__(self, value):
		self.value = value

	def to_string(self, _pad, _mul):
		return f"Dummy({self.value})"

	def __repr__(self):
		return f"Dummy({self.value})"


class UnitRepresentations(unittest.TestCase):
	def test_str_item(self):
		self.assertEqual(str_item(Dummy("x"), "  ", 0), "Dummy(x)")
		self.assertEqual(str_item(Dummy(1), "\t", 3), "Dummy(1)")

	def test_str_list_empty(self):
		self.assertEqual(str_list([], "  ", 1), "")

	def test_str_list_single(self):
		self.assertEqual(str_list([Dummy("a")], "  ", 1), "\n  Dummy(a)")

	def test_str_list_multiple(self):
		self.assertEqual(str_list([Dummy("a"), Dummy("b")], "  ", 2), "\n    Dummy(a),\n    Dummy(b)")

	def test_str_values_single(self):
		self.assertEqual(str_values({"key": Dummy("a")}, "  ", 1), "  key: Dummy(a)\n")

	def test_str_values_multiple_keys(self):
		self.assertEqual(
			str_values({
				"first": Dummy(1),
				"second": Dummy(2)
			}, "  ", 1), "  first: Dummy(1),\n  second: Dummy(2)\n"
		)

	def test_str_values_list(self):
		self.assertEqual(
			str_values({"key": [Dummy("a"), Dummy("b")]}, "  ", 1), "  key: [\n    Dummy(a),\n    Dummy(b)\n  ]\n"
		)

	def test_str_values_single_item_list_is_collapsed(self):
		self.assertEqual(str_values({"key": [Dummy("a")]}, "  ", 1), "  key: Dummy(a)\n")

	def test_str_groups(self):
		groups = {DelimTags.OPERATION_ATTRIBUTES: {"attributes-charset": Dummy("utf-8")}}

		self.assertEqual(
			str_groups(groups, "  ", 0), "DelimTags.OPERATION_ATTRIBUTES: {\n  attributes-charset: Dummy(utf-8)\n}"
		)

	def test_str_groups_multiple(self):
		groups = {DelimTags.OPERATION_ATTRIBUTES: {"a": Dummy(1)}, DelimTags.PRINTER_ATTRIBUTES: {"b": Dummy(2)}}

		self.assertEqual(
			str_groups(groups, "  ", 0), "DelimTags.OPERATION_ATTRIBUTES: {\n  a: Dummy(1)\n}\n"
			"DelimTags.PRINTER_ATTRIBUTES: {\n  b: Dummy(2)\n}"
		)

	def test_str_groups_indent(self):
		groups = {DelimTags.JOB_ATTRIBUTES: {"job-name": Dummy("test")}}

		self.assertEqual(str_groups(groups, "  ", 1), "  DelimTags.JOB_ATTRIBUTES: {\n    job-name: Dummy(test)\n  }")

	def test_empty_values(self):
		self.assertEqual(str_values({}, "  ", 0), "\n")
		self.assertEqual(str_groups({}, "  ", 0), "")


UNIT_CLASSES = [
	UnitRepresentations,
]
