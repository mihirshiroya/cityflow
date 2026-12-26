# Service transitions

The paths below list allowed successive events. Each starts at submitted.
Open requests can end in cancelled or failed with a reason. A completed,
cancelled or failed request cannot transition again. Refunds only affect the ledger.

## R1 Bike

submitted → driver_assigned → driver_arrived → trip_started → completed.

Allow driver_assigned → driver_unassigned → driver_assigned on the same
request. Keep the quote, both zones and every assignment attempt. Report the
final rider separately and count one ride.

## R2 Grocery

submitted → stock_reserved → picking_started → picked → driver_assigned →
picked_up → completed.

Reserve atomically by store and SKU. Only one concurrent attempt can take
the last unit. Link the reservation to basket lines. During picking allow
substitution_applied with line_id and substitute_sku, remaining in picking.
Cancellation releases outstanding reserved stock once, including on replay.

## R3 Pharmacy

Record approval_required at submission. If true, require submitted →
review_required → review_approved → driver_assigned → picked_up → completed.
Otherwise use submitted → review_not_required → driver_assigned → picked_up
→ completed. From review_required, review_rejected leads only to failed with
reason review_rejected. Block assignment and pickup on rejection.

## R4 Courier

submitted → driver_assigned → pickup_scanned → handed_off → completed.

Capture window_start, window_end and parcel_class at submission. Flag scans
outside the scheduled window. After pickup a handoff_failed may lead to
handoff_retried and then handed_off or another handoff_failed. Keep the same
request ID and record confirmation_id at completion.

## R5 Workforce

Record nonoverlapping half-open intervals in available, assigned, busy or
offline state. Split at reporting hour boundaries by elapsed overlap.
Reject totals over 60 online minutes per rider per hour across all zones.
Keep payouts and adjustments in the ledger.

## R6 Tracking

Rebuild in event time order with source and event ID as stable tie-breakers.
Keep the latest valid state, elapsed time from submission to terminal event
or cutoff, last ETA and cancellation reason. Preserve late arrivals for audit.
Queue impossible transitions and conflicts with the first published terminal
outcome, including reason, source reference, payload and time. Keep the
published outcome. Replaying an assignment after delivery cannot reopen a job.
