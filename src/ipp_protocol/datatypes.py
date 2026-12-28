import math
import struct
from datetime import datetime, timedelta, timezone

from .basetypes import BaseType, BaseValue
from .constants import STRUCT_DATE_AND_TIME, STRUCT_RANGE, STRUCT_RESOLUTION
from .enumerators import Enum, ResolutionType, ValueTags
from .representations import str_item, str_list, str_values
from .serializer import Serializer


class _OOB_BASE(BaseValue): # noqa: RUF100, S101
	def encode(self):
		return b""

	def decode(self, value, packet):
		assert len(value) == 0, "Out of bounds value received actual data"
		self.value = None


class _INT_BASE(BaseValue): # noqa: RUF100, S101
	def encode(self):
		return int(self.value).to_bytes(length = 4, byteorder = "big", signed = True)

	def decode(self, value, packet):
		self.value = int.from_bytes(value, "big", signed = True)


class _STR_BASE(BaseValue): # noqa: RUF100, S101
	def encode(self):
		assert isinstance(self.value, str), f"Expected str object for {self.__class__.__name__}"
		return self.value.encode()

	def decode(self, value, packet):
		self.value = value.decode()

	def __repr__(self):
		return f"{self.__class__.__name__}(\"{self.value}\")"


class _BIN_BASE(BaseValue): # noqa: RUF100, S101
	def encode(self):
		return self.value

	def decode(self, value, packet):
		self.value = value


class _BIN_WITH_LANG(BaseType): # noqa: RUF100, S101
	def __init__(self, obj_type, value, lang):
		super().__init__(obj_type)
		self.value = value
		self.lang = lang

	def decode(self, value, packet):
		data = Serializer(value)

		lang, _lang_size = data.rd_value()
		value, _value_size = data.rd_value()

		self.lang = lang.decode()
		self.value = value.decode()

	def encode(self):
		data = Serializer()

		data.wr_value(self.lang.encode())
		data.wr_value(self.value.encode())

		return data.finish()

	def __repr__(self):
		return f"{self.__class__.__name__}(\"{self.value}\", \"{self.lang}\")"


class OOB_UNSUPPORTED(_OOB_BASE): # noqa: RUF100, S101
	def __init__(self):
		super().__init__(ValueTags.OOB_UNSUPPORTED)


class OOB_UNKNOWN(_OOB_BASE): # noqa: RUF100, S101
	def __init__(self):
		super().__init__(ValueTags.OOB_UNKNOWN)


class OOB_NO_VALUE(_OOB_BASE): # noqa: RUF100, S101
	def __init__(self):
		super().__init__(ValueTags.OOB_NO_VALUE)


class INT_INTEGER(_INT_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.INT_INTEGER, value)


class INT_BOOLEAN(_INT_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.INT_BOOLEAN, value)

	def encode(self):
		if self.value:
			return b"\x01"
		else:
			return b"\x00"

	def decode(self, value, packet):
		assert len(value) == 1, "Incorrect input size for INT_BOOLEAN"
		self.value = value != b"\x00"


class INT_ENUMERATOR(_INT_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.INT_ENUMERATOR, value)

	def encode(self):
		value = self.value

		if isinstance(value, Enum):
			value = value.value

		return int(value).to_bytes(length = 4, byteorder = "big", signed = True)


class BIN_UNSPECIFIED(_BIN_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.BIN_UNSPECIFIED, value)


