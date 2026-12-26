# CityFlow release checklist

For the ready-made synthetic report follow [Open CityFlow](../powerbi/OPEN.md) instead of building a model manually. The following instructions cover the separate connected deployment.

Use this order. Keep all records synthetic until governance approvals are recorded. The cloud pilot and a Windows installation have independent Docker volumes. Use the same published snapshot for all report comparisons.

## 1. Choose a host and start the pilot

For a self-contained Windows demo use a Windows machine with Power BI Desktop,
Git, Docker Desktop running Linux containers, and uv installed. Open PowerShell
in the parent directory where you want the checkout. On an existing checkout
use git pull --ff-only instead of cloning.

```powershell
git clone https://github.com/mihirshiroya/cityflow.git
cd cityflow
uv sync --locked --python 3.12
.\.venv\Scripts\python.exe scripts/init_env.py
docker compose --profile hourly up -d --build --wait
docker compose logs --tail 40 scheduler
```

Wait for the first build and publication. The historical June 2025 cutoff
triggers a stale alert every run by design. Check the most recent published
timestamp and the synthetic row count. The seeded pilot has 6,745 requests.

```powershell
docker compose exec postgres psql -U cityflow -c "select id,status,finished,detail from ops.pipeline_run order by id desc limit 5"
docker compose exec postgres psql -U cityflow -c "select * from mart.refresh"
Get-Content sql/check_access.sql | docker compose exec -T postgres psql -U cityflow -v ON_ERROR_STOP=1
```

For continuous operation run Docker on an approved always-on machine.
Enable Docker startup on boot and verify a publication after a reboot.
Docker Desktop may require user sign-in. Sleeping laptops and suspended
cloud sessions cannot execute hourly jobs. Keep the named volume and .env
together. The default port is bound to loopback. Do not expose it publicly.

## 2. Route alerts

Obtain an approved HTTPS endpoint accepting a JSON object with a text field,
returning HTTP 2xx without redirects. In a local editor add CITYFLOW_ALERT_URL
to the ignored .env using the assigned URL. Treat the whole URL as a secret.
Only run this test with permission to post to that destination.

```powershell
.\.venv\Scripts\python.exe -m cityflow.alerts
docker compose --profile hourly up -d --no-build --wait
```

Check that the test notification arrives and the next historical run delivers
a stale alert. If delivery fails, check the endpoint response and certificate
chain. Leave the variable empty for local logs only. Never share the output
of docker inspect or expanded Compose configuration because these can show
environment values. Use an independent uptime monitor to detect a stopped host.

## 3. Create a reporting login

After publication, run the following from the same checkout.

```powershell
docker compose exec postgres psql -U cityflow -d cityflow
```

In psql, create a dedicated login once. Use the interactive password prompt
and store the new password in your password manager. Never use the warehouse
owner in Power BI.

```sql
CREATE ROLE cityflow_reader LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
\password cityflow_reader
GRANT cityflow_report TO cityflow_reader;
\q
```

Reconnect with password authentication and run the comparison queries.

```powershell
docker compose exec postgres psql -h 127.0.0.1 -W -U cityflow_reader -d cityflow -c "select count(*) from mart.public_requests"
```

If a login already exists inspect its memberships before reuse. Confirm
the reader cannot select mart.mart_request, core.restricted_reviews or raw.event.

## 4. Build the Windows report

