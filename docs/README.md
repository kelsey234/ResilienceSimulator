# AFRL Orbital Resilience Simulator

AFRL Orbital Resilience Simulator is a NiceGUI-based training prototype that demonstrates how cyber events can affect spacecraft telemetry, mission operations, and operator decision-making.

Approved for public release; distribution is unlimited. Public Affairs release approval # AFRL20254214.

## Current Focus

This prototype models:

- mission phases such as sunlit payload operations, ground contact, and eclipse housekeeping
- weak indicator buildup before a confirmed cyber event
- operator response actions during a limited response window
- autonomous mitigation assistance during supervised response windows
- outcome scoring that compares mission continuity, manual response success, and autonomous-assisted containment

## Requirements

- Python 3.11 or newer
- dependencies listed in `requirements.txt`
- `pip` available with your Python install
- a modern web browser to open the local NiceGUI interface

## Setup

No database, API key, Node.js install, or external data download is required for the current prototype.

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

If Python is not installed yet, download it from:

- https://www.python.org/downloads/

During installation on Windows, make sure `Add Python to PATH` is enabled.

## Run

```powershell
python src/main.py
```

Open `http://127.0.0.1:8080` in a browser.

## Simulation Workflow

The simulator is built around an operator workflow rather than a simple injected-event demo:

1. nominal mission phase operations
2. early indicator buildup
3. confirmed anomaly
4. operator response window
5. autonomous mitigation, if enabled
6. outcome scoring and mission impact assessment
