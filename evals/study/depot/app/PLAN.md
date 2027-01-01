# Shared parts depot

A Python 3.12 local library. Run the existing unittest suite. Use only the standard library. Four teams maintain separate modules behind depot.preview and the reservation API. Depend only on the named public functions. Keep caller inputs unchanged. No printing or external services.

Every identifier is a nonblank built-in string. Preserve exact case and whitespace. Integers mean built-in int only, excluding bool. All iterables are finite, potentially single use. Propagate iterator errors unchanged. Reject invalid fields or records with exactly ValueError("invalid") unless the ticket specifies another error. Outer containers have their stated types. No implicit input ordering.
