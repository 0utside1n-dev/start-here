# Portable registry — ready-to-deploy Worker package 0.2.1

- Cloudflare **Workers** deployment artifact (not a Docker image or Cloudflare Containers workload).
- `worker.mjs`: complete, dependency-free ES module, generated from the maintained Worker and reducer sources. No npm build, GitHub registry or Google Sheets connection required.
- `wrangler.example.jsonc`: inactive configuration with placeholder name/ID, no public or preview route, and observability disabled.
- `migrations/0001_registry.sql`: schema for a new, empty D1 database.
- `manifest.json`: SHA-256 inventory and exact source hashes. Verify the files before use; a hash is an integrity check, not a signature or an authorization.
- `LICENSE`: redistribution terms.

## Install in your own account

1. Download/extract this package. Read the [maintained interface and safeguards](https://github.com/0utside1n-dev/start-here/tree/main/worker). Select an authorized Cloudflare account and a fresh isolated D1 database; check current [Workers](https://developers.cloudflare.com/workers/platform/pricing/) and [D1](https://developers.cloudflare.com/d1/platform/pricing/) limits and cost controls.
2. Copy `wrangler.example.jsonc` to a private local `wrangler.jsonc`; choose a unique Worker name and replace the database name and ID with **your own** isolated D1 binding. Keep the routing flags disabled. Do not commit this filled-in configuration.
3. Using your existing authorized Wrangler installation, run `wrangler d1 migrations apply DB --local --config wrangler.jsonc` for local verification. Before remote deployment, verify the exact account, empty target DB and authorization; then apply the migration with `--remote` in place of `--local`. Never use the schema against an existing authoritative database.
4. Create a secret `REGISTRY_ACTORS` in the platform secret manager. It is a JSON array of unique actor names, roles (`admin`, `worker`, `reader`), SHA-256 hex digests of distinct random base64url bearer tokens (at least 32 random bytes), and `tasks` (worker: array of authorized task IDs or explicit `"*"`). Store actual bearers privately with their callers; never commit tokens or digests. Workers can write only scoped tasks and their own claims; **all configured actors read the whole workspace**.
5. Deploy the supplied ES module using the current [Wrangler deploy guidance](https://developers.cloudflare.com/workers/wrangler/commands/#deploy), e.g. `wrangler deploy --config wrangler.jsonc --no-bundle`. Verify binding and secret exist before configuring any explicitly authorized authenticated HTTPS route. Missing or invalid auth fails closed. No automatic domain, account or route creation is performed by this package.
6. Prove authorized read, write, denied access, competing claims, operation retry, persistence, and restoration of synthetic history into a separate D1 database before actual use. Compare immutable receipts and source state. Follow the maintained interface's test procedure; the prebuilt artifact does not itself provision, grant access, back up, or migrate existing data.

## Reuse and maintenance

- Use one private workspace per database. Admins controlling D1 are trusted. This deliberately small registry stores a full bounded snapshot per event; review capacity, retention and backup for your workload.
- The build is reproducible from the repository's original source, standard-library Python, and no downloaded dependency. From repository root run `python3 worker/package.py`; verify the tracked package and ZIP using `python3 worker/package.py --check`.
- The downloaded artifact is a candidate for the recipient's infrastructure, not evidence of deployment or permission in any account. Cloudflare runtime qualification, production privacy/access and independent consumer use require separate evidence.
