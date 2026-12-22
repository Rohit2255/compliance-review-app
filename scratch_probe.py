from app.pii.detector import build_analyzer
from app.pii.masker import mask

# (description, text, the secret that must NOT survive masking)
CASES = [
    ("lowercase name",        "client jane smith signed the form.",              "jane smith"),
    ("ALL CAPS name",         "Agreement for JANE SMITH today.",                 "JANE SMITH"),
    ("first name only",       "Please call Jane about the account.",             "Jane"),
    ("initial + surname",     "Signed by J. Smith on Monday.",                   "Smith"),
    ("indian name",           "Client Rajesh Kumar approved the transfer.",      "Rajesh Kumar"),
    ("SSN no dashes",         "SSN 987654321 is on file.",                       "987654321"),
    ("SSN with spaces",       "SSN 987 65 4321 is on file.",                     "987 65 4321"),
    ("phone with brackets",   "Call (212) 456-7890 today.",                      "456-7890"),
    ("intl phone",            "Call +91 98765 43210 today.",                     "98765 43210"),
    ("spelled-out email",     "Write to jane at example dot com.",               "jane at example dot com"),
    ("plain account number",  "Account 99120045 is overdrawn.",                  "99120045"),
    ("indian address",        "Lives at Flat 4B, Linking Road, Bandra West.",    "Linking Road"),
    ("rupee amount",          "Rajesh Kumar holds Rs. 5,00,000 in the fund.",    "5,00,000"),
    ("name split by newline", "Jane\nSmith signed.",                             "Smith"),
]

analyzer = build_analyzer()
leaks = 0
for desc, text, secret in CASES:
    masked = mask(text, analyzer).masked_text
    leaked = secret in masked
    leaks += leaked
    print(f"{'LEAK ' if leaked else 'ok   '} {desc:22} -> {masked!r}")
print(f"\n{leaks} of {len(CASES)} leaked")