# RFC 8011 § 5.1.15
class BIN_DATETIME(BaseValue): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.BIN_DATETIME, value)

	def encode(self):
		assert isinstance(self.value, datetime), "Input value for BIN_DATETIME can only be datetime"
		dt = self.value
		offset = dt.utcoffset()

		if offset is None:
			off_mul = '+'
			off_hours = 0
			off_mins = 0
		else:
			minutes = int(offset.total_seconds() // 60)

			off_mul = minutes < 0 and '-' or '+'
			off_hours, off_mins = divmod(abs(minutes), 60)

		return struct.pack(
			STRUCT_DATE_AND_TIME, dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second, dt.microsecond // 100000,
			ord(off_mul), off_hours, off_mins
		)

	def decode(self, value, packet):
		assert len(value) == 11, "Incorrect input size for BIN_DATETIME."

		year, month, day, hour, minute, second, deci_second, off_mul, off_hours, off_mins = struct.unpack(
			STRUCT_DATE_AND_TIME, value
		)

		sign = {ord('+'): 1, ord('-'): -1}.get(off_mul)

		if sign is None:
			raise ValueError("Invalid timezone sign in BIN_DATETIME")

		if off_hours > 23 or off_mins > 59:
			raise ValueError("Invalid timezone offset in BIN_DATETIME")

		tz_delta = timedelta(hours = off_hours, minutes = off_mins) * sign
		self.value = datetime(
			year = year,
			month = month,
			day = day,
			hour = hour,
			minute = minute,
			second = second,
			microsecond = deci_second * 100000,
			tzinfo = timezone(tz_delta)
		)


# RFC 8011 § 5.1.16
class BIN_RESOLUTION(BaseType): # noqa: RUF100, S101
	def __init__(self, x_feed = None, y_feed = None, resolution = ResolutionType.DPI):
		super().__init__(ValueTags.BIN_RESOLUTION)

		self.resolution = resolution
		self.x_feed = x_feed
		self.y_feed = y_feed

	def encode(self):
		assert isinstance(self.x_feed, (int, float)) and isinstance(
			self.y_feed, (int, float)
		), "Expected integer value for BIN_RESOLUTION.x_feed and BIN_RESOLUTION.y_feed"
		assert isinstance(self.resolution, ResolutionType), "Expected ResolutionType for BIN_RESOLUTION.resolution"
		return struct.pack(STRUCT_RESOLUTION, int(self.x_feed), int(self.y_feed), self.resolution.value)

	def decode(self, value, packet):
		assert len(value) == struct.calcsize(STRUCT_RESOLUTION), "Incorrect input size for BIN_RESOLUTION"

		self.x_feed, self.y_feed, res_enum = struct.unpack(STRUCT_RESOLUTION, value)
		self.resolution = ResolutionType(res_enum)

	def __repr__(self):
		return f"BIN_RESOLUTION({self.x_feed}, {self.y_feed}, {self.resolution})"


# RFC 8011 § 5.1.14
class BIN_RANGE_OF_INT(BaseType): # noqa: RUF100, S101
	def __init__(self, minimum = None, maximum = None):
		super().__init__(ValueTags.BIN_RANGE_OF_INT)

		self.minimum = minimum
		self.maximum = maximum

	def encode(self):
		return struct.pack(STRUCT_RANGE, self.minimum, self.maximum)

	def decode(self, value, packet):
		assert len(value) == struct.calcsize(STRUCT_RANGE), "Incorrect input size for BIN_RANGE_OF_INT"
		self.minimum, self.maximum = struct.unpack(STRUCT_RANGE, value)

	def __repr__(self):
		return f"BIN_RANGE_OF_INT({self.minimum}, {self.maximum})"


class BIN_COLLECTION(BaseValue): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.BIN_BEG_COLLECTION, value)

	def encode(self):
		assert isinstance(self.value, dict), "Expected dict for BIN_COLLECTION.value"

		collection = Serializer()

		for key, val in self.value.items():
			collection.wr_attribute(ValueTags.STR_ATTR_NAME, None, key.encode(), False)
			collection.wr_class_attrib(None, val)

		collection.wr_attribute(ValueTags.BIN_END_COLLECTION, None, b"", False)

		return collection.finish()

	def decode(self, value, packet):
		collection = {}
		items = None
		name = None

		while True:
			tag = packet.rd_delimiter()

			if isinstance(tag, ValueTags):
				_name, val, _first = packet.rd_attribute()

				if tag in (ValueTags.STR_ATTR_NAME, ValueTags.BIN_END_COLLECTION) and items and len(items) == 1:
					collection[name] = items[0]

				if tag == ValueTags.STR_ATTR_NAME:
					items = []
					name = val.decode()

					collection[name] = items
				elif tag == ValueTags.BIN_END_COLLECTION:
					break
				elif items is not None:
					obj = TAG_CODEC_MAP[tag]()
					obj.decode(val, packet)
					items.append(obj)
				else:
					raise RuntimeError("Never got a STR_ATTR_NAME before values")
			else:
				raise RuntimeError("Found a delimiter tag while decoding BIN_COLLECTION") # noqa: TRY004

		self.value = collection

	def to_string(self, pad, mul):
		if len(self.value) == 0:
			return "BIN_COLLECTION(\x7B\x7D)"

		string = "BIN_COLLECTION(\x7B\n"
		string += str_values(self.value, pad, mul + 1)
		string += f"{pad * mul}\x7D)"

		return string

	def __repr__(self):
		return f"BIN_COLLECTION({self.value})"