1. Open an updated Power BI Desktop and create a blank report. Use **File → Options and settings → Options → Current File → Data Load** to turn off auto date/time and automatic relationship detection.
2. Choose **Home → Transform data → Manage Parameters → New Parameter**. Create two required Text parameters named Server and Database. For the same Windows Docker host enter `127.0.0.1:5432` and `cityflow`. If Desktop and gateway are on different machines, use an approved shared database endpoint accessible to both with the identical server string. Do not use localhost for a remote database.
3. Create a **Blank Query** named GetMart. Open **Advanced Editor** and replace its contents with [connection.pq](../powerbi/connection.pq). Invoke the function once per table below. If prompted, select Database authentication and use cityflow_reader. Use a trusted TLS certificate for remote connections. Never bypass certificate checks.
4. Create each table with **New Source → Blank Query**, entering `= GetMart("public_requests")` in the formula bar for the first query. Rename this result **mart_request**. Repeat with the exact names below, keeping all remaining result names unchanged.

   | Purpose | Additional query names |
   |---|---|
   | Finance and operations | workforce, baseline, mart_stockouts, mart_holds |
   | Customers | customer_groups, risk_groups |
   | Demand and capacity | mart_zone_hour, mart_supply, demand, staffing |
   | Publication time | refresh |

5. Choose **Close & Apply**. Add the six calculated tables and relationships from [model.md](../powerbi/model.md). Confirm all 12 imports have a City relationship. Format money as fixed decimal INR. Set timestamp columns to Date/Time and booking_date to Date. Power Query uses UTC+05:30 for this pilot. Use separate date and target slicers.
6. Open **DAX query view → New query**, paste [install.dax](../powerbi/install.dax), and run it. Compare January results with [acceptance.md](../powerbi/acceptance.md). Choose **Update model with changes** to persist the measures. If unavailable, add each line of [measures.dax](../powerbi/measures.dax) using **Modeling → New measure**. Check the Measures icons in Model view before saving.
7. Follow [pages.md](../powerbi/pages.md) for visuals. On Business, use BookingDate and Service in a matrix with Requests, Net Revenue, Contribution and Margin %. Add a drill-through page by service with request_id and cost components. On Operations, use the shared workforce fields outside the service breakdown. On Customers, filter each visual to its metric and disable detail drill and export. On Geography use a zone bar chart until approved polygons exist. Plot riders using TargetTime on the axis and keep pooled supply independent of the service slicer.
8. Create a blank Power Query named ImportClock with `= #table(type table [ImportedUTC=datetime], {{DateTimeZone.RemoveZone(DateTimeZone.FixedUtcNow())}})`. This contains only the import timestamp. Display it alongside Published At and Data Cutoff. Label all pages **Synthetic pilot**. Save CityFlow.pbix in a controlled local folder outside Git.
9. Repeat the DAX query with the date expressions changed to `DATE(2025,4,1)` and `DATE(2025,7,1)`. Compare all service rows and totals. For drill-through checks, run [compare.sql](../powerbi/compare.sql) with the reporting login and compare the second result by request ID. Use `python scripts/bi_evidence.py` in the activated environment to regenerate expected values if the fixture changes. This also regenerates install.dax.

## 5. Restrict the audience before sharing

1. In Desktop select **Home → Enter data**. Name the table Access and create text columns UPN and city. Add one row per authorized viewer using their actual Entra sign-in name and the exact city `pilot`. Keep the mapping private. Do not relate this table directly to facts.
2. Open **Modeling → Manage roles** and create PilotViewer. Apply the first filter to Access and the second to City using the DAX editor.

   ```dax
   [UPN] = USERPRINCIPALNAME()
   ```

   ```dax
   CONTAINS(Access, Access[UPN], USERPRINCIPALNAME(), Access[city], City[city])
   ```

3. Use **View as → PilotViewer → Other user** for one mapped UPN, an unmapped UPN and a UPN mapped only to another city. Only the first should see pilot data. Ensure all cards, slicers, tooltips and drill-throughs respect this. Remove any temporary test accounts before publishing.
4. Disable underlying-data export in report settings. In Service grant only Viewer access to consumers and remove Build, resharing and download permissions. Assign the approved Entra group to PilotViewer under **Semantic model → Security**. Workspace editors bypass RLS. Test with real Viewer accounts, including denied access, export, Analyze in Excel and sharing attempts.
5. Confirm no names, review reasons, individual risk scores or customer IDs appear. Check group sizes of 9 and 10 on isolated synthetic test data. Nine must be hidden. Ten may also be suppressed if a complement would expose a smaller group. Keep totals and drill disabled where differences could reveal suppressed groups. Record evidence and correct any leak before sharing.

