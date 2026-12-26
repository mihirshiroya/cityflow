# CityFlow development

Read docs/PROGRESS.md, the relevant section of docs/IMPLEMENTATION_GUIDE.md,
docs/DECISIONS.md and docs/CityFlow.pdf before implementing a step.
Keep each step in a separate commit. Record verification and leave human
review items to the reviewer. Use the README checks and the step-specific checks.

Use synthetic, pseudonymous data with is_synthetic set to true. Use Decimal
and NUMERIC(12,2) for money, UTC timestamptz for instants, and the configured
time zone for reporting. Divide summed components and return null for a zero
denominator. Keep credentials in the ignored .env file.
