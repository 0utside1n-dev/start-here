# Backup, migration and recovery

- Trigger: install/upgrade, failed or partial writes, storage change, restoration, revocation.
- Record current authoritative store and exact prior revision. Export stable IDs, decisions, handoffs, context and dependencies. Preserve private copies securely.
- Compare target counts, IDs, sample and meaningful behavior. Test a restoration with synthetic or isolated data before switching. Never have two authoritative writers during cutover.
- Resume failed setup by checking actual state and completed effects rather than rerunning writes. Roll back to a verified previous store if the new route fails. Revoke unnecessary access; record remaining obstacles.
