# Provider adapter contract

The shared adapter layer is the single entry point for future cinema and ticketing
integrations. It currently provides an interface and safety gate only; it does
not make network requests or claim that any live provider is connected.

## Execution requirements

An adapter runs only when all of the following are true:

1. Its `source_code` exists in `config/source_registry.json`.
2. The source has `access_status: "verified"`.
3. The adapter is explicitly registered by application code.
4. The adapter returns a `CollectionResult` whose source code matches the adapter.

Blocked, permission-required, candidate, unsupported and untested sources fail
closed before the adapter is called. A registry status change alone does not
create an adapter or grant permission.

## Adapter interface

Implement `collect(request: CollectionRequest) -> CollectionResult` and give
the adapter a stable `source_code`. Keep provider-specific parsing inside that
adapter. Store source evidence and collection scope in the returned result.

## Data integrity

- Use null counts when the source did not provide a reliable count.
- Use `no_listings` only after a complete successful scope.
- A blocked request is `blocked`, never a successful empty result.
- Seat availability changes are not verified paid transactions.
- Never store account credentials, OTPs, payment details or session tokens in
  collection results or artifacts.
- Do not bypass access controls, anti-bot systems or provider restrictions.

## Current state

The registry and adapter boundary are offline-tested. There is not yet a live
provider adapter in this layer. District and PVR INOX remain disabled by the
current registry access statuses.