## 6. Confirm capacity and configure refresh

1. Ask the workspace administrator to open **Workspace settings → License info** and record the assigned license mode, capacity and authorized audience in the sign-off record. Verify current limits in [Microsoft's refresh guide](https://learn.microsoft.com/en-us/power-bi/connect-data/refresh-scheduled-refresh). The Power BI Service interface and limits can change.
2. Shared Pro capacity allows eight scheduled imports per day. A temporary three-hour cadence requires explicit approval and does not meet hourly acceptance. For hourly import use an eligible Fabric or Premium capacity or PPU supporting at least 24 scheduled slots. PPU workspaces generally require PPU for all viewers. Confirm tenant and viewer licensing before purchasing or assigning anything.
3. Install the [standard on-premises data gateway](https://learn.microsoft.com/en-us/data-integration/gateway/service-gateway-install) on an always-on Windows machine that can reach PostgreSQL. Sign in to the target tenant, register the gateway and save its recovery key in a protected vault. A loopback database must be on that same machine.
4. In Service choose **Manage connections and gateways → New → On-premises → PostgreSQL**. Select the gateway, use the same server and database strings as Desktop, enter the reader credentials and test the connection. Grant connection use only to the model owner.
5. Publish from Desktop to a restricted workspace. In **Semantic model → Settings → Gateway and cloud connections** map the PostgreSQL source to the tested connection. Set credentials, run **Refresh now** and inspect Refresh history. Compare the imported publication timestamp to mart.refresh and repeat Viewer checks.
6. Set scheduled refresh to UTC with 24 daily slots at half past each hour when supported. The worker starts on the hour. Confirm its completion precedes each import. Enable owner failure notifications. Check two successive refreshes and a safe failed-refresh exercise in a test workspace. Record the refresh IDs and timestamps. A successful import can still contain an older snapshot, so monitor the publication time separately.

## 7. Record approvals and release

Copy the following table to your controlled approval tracker. Record the exact Git SHA from `git rev-parse HEAD`, tested cutoff, owner, decision, date and evidence link for each line. Keep private identities and screenshots out of the repository.

| Owner | Required evidence |
|---|---|
| Product and operations | Approve [decisions](DECISIONS.md) D1–D10 and contracts in docs/contracts. Review reassignment, atomic inventory release, pharmacy rejection, courier retry, midnight rider time and terminal replay. |
| Finance | Verify signed ledger categories, reversals and costs on cancellations. Reconcile the golden 10 requests to 85 revenue and 17 contribution. Check the two Desktop periods against acceptance.md. |
| BI administrator | Confirm D11 and permitted audience. Attach Desktop and Service access tests, failed export attempts and successful refresh history. |
| Infrastructure | Verify reboot recovery, alert delivery, protected backup location and restore drill. Run the rehearsal in [runbook.md](runbook.md) after two publications. |
| Privacy and pharmacy compliance | Approve purpose, data minimization, retention, access and local obligations before any real data integration. |

Run `python scripts/check.py` with the activated environment between scheduled jobs.
Record the test output and dbt results. Human reviewers should update their
own checklist entries in [PROGRESS.md](PROGRESS.md) only after acceptance.
Keep the pilot synthetic. Supporting real feeds requires separate engineering
for ingestion, identity, scheduling and data protection.

## 8. Cloud configuration

This session already reported the latest published cloud version. Git pushes
do not publish new environment snapshots. To preserve the latest prepared
state, review the install and startup instructions in Codex environment
settings and use **Publish** if the product shows pending changes. Do not
snapshot a local webhook secret. In a fresh session check the Git SHA,
start Docker Compose, and verify a new publication and the SQL access checks.
A suspended development environment is unsuitable for a continuous SLA.
