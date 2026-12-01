# Volunteer Scheduling and Fairness Optimization

Original Python source supplied for the master's thesis project. This folder contains the exact `final.py` selected by the author from `H:/OVGU/final.py`; the mathematical models and source contents have not been rewritten.

## Project overview

The script generates synthetic volunteer availability and demand for homogeneous, heterogeneous and combined scenarios. It compares five Gurobi objectives involving use of if-necessary availability, missed opportunities, fairness gaps, variance, pairwise gaps and max-min tradeoffs, plus a GEKKO entropy formulation. It calculates fairness indicators and produces schedule visualizations and cross-objective comparison tables.

The supplied configuration uses five days with twelve hourly slots per day. At startup, the script asks for the number of volunteers and the preferred-availability percentage; it seeds NumPy with 42. The number and layout of slots are configured in the source.

## Run on Windows or in VS Code

Open the repository root in VS Code and choose Terminal > New Terminal. Use a separate environment for the thesis dependencies:

```powershell
py -m venv .venv-thesis
.\.venv-thesis\Scripts\python.exe -m pip install -r thesis-volunteer-scheduling/requirements.txt
cd thesis-volunteer-scheduling
..\.venv-thesis\Scripts\python.exe final.py
```

Enter the volunteer count and preferred percentage when prompted. Gurobi must be usable with an applicable license. GEKKO is configured with `remote=False` in this script. Plots open interactively; the script also writes figures relative to the current working directory. Running larger configurations can take substantial time and may exceed solver license limits. Do not upload solver credentials or license files.

For macOS/Linux, create the environment with `python3`, use `.venv-thesis/bin/python` to install dependencies, and run `../.venv-thesis/bin/python final.py` from this folder.

## Verification and research status

- Source syntax was checked with Python's AST parser before upload.
- Full optimization, plot generation and thesis results have not been independently reproduced in this transfer.
- Synthetic generation does not establish that every generated instance satisfies all capacity constraints jointly.
- This is preserved research source, not a refactored library. A successful parse does not validate solver execution or the mathematical interpretation of every objective and metric.
- Dependencies are listed without a version lock because a complete original environment specification was not supplied.

Source SHA-256: `b60ecd1cda220ddf651e7c65bfd40b4d6dfe8dd8c0f17793544f53ada43f644d`.

Only code and this execution guide are included. Thesis PDFs and presentation slides are not published by this upload. No new license or university endorsement is asserted.
