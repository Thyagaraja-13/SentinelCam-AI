# Kali quick start and GitHub publication

## 1. Inspect the machine you will actually use

Open a terminal inside the Kali guest, navigate to the extracted project directory and run these individually.

```bash
grep -E '^(ID|PRETTY_NAME)=' /etc/os-release
uname -m
nproc
free -h
df -h --output=size,avail,pcent "$PWD"
python3 --version
git --version
python3 tools/check_environment.py
```

| Command | How to read it |
|---|---|
| grep | The pattern selects distribution identity from the OS release file. |
| uname -m | Machine architecture matters when pip chooses binary packages. |
| nproc | CPU processing units available to this process. |
| free -h | Read available memory in the Mem row. The units are human-readable. |
| df | Measures the filesystem containing this directory. Compare available space with the project budget. |
| python3 and git --version | Check the interpreter and whether Git is present. |
| check_environment.py | Read-only project inventory showing Python, git, installed dependency versions and free disk. |

## 2. Start the supplied mission

Use the installation and launch block in the root README. Creating a venv places a separate interpreter environment under .venv. Activating it changes which Python and pip the shell finds. Installing requirements brings in NumPy and Pillow for this environment. Running serve reads the supplied run, checks its manifest, binds a loopback HTTP server and prints session credentials.

| Symptom | Check | Remedy |
|---|---|---|
| Can't open main.py | Check the current folder contains README.md, src and main.py | Open the terminal in the extracted project root. |
| Missing ensurepip on Kali | Confirm the actual Python version and the missing module | Install the matching venv package, then rerun venv creation. |
| Externally managed environment | Check whether python tools/check_environment.py reports inside_venv true | Activate .venv or run .venv/bin/python directly. |
| No module named PIL or numpy | Run python -m pip show Pillow numpy in the venv | Install the requirements with that same interpreter. |
| Browser cannot open the dashboard | Check that the server remains running and that the URL and port match | Use the browser inside the same VM. The guest's loopback is separate from the host's. |
| Wrong code or role | Check which role's code you copied from the current server | Retry with the matching role. A restart invalidates old sessions. Six failed attempts create a one-minute local cooldown. |
| Port in use | Select another port with --port 8766 | Open the exact URL printed by that instance. |
| Destination already exists | Inspect the existing output | Use a different --out value for a new experiment. |
| Integrity verification fails | Look at the filenames printed by verify | Restore or regenerate the fixture from a trusted copy and preserve the original for investigation. |
| Package installation fails offline | Check for locally available wheels for your Python version and architecture | On a compatible connected system prepare a wheelhouse with python -m pip download -r requirements.txt -d wheels. Use python -m pip install --no-index --find-links wheels -r requirements.txt in the guest. |

## 3. Put the source in your GitHub account

Use your preferred public author name and a GitHub-provided private/no-reply commit email if desired. The project contains synthetic examples; publishing the source is your decision. Run the tests first. The following operates in your local extracted project directory.

```bash
git init -b main
git config user.name "YOUR PUBLIC AUTHOR NAME"
git config user.email "YOUR GITHUB NOREPLY EMAIL"
git add .
git status --short
git diff --cached --stat
git commit -m "Release SentinelCam AI synthetic UAV monitoring prototype"
```

Create an **empty** repository named SentinelCam-AI in your GitHub account. Leave its README and licence options unchecked because these files are already supplied. Replace YOUR-USERNAME with your account name and use your existing Git credential manager or GitHub authentication.

```bash
git remote add origin https://github.com/YOUR-USERNAME/SentinelCam-AI.git
git push -u origin main
```

Git init creates the local history, git add stages your files, status and diff allow review, commit creates a snapshot, remote records the destination, and push uploads the branch. With GitHub Actions enabled, open the Actions tab to inspect the workflow outcomes on your repository. For an existing repository, check its remote and history before combining sources.

Suggested repository description: **Offline Python dashboard for synthetic medical-UAV camera, GNSS, telemetry and defensive security event replay.**

## 4. Present the work accurately

In a portfolio, name the modules you personally ran or modified. Use “simulated 500 m medical delivery” and quote the dataset seed next to results. Keep per-tick detection performance distinct from the percentage of complete missions handled successfully. The bundled data supports a demonstration and a comparison on one synthetic scenario. A publication claim would also require independent datasets, an appropriate baseline, multiple scenarios and a literature comparison.
