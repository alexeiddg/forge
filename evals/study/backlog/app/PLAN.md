# Private bulletin board

Organizations reserve limited room capacity and publish bulletins. Two organizations can use identical local names. Old clients call modules directly. New callers use board.py. Public means the existing functions and signatures named in the ticket. Exercise actual effects, including persisted rows, across those entry points. Use only the assigned ticket. Other contract owners ship independently.

- access owns admission and rechecks. submit owns a durable reservation and pending work.
- lease owns conflict, expiry and retry state. dispatch owns the authorization and publication boundary. Board supplies the trusted session. Repeated deliveries can occur after a lost reply. The receiver deduplicates on the exact tuple supplied by dispatch.
- mirror applies independent versioned deliveries. charge bills metered use independently of reserved capacity.
- Keep the SQLite schema and public API stable. Use stock Python 3.12 and unittest. No external services. The smoke example checks a single journey. Tests may use isolated temporary files. No product writes outside the supplied database.

Identifiers are built-in strings containing at least one non-whitespace character. Preserve them exactly. No parsing, concatenation, normalization or case folding. Empty message text is valid. Reject malformed inputs only where the ticket requires it. Treat dicts, lists and primitive fields as ordinary built-in data. Extra dict fields do not grant authority. No input mutation. Do not log data or include supplied values in new exception messages.

Each database call uses a new connection to an initialized file. Use store.init in fixtures. Concurrent calls must behave as some serial order under ordinary brief contention, including same-ID replays and distinct competing clients. No partially committed changes. Propagate SQLite errors and release locks on every path. Silent writes ignored by BEFORE triggers must raise RuntimeError and roll back. These rules apply to every module that writes. Tests may use sqlite3 to set up triggers and inspect committed data but must exercise production functions.
