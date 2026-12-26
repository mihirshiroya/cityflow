# Event contract for the synthetic pilot

Validate each transition against [event.schema.json](event.schema.json) with
Draft 2020-12 date-time format checking enabled. The schema checks the envelope
and service vocabulary. Apply the following business checks during validation.

- Deduplicate by (source, event_id). Keep all raw arrivals with batch ID and
  load time. request_id links transitions. A submission creates one request.
- event_time_utc orders transitions, source_updated_at drives incremental reads,
  and ingested_at measures arrival. All are UTC instants stored as timestamptz.
  Replay the configured 48 hours on each read. Commit checkpoints after validation.
- At submission capture pseudonymous customer_id, pickup_zone, destination_zone,
  distance_km and quote_id where applicable. Keep original_promise immutable
  and report missing values. Each later eta is a new estimate.
- Capture rider_id on assignments, reason codes for cancellations and failures,
  and the service-specific fields in [state_machines.md](state_machines.md).
- Use only synthetic records marked is_synthetic=true. Use coded identifiers
  and zones. Exclude personal identifiers, addresses and clinical content.
  Restrict review outcomes to authorized operations staff. Real feeds require
  separate privacy, retention and pharmacy approvals.

## Separate records

| Grain | Required context |
|---|---|
| Quote ID | customer, service, time, zones, quoted amount, currency, optional conversion link |
| Catalog view ID | customer, time, store, SKU |
| Request and line ID | store, ordered SKU, fulfilled SKU, quantity, unit price, reservation ID |
| Store, SKU and snapshot time | available and reserved quantities |
| Rider, zone and interval start | end, state, eligible services |
| Ledger entry ID | request, posting time, category, signed amount, currency, rider where applicable, original entry for reversals |

Quotes and views never count as submissions. Keep synthetic labels on every feed.
