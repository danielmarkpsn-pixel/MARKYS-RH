"""Password hashing tuned for the Cloudflare Workers memory budget.

Argon2id remains the only accepted password hash format for this new
installation. Parameters meet the OWASP baseline while avoiding Django's
100 MiB default memory allocation in a 128 MiB Worker.
"""
from django.contrib.auth.hashers import Argon2PasswordHasher


class CloudflareArgon2PasswordHasher(Argon2PasswordHasher):
    time_cost = 2
    memory_cost = 19 * 1024
    parallelism = 1
