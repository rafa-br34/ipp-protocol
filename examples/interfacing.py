import time
from ipp_protocol import Operations, DelimTags, Client, Types

client = Client(
	"ipp://addr:631/ipp/print",
	(2, 0),
	"ipp-protocol"
)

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

if not formats:
	print("Printer didn't return the document-format-supported list")
else:
	print(f"Printer supported formats: {formats}")

# Enqueue our print job
response = client.execute(
	Operations.PRINT_JOB,
	{
		DelimTags.OPERATION_ATTRIBUTES: {
			"attributes-charset":          Types.STR_CHARSET("utf-8"),
			"attributes-natural-language": Types.STR_NATURAL_LANG("en"),
			"requesting-user-name":        Types.STR_NAME("ipp-protocol"),
			# NOTE Some printers do not support the text/plain format.
			# Consider using other formats if that's the case.
			"document-format":             Types.STR_MIME_TYPE("text/plain"),
			"job-name":                    Types.STR_NAME("interfacing.py")
		},
		DelimTags.JOB_ATTRIBUTES: {
			# NOTE Some printers do not support "media-col" (PWG 5100.13 § 7.6) at all.
			# So removing this part might be needed depending on your printer.
			"media-col": Types.BIN_COLLECTION({
				"media-source": Types.STR_KEYWORD("auto") # Describes which media source (paper tray) to use (PWG 5100.13 § 7.6.5)
			})
		}
	},
	b"This is a test from the ipp-protocol Python library"
)
print(response)

job_request = {
	"attributes-charset":          Types.STR_CHARSET("utf-8"),
	"attributes-natural-language": Types.STR_NATURAL_LANG("en"),
	"requesting-user-name":        Types.STR_NAME("ipp-protocol"),
	"requested-attributes":        Types.STR_KEYWORD("all"),
	"my-jobs":                     Types.INT_BOOLEAN(True)
}

# Check if our print job is enqueued
response = client.execute(
	Operations.GET_JOBS,
	{
		DelimTags.OPERATION_ATTRIBUTES: {
			**job_request,
			"which-jobs": Types.STR_KEYWORD("all")
		}
	},
)
print(response)

# Give the printer some time to process it
time.sleep(60)

# Check what happened to our print job
response = client.execute(
	Operations.GET_JOBS,
	{
		DelimTags.OPERATION_ATTRIBUTES: {
			**job_request,
			"which-jobs": Types.STR_KEYWORD("all")
		}
	},
)
print(response)