# In-memory store of revoked (blacklisted) refresh tokens.
# NOTE: process-local — fine for a single instance. A multi-instance
# deployment would back this with Redis or a database table instead.
blacklisted_tokens: set[str] = set()
