import requests

from ipp_protocol import DelimTags, Operations, Serializer, ValueTags

# In this example we use the Packet class (from serializer.py) to write and read a packet
# Check RFC 8010 & RFC 8011 for more information
# For more advanced use cases the IANA IPP registry might be useful (https://www.iana.org/assignments/ipp-registrations/ipp-registrations.xhtml)

pkt = Serializer()
pkt.wr_header(
	(2, 0), # Protocol version (major, minor)
	Operations.GET_PRINTER_ATTRIBUTES, # Desired operation
	0x12345678 # Request identifier
)

pkt.wr_delimiter(DelimTags.OPERATION_ATTRIBUTES)

# wr_attributes can also be used to write a Iterable of bytes
# yapf: disable
pkt.wr_attribute(ValueTags.STR_CHARSET,      "attributes-charset",          b"utf-8")
pkt.wr_attribute(ValueTags.STR_NATURAL_LANG, "attributes-natural-language", b"en")
pkt.wr_attribute(ValueTags.STR_KEYWORD,      "requested-attributes",        b"all")
pkt.wr_attribute(ValueTags.STR_NAME,         "requesting-user-name",        b"ipp-protocol")
pkt.wr_attribute(ValueTags.STR_URI,          "printer-uri",                 b"ipp://addr:631/ipp/print")
# yapf: enable

pkt.wr_delimiter(DelimTags.END_OF_ATTRIBUTES)

pkt.wr_bytes(b"") # Payload (if any)

# RFC 8010 § 4
response = requests.post(
	url = "http://addr:631/ipp/print",
	data = pkt.finish(),
	headers = {
		"User-Agent": "ipp-protocol",
		"Content-Type": "application/ipp",
		"Accept": "application/ipp, text/plain, */*",
	}
)

pkt.load(response.content)

(major, minor, status, ident) = pkt.rd_header()

print(f"Response:\n  Version: {major}.{minor}\n  Status: {status}\n  Identifier: 0x{ident:08X}")

while True:
	tag = pkt.rd_delimiter()

	if isinstance(tag, DelimTags):
		print(f"DELIMITER({tag.name})")

		if tag == DelimTags.END_OF_ATTRIBUTES:
			break
	else:
		key, val, first = pkt.rd_attribute()

		if first:
			print(f"  {key.decode()} ({tag.name}):\n    {val}")
		else:
			print(f"    {val} ({tag.name})")