class BIN_TEXT_WITH_LANG(_BIN_WITH_LANG): # noqa: RUF100, S101
	def __init__(self, value = None, lang = None):
		super().__init__(ValueTags.BIN_TEXT_WITH_LANG, value, lang)


class BIN_NAME_WITH_LANG(_BIN_WITH_LANG): # noqa: RUF100, S101
	def __init__(self, value = None, lang = None):
		super().__init__(ValueTags.BIN_NAME_WITH_LANG, value, lang)


class STR_NAME(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_NAME, value)


class STR_TEXT(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_TEXT, value)


class STR_KEYWORD(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_KEYWORD, value)


class STR_URI(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_URI, value)


class STR_URI_SCHEME(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_URI_SCHEME, value)


class STR_CHARSET(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_CHARSET, value)


class STR_NATURAL_LANG(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_NATURAL_LANG, value)


class STR_MIME_TYPE(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_MIME_TYPE, value)


class STR_ATTR_NAME(_STR_BASE): # noqa: RUF100, S101
	def __init__(self, value = None):
		super().__init__(ValueTags.STR_ATTR_NAME, value)


class MappingException(RuntimeError):
	def __init__(self, message):
		self.message = message

	def __call__(self, *args, **kwds):
		raise self


TAG_CODEC_MAP = {
	ValueTags.OOB_UNSUPPORTED: OOB_UNSUPPORTED,
	ValueTags.OOB_UNKNOWN: OOB_UNKNOWN,
	ValueTags.OOB_NO_VALUE: OOB_NO_VALUE,
	ValueTags.INT_INTEGER: INT_INTEGER,
	ValueTags.INT_BOOLEAN: INT_BOOLEAN,
	ValueTags.INT_ENUMERATOR: INT_ENUMERATOR,
	ValueTags.BIN_UNSPECIFIED: BIN_UNSPECIFIED,
	ValueTags.BIN_DATETIME: BIN_DATETIME,
	ValueTags.BIN_RESOLUTION: BIN_RESOLUTION,
	ValueTags.BIN_RANGE_OF_INT: BIN_RANGE_OF_INT,
	ValueTags.BIN_BEG_COLLECTION: BIN_COLLECTION,
	ValueTags.BIN_TEXT_WITH_LANG: BIN_TEXT_WITH_LANG,
	ValueTags.BIN_NAME_WITH_LANG: BIN_NAME_WITH_LANG,
	ValueTags.BIN_END_COLLECTION: MappingException("No proper mapping for BIN_END_COLLECTION"),
	ValueTags.STR_TEXT: STR_TEXT,
	ValueTags.STR_NAME: STR_NAME,
	ValueTags.STR_KEYWORD: STR_KEYWORD,
	ValueTags.STR_URI: STR_URI,
	ValueTags.STR_URI_SCHEME: STR_URI_SCHEME,
	ValueTags.STR_CHARSET: STR_CHARSET,
	ValueTags.STR_NATURAL_LANG: STR_NATURAL_LANG,
	ValueTags.STR_MIME_TYPE: STR_MIME_TYPE,
	ValueTags.STR_ATTR_NAME: STR_ATTR_NAME
}
