import struct
from typing import Iterator

from .basetypes import BaseType
from .constants import STRUCT_IPP_HEADER
from .enumerators import DelimTags, Operations, ValueTags


class Serializer:
	def __init__(self, content: bytes | None = None):
		self.content = content or bytes()
		self.pointer = int()

	#
	# General purpose datatypes
	#

	def load(self, content):
		self.content = content
		self.pointer = int()

	def clear(self):
		self.content = bytes()
		self.pointer = int()

	def remaining(self):
		return len(self.content) - self.pointer

	def finish(self):
		return self.content

	def wr_bytes(self, value: bytes):
		self.content += value
		self.pointer += len(value)

	def rd_bytes(self, count: int):
		value = self.content[self.pointer:self.pointer + count]
		self.pointer += count

		return value

	def wr_struct(self, pattern: str, *args, **kwargs):
		value = struct.pack(pattern, *args, **kwargs)
		self.content += value
		self.pointer += len(value)

	def rd_struct(self, pattern: str):
		return struct.unpack(pattern, self.rd_bytes(struct.calcsize(pattern)))

	def wr_int(self, val: int, size: int, signed: bool):
		self.content += val.to_bytes(size, "big", signed = signed)
		self.pointer += size

	def rd_int(self, size: int, signed: bool):
		return int.from_bytes(self.rd_bytes(size), "big", signed = signed)

	def wr_ui8(self, val: int):
		self.wr_int(val, 1, False)

	def rd_ui8(self):
		return self.rd_int(1, False)

	def wr_si8(self, val: int):
		self.wr_int(val, 1, True)

	def rd_si8(self):
		return self.rd_int(1, True)

	def wr_ui16(self, val: int):
		self.wr_int(val, 2, False)

	def rd_ui16(self):
		return self.rd_int(2, False)

	def wr_si16(self, val: int):
		self.wr_int(val, 2, True)

	def rd_si16(self):
		return self.rd_int(2, True)

	def wr_ui32(self, val: int):
		self.wr_int(val, 4, False)

	def rd_ui32(self):
		return self.rd_int(4, False)

	def wr_si32(self, val: int):
		self.wr_int(val, 4, True)

	def rd_si32(self):
		return self.rd_int(4, True)

	#
	# Protocol structures
	#

	def wr_header(self, version: tuple[int, int], operation: Operations, identifier: int):
		self.wr_struct(STRUCT_IPP_HEADER, *version, operation.value, identifier)

	def rd_header(self):
		return self.rd_struct(STRUCT_IPP_HEADER)

	def wr_delimiter(self, del_tag: DelimTags):
		self.wr_ui8(del_tag.value)

	def rd_delimiter(self) -> ValueTags | DelimTags:
		delimiter = self.rd_ui8()

		if delimiter < 0x10:
			return DelimTags(delimiter)
		else:
			return ValueTags(delimiter)

	def rd_value(self):
		length = self.rd_si16()
		value = self.rd_bytes(length)

		return (value, length)

	def wr_value(self, value: bytes):
		self.wr_si16(len(value))
		self.wr_bytes(value)

	def rd_attribute(self):
		key, key_len = self.rd_value()
		val, _val_len = self.rd_value()

		return key, val, key_len != 0

	def wr_attribute(self, tag: ValueTags, key: str | None, val: bytes, first = True):
		self.wr_ui8(tag.value)

		if key and first:
			key_enc = key.encode()

			self.wr_si16(len(key_enc))
			self.wr_bytes(key_enc)
		else:
			self.wr_bytes(b"\x00\x00")

		self.wr_ui16(len(val))
		self.wr_bytes(val)

	def wr_attributes(self, tag: ValueTags, key: str, vals: list[bytes]):
		for idx, val in enumerate(vals):
			self.wr_attribute(tag, key, val, idx == 0)

	def wr_class_value(self, key: str | None, val: BaseType, first: bool):
		# RFC 8010 § 3.5.4 A collection starts with a zero-length value, the members follow it inline.
		if val.type == ValueTags.BIN_BEG_COLLECTION:
			self.wr_attribute(val.type, key, b"", first)
			self.wr_bytes(val.encode())
		else:
			self.wr_attribute(val.type, key, val.encode(), first)

	def wr_class_attrib(self, key: str | None, vals: BaseType | Iterator[BaseType]):
		if isinstance(vals, (list, tuple, set, map)):
			for idx, val in enumerate(vals):
				self.wr_class_value(key, val, idx == 0)
		elif isinstance(vals, BaseType):
			self.wr_class_value(key, vals, True)
		else:
			raise TypeError(
				"Value received in wr_class_attrib can only be a iterable (list, tuple, set, map) or a class derived from BaseType"
			)
