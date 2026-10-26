import re
from enum import Enum


# https://www.iana.org/assignments/http-authschemes/http-authschemes.xhtml
class ChallengeSchemes(Enum):
	CS_BASIC = "Basic"
	CS_BEARER = "Bearer"
	CS_CONCEALED = "Concealed"
	CS_DIGEST = "Digest"
	CS_DPOP = "DPoP"
	CS_GNAP = "GNAP"
	CS_HOBA = "HOBA"
	CS_MUTUAL = "Mutual"
	CS_NEGOTIATE = "Negotiate"
	CS_OAUTH = "OAuth"
	CS_PRIVATE_TOKEN = "PrivateToken"
	CS_SCRAM_SHA1 = "SCRAM-SHA-1"
	CS_SCRAM_SHA256 = "SCRAM-SHA-256"
	CS_VAPID = "vapid"


class Challenge:
	def __init__(self, scheme):
		self.scheme = scheme


class Authentication:
	def __init__(self, username, password):
		self.username = username
		self.password = password

	def parse_authorization(self, header):
		challenge = None

		for item in re.split(r"[\s,]+", header):
			if item in ChallengeSchemes:
				challenge = Challenge(ChallengeSchemes(item))
				continue

			assert challenge
