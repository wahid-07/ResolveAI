# ResolveAI Sandbox – Collection Management Demo App

Isolated demo application for demonstrating autonomous bug investigation, root cause analysis, authorized patching, and test validation.

## Deterministic Sample Data (`sample_data/seed.py`)
- 3 `collected` payments: 4,500 + 3,500 + 2,000 = **10,000.00**
- 2 `pending` payments: 1,500 + 2,500 = **4,000.00**
- 1 `cancelled` payment: **2,000.00**
- **Expected Dashboard Output:** `total_collected = 10000.0`, `pending_amount = 4000.0`, `recovery_percentage = 71.43`

## Intentional Bug (`app/services/metrics_service.py`)
`calculate_dashboard_metrics` filters `r.status != "pending"` instead of `r.status == "collected"`, which causes `cancelled` records to be included in `total_collected` (returning **12000.0** instead of **10000.0**).

## Running Tests
```powershell
cd sandbox_app
$env:PYTHONPATH="."
..\.venv\Scripts\pytest.exe -v
```
`test_dashboard_metrics_excludes_cancelled_payments` intentionally fails before the fix (`12000.0 != 10000.0`) and passes after the fix.
