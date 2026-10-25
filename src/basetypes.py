class BaseType:
	def __init__(self, obj_type):
		self.type = obj_type

	def encode(self):
		raise NotImplementedError("Tried to call BaseType::encode")

	def decode(self, value: bytes, packet):
		raise NotImplementedError("Tried to call BaseType::decode")

	def to_string(self, _pad, _mul):
		return self.__repr__()

	def __repr__(self):
		raise NotImplementedError("Tried to call BaseType::__repr__")


class BaseValue(BaseType):
	def __init__(self, obj_type, obj_value = None):
		self.value = obj_value
		self.type = obj_type

	def __repr__(self):
		return f"{self.__class__.__name__}({self.value})"
