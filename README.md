# ipp-protocol

A pure Python implementation of the Internet Printing Protocol (IPP).

[![Tests](https://github.com/rafa-br34/ipp-protocol/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/rafa-br34/ipp-protocol/actions/workflows/tests.yml)
[![Coverage](https://codecov.io/gh/rafa-br34/ipp-protocol/branch/main/graph/badge.svg)](https://codecov.io/gh/rafa-br34/ipp-protocol)
[![PyPI](https://img.shields.io/pypi/v/ipp-protocol?color=blue&label=PyPI)](https://pypi.org/project/ipp-protocol/)
[![Downloads](https://img.shields.io/pypi/dm/ipp-protocol)](https://pypistats.org/packages/ipp-protocol)

## Table of Contents

- [ipp-protocol](#ipp-protocol)
  - [Table of Contents](#table-of-contents)
  - [Installing](#installing)
  - [Usage](#usage)
    - [Example](#example)
  - [References](#references)

## Installing

You can install ipp-protocol from PyPI using

```bash
pip install ipp-protocol
```

Alternatively, you can install directly from the repository using

```bash
pip install git+https://github.com/rafa-br34/ipp-protocol.git
```

## Usage

For more usage examples check [examples](/examples).

### Example

```py
from ipp_protocol import Client, DelimTags, Operations, Types

client = Client("ipp://addr:631/ipp/print", (2, 0), "ipp-protocol")

# Get the printer attributes
response = client.execute(
  Operations.GET_PRINTER_ATTRIBUTES,
  {
    DelimTags.OPERATION_ATTRIBUTES: {
      "requested-attributes": Types.STR_KEYWORD("all") # RFC 8011 § 4.2.5.1
    }
  }
)
print(response)

formats = response.get_group_attr(DelimTags.PRINTER_ATTRIBUTES, "document-format-supported")
print(f"Printer supported formats: {formats}")

# Enqueue our print job
response = client.execute(
  Operations.PRINT_JOB,
  {
    DelimTags.OPERATION_ATTRIBUTES: {
      "attributes-charset": Types.STR_CHARSET("utf-8"),
      "attributes-natural-language": Types.STR_NATURAL_LANG("en"),
      "requesting-user-name": Types.STR_NAME("ipp-protocol"),
      # NOTE Some printers do not support the text/plain format.
      # Consider using other formats if that's the case.
      "document-format": Types.STR_MIME_TYPE("text/plain"),
      "job-name": Types.STR_NAME("interfacing.py")
    },
    DelimTags.JOB_ATTRIBUTES: {
      # NOTE Some printers do not support "media-col" (PWG 5100.13 § 7.6) at all.
      # So removing this part might be needed depending on your printer.
      "media-col":
      Types.BIN_COLLECTION(
        {
          "media-source":
          Types.STR_KEYWORD("auto") # Describes which media source (paper tray) to use (PWG 5100.13 § 7.6.5)
        }
      )
    }
  },
  b"This is a test from the ipp-protocol Python library"
)
print(response)
```

## References

The following references were used while building this project:

- [How to Use the Internet Printing Protocol](https://www.pwg.org/ipp/ippguide.pdf) (IPP guide)
- [IANA IPP Registrations](https://www.iana.org/assignments/ipp-registrations/ipp-registrations.xhtml) (IPP attributes, operations, status codes, and tags)
- [RFC 2579](https://datatracker.ietf.org/doc/html/rfc2579) (Textual Conventions for SMIv2)
- [RFC 2617](https://datatracker.ietf.org/doc/html/rfc2617) (HTTP Authentication: Basic and Digest Access Authentication)
- [RFC 3380](https://datatracker.ietf.org/doc/html/rfc3380) (Internet Printing Protocol (IPP): Job and Printer Set Operations)
- [RFC 3995](https://datatracker.ietf.org/doc/html/rfc3995) (Internet Printing Protocol (IPP): Event Notifications and Subscriptions)
- [RFC 3996](https://datatracker.ietf.org/doc/html/rfc3996) (Internet Printing Protocol (IPP): The 'ippget' Delivery Method for Event Notifications)
- [RFC 3998](https://datatracker.ietf.org/doc/html/rfc3998) (Internet Printing Protocol (IPP): Job and Printer Administrative Operations)
- [RFC 6750](https://datatracker.ietf.org/doc/html/rfc6750) (The OAuth 2.0 Authorization Framework: Bearer Token Usage)
- [RFC 8010](https://datatracker.ietf.org/doc/html/rfc8010) (Internet Printing Protocol/1.1: Encoding and Transport)
- [RFC 8011](https://datatracker.ietf.org/doc/html/rfc8011) (Internet Printing Protocol/1.1: Model and Semantics)
- [PWG 5100.5](https://ftp.pwg.org/pub/pwg/candidates/cs-ippdocobject12-20240517-5100.5.pdf) (IPP Document Object v1.2)
- [PWG 5100.7](https://ftp.pwg.org/pub/pwg/candidates/cs-ippjobext21-20230210-5100.7.pdf) (IPP Job Extensions v2.1)
- [PWG 5100.13](https://ftp.pwg.org/pub/pwg/candidates/cs-ippnodriver20-20230301-5100.13.pdf) (IPP Driver Replacement Extensions v2.0)
- [PWG 5100.16](https://ftp.pwg.org/pub/pwg/candidates/cs-ipptrans11-20200327-5100.16.pdf) (IPP Transaction-Based Printing Extensions v1.1)
- [PWG 5100.18](https://ftp.pwg.org/pub/pwg/candidates/cs-ippinfra11-20250502-5100.18.pdf) (IPP Shared Infrastructure Extensions v1.1)
- [PWG 5100.22](https://ftp.pwg.org/pub/pwg/candidates/cs-ippsystem11-20250328-5100.22.pdf) (IPP System Service v1.1)
