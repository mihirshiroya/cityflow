# Open CityFlow in Power BI Desktop

1. [Download CityFlow-PBIP.zip](https://github.com/mihirshiroya/cityflow/raw/refs/heads/main/powerbi/CityFlow-PBIP.zip) while signed into GitHub. If GitHub shows a file page, click **Download raw file**.
2. In Windows Explorer choose **Extract All** to a short local folder such as `C:\CityFlow`. Keep CityFlow.pbip beside CityFlow.Report and CityFlow.SemanticModel. Do not open the shortcut inside the ZIP.
3. Open **CityFlow.pbip** with the current Windows Power BI Desktop. If project files are disabled, go to **File → Options and settings → Options → Preview features**, enable Power BI Project and enhanced report format (PBIR) options if listed, then restart Desktop.
4. Click **Home → Refresh** to populate the local model on first use. If Desktop asks to apply the project changes, review and apply them. The portable project uses embedded Power Query tables. No database credentials, gateway, Docker, external data download or manual DAX installation is required.
5. Check that the unfiltered Business performance page shows **6,745 requests** and **₹43,835.00 contribution**. Select January 2025 and compare the service breakdown with [acceptance.md](acceptance.md). Clear selections before saving.
6. Choose **File → Save As → Browse**, select **Power BI Desktop file (*.pbix)** and save as **CityFlow.pbix**. Keep the original project for editing.

## What the pages show

- **Business performance** shows monthly financial trends, a cost waterfall and request detail. Select a service to narrow the ledger. The baseline is the first four full weeks by zone.
- **Operations** shows on-time and cancellation trends, shared workforce indicators, stockouts, review holds and a longest-job table. This fixture has no pending jobs. A blank rate means the denominator is zero.
- **Customers** shows eligible repeat use, weekly retention, service combinations and citywide risk bands. Small groups are suppressed. The cohort and risk controls are separate.
- **Geographic demand** shows pickup-zone totals, local weekday and hour demand, the next 24 forecast hours and shared rider capacity. The pilot provides zone codes without boundary files. The zone chart replaces a map. Historical month and service filters do not change shared future staffing.

The footer identifies the historical synthetic snapshot. Published time is the warehouse publication time. Refreshing Desktop reloads the same snapshot. All users with this file can access its embedded synthetic data. This demo does not implement production user assignments or gateway refresh. Use [release.md](../docs/release.md) separately for a governed live deployment.

## Rebuild from the project checkout

Run the following from the repository root with the virtual environment active and the synthetic pipeline published. Commit or back up any Desktop edits first. The generators overwrite managed definitions. Keep new Desktop edits in a separate copy.

```sh
python scripts/pbip_model.py
python scripts/pbip_report.py
python scripts/package_pbip.py
pytest -q tests/unit/test_pbip.py
```

To validate the project structure against Microsoft's schemas, download [microsoft/json-schemas](https://github.com/microsoft/json-schemas) and run
`python scripts/check_pbir.py /path/to/json-schemas`. It resolves schema references locally. The repository tests check the seeded pilot's expected numbers. A different dataset requires fresh reconciliation.
