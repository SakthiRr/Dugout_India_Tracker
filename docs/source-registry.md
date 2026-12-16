# Provider-independent source registry

The registry is at `config/source_registry.json`. It separates **access status** from **data capability**. A provider can advertise a feature without Dugout having permission or a working collector to retrieve it.

## Status meanings

- `verified`: the specific workflow recorded in the evidence note has been validated. This does not imply every listed capability is verified.
- `candidate`: plausible integration route; no working feed is established.
- `blocked`: the tested route was blocked. Do not repeat identical requests or infer no listings.
- `permission_required`: do not automate until written permission or an approved integration route exists.
- `unsupported`: confirmed unavailable for the stated use.
- `not_tested`: no adequate live test has been completed.

Capability values are `true`, `false` or `unknown`. They describe the source's documented/observed ability, not Dugout's operational coverage. In particular, `paid_sale_proof` is false unless a source provides transaction-level evidence; seat unavailability is not proof of a paid ticket.

## Capture outcomes

Collectors should report one of: `success`, `partial`, `no_listings`, `blocked`, `failed`, or `unavailable`. A genuine `no_listings` result is valid only after the source was reached successfully and the requested scope was completely queried. Blocked, failed, unavailable and not-tested states must never be converted to zero shows, zero seats sold or zero gross.

## Validation

Run from GitHub Actions using the existing Offline Tracker Tests workflow. Locally, the same command is:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m dugout_india.source_registry
```

This registry is a planning and evidence ledger. It does not initiate network access or scrape any provider.
