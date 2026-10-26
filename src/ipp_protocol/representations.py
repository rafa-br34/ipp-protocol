def str_item(val, pad, mul):
	return val.to_string(pad, mul)


def str_list(obj, pad, mul):
	string = ""

	for idx, val in enumerate(obj):
		sep = idx != 0 and ',' or ''

		string += f"{sep}\n{pad * mul}{str_item(val, pad, mul)}"

	return string


def str_values(obj, pad, mul):
	string = ""
	padding = pad * mul

	for idx, (key, val) in enumerate(obj.items()):
		sep = idx != 0 and ",\n" or ''

		if isinstance(val, list) and len(val) == 1:
			string += f"{sep}{padding}{key}: {str_item(val[0], pad, mul)}"
		elif isinstance(val, list) and len(val) > 1:
			string += f"{sep}{padding}{key}: ["
			string += str_list(val, pad, mul + 1)
			string += f"\n{padding}]"
		else:
			string += f"{sep}{padding}{key}: {str_item(val, pad, mul)}"

	return string + '\n'


def str_groups(obj, pad, mul):
	string = ""
	padding = pad * mul

	for idx, (key, val) in enumerate(obj.items()):
		sep = idx != 0 and '\n' or ''

		string += f"{sep}{padding}{key}: \x7B\n"
		string += str_values(val, pad, mul + 1)
		string += f"{padding}\x7D"

	return string
