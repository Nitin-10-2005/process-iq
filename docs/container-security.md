# Container security remediation

The image threshold is **high and critical**, with a failing exit status for each runtime image. Neither local scans nor hosted workflows ignore unavailable fixes.

## Web

Nginx 1.30.6 had four critical and two high findings from its installed `nginx` package. The affected areas were the mail proxy, HTTP/3, HTTP/2 flow control and request handling, TLS request bodies and DNS resolution. The six findings were CVE-2026-113425, CVE-2026-121810, CVE-2026-123007, CVE-2026-123633, CVE-2026-118899 and CVE-2026-123634. The vendor lists the stable fixes beginning in 1.30.7. [Nginx vendor advisories](https://nginx.org/en/security_advisories.html)

The supplied local proxy uses HTTP/1.x and forwards only /api calls to the backend. It does not configure mail, HTTP/2, HTTP/3 or public TLS. This reduces exposure to those paths but does not change the package gate. The old image namespace did not offer the fixed version. The project now uses the new upstream unprivileged image namespace with version 1.30.9 and a pinned manifest digest. The local Trivy high/critical scan found zero items on the patched web image. [Upstream image registry guidance](https://github.com/nginx/docker-nginx-unprivileged)

## API

The previous Debian 13 runtime recorded 47 high findings and zero critical. Of those, 36 package findings were repetitions of four util-linux advisories across nine package outputs. The runtime also contained affected SQLite, ACL, ncurses, systemd library and Perl packages. Core utilities and their shared libraries arrived with the base OS rather than Python's lockfile. The application runs unprivileged and does not issue mount, namespace, Perl, or terminal operations. Python does use OS libraries, so those characteristics cannot rule out an exploitable dependency path.

The Debian 12 candidate produced 69 high and two critical findings, concentrated in the Kerberos family and the OS library set. Switching the final runtime to Ubuntu 24.04 with Python 3.12 from the Ubuntu archive produced zero high/critical findings in the candidate scan. The pinned Python builder supplies only the locked uv installer binary to the final runtime. The Python dependency lock and application process user remain the same. Package differences and the new scanner result close the original image findings for the scanned builds; upstream advisories for other distributions remain relevant to anyone running those images.

The hosted security job scans the backend and web images independently. It also scans the source and every reachable commit tree for secrets. The [history inventory script](../scripts/audit_history.py) checks for restricted files including real event logs, model weights, generated build artifacts and database exports.
