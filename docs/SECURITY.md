# Security and privacy

| Boundary | Control |
|---|---|
| Staff login | Argon2id password hashes, opaque random sessions stored as digests, bounded expiry and session revocation on logout or staff account changes. Production cookies use Secure, HttpOnly and SameSite. |
| Browser writes | Same-origin API and origin checks on unsafe requests. Nginx sets content-security and no-sniff headers. User-entered text renders as React text. Profile photos use validated raster MIME and bounded byte input. |
| Access control | API authorizes unauthenticated, staff and owner access separately. Finance, configuration, catalog writes, audit and staff account management require an owner. Database joins and foreign keys retain the tenant key. |
| Booking privacy | Tracking links contain an opaque 256-bit token in the URL fragment. The client submits it in POST bodies to rate-limited endpoints. Only the digest is stored. Public tracking and the queue board omit customer names and phone numbers, and the board omits tokens. |
| Concurrency | Per-employee transaction locks and PostgreSQL exclusion enforce reservation correctness. Queue dispatch locks the employee and ticket. Payment uniqueness prevents two recorded payments for a single visit. |
| Database | VM2 restricts PostgreSQL to VM1's private address. Production requires certificate hostname verification, a least-privilege runtime role and a separate migration owner. SQL parameters are bound. |
| Logs and archives | JSON logs exclude request bodies, tokens and customer records. Runtime credentials and backups stay in private state. Production refuses demo tenants, and seed commands require development or test. |

Optional profile images are published with the employee profile. Use an approved business image and remove unwanted camera metadata before uploading. Treat private tracking links as credentials and share them only with the relevant customer.

Local testing verifies application behavior on disposable data. Production verification still needs the actual TLS trust chain, network firewall, GitHub Environment access, authorized deployment key and backup retention. Rotate exposed credentials in the system where they originated and revoke associated sessions where applicable.
