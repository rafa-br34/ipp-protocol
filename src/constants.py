# RFC 8010 @ 3.1.1
# '>'  Use big-endian order
# 'bb' 2 8-bit values for denoting the version number (major, minor) (RFC 8010 @ 3.4.1)
# 'h'  16-bit signed value for operation/status code (RFC 8010 @ 3.4.2 & 3.4.3)
# 'i'  32-bit signed value for the request id (RFC 8010 @ 3.4.4)
STRUCT_IPP_HEADER = ">bbhi"

# RFC 2579 @ PAGE 18
STRUCT_DATE_AND_TIME = ">hbbbbbbbbb"

# RFC 8011 @ 5.1.16
STRUCT_RESOLUTION = ">iib"

# RFC 8011 @ 5.1.14
STRUCT_RANGE = ">ii"

# Constants
TEMPLATE_VERSION = (2, 0)
TEMPLATE_CHARSET = "utf-8"
TEMPLATE_LANGUAGE = "en-US"
TEMPLATE_IDENTITY = "PythonIPP"
