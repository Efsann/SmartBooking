# Release checklist

## Local evidence

- [x] Pre-release PostgreSQL dump read, checksummed, separately restored and migrated.
- [x] Core PostgreSQL integration tests and frontend unit tests executed.
- [x] Both Compose configurations and both Actions workflows linted.
- [x] Chromium browser checks exercised customer and staff workflows and four screen widths.
- [x] The migrated local application, catalog, readiness and demo owner sign-in verified.
- See [executed test results](../TEST_RESULTS.md) for browser and startup verification.

## Production acceptance

- [ ] Obtain authorization and identify two Ubuntu 24.04 VMs and the Cloudflare-managed hostname.
- [ ] Confirm VM2 private network, firewall source restrictions, PostgreSQL 16, TLS hostname verification and restricted runtime grants.
- [ ] Install VM2 backup timer and restore a fresh backup on a separate database. Record recovery time and the restored point.
- [ ] Build and run both Docker images on the chosen architecture. Review AMD64 and ARM64 GitHub Actions results.
- [ ] Configure VM1 restart policies, named tunnel, DNS, edge HTTPS and Uptime Kuma. Provision release credentials outside Git.
- [ ] Verify origin and HTTPS readiness, owner login, booking conflicts, tracking privacy, queue, payments and reports.
- [ ] Verify VM reboot recovery, externally inaccessible TCP 5432 and documented rollback in an approved window.
