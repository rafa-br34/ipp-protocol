import random
import string

from ipp_protocol.constants import STRUCT_IPP_HEADER
from ipp_protocol.enumerators import DelimTags
from ipp_protocol.serializer import Serializer


def random_text(max_length: int = 32) -> str:
	length = random.randint(1, max_length)
	alphabet = string.ascii_letters + string.digits + " -_.:/"

	return "".join(random.choice(alphabet) for _ in range(length))


def write_groups(packet: Serializer, groups: dict):
	for tag, attributes in groups.items():
		packet.wr_delimiter(tag)

		for key, value in attributes.items():
			packet.wr_class_attrib(key, value)


def encode_message(version, code, identifier, groups: dict | None = None, data: bytes = b""):
	packet = Serializer()

	packet.wr_struct(STRUCT_IPP_HEADER, *version, getattr(code, "value", code), identifier)
	write_groups(packet, groups or {})
	packet.wr_delimiter(DelimTags.END_OF_ATTRIBUTES)

	if data:
		packet.wr_bytes(data)

	return packet.finish()
