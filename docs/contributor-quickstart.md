# First contribution on Windows

You can contribute code, documentation, tests or creator artwork without owning
the Unreal toolchain. Start with Python Studio and the source tests. The current
3D character is unfinished and remains subject to the maintainer's visual review.

## Prepare a checkout

Install Git and Python with Tk. The Windows source CI uses Python 3.14. From a
directory you choose:

```powershell
git clone https://github.com/Alexflu/Project-Aura.git
Set-Location Project-Aura
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c requirements-lock.txt -r requirements-desktop.txt -r requirements-mcp.txt
.\.venv\Scripts\python.exe tools/check_setup.py --json
.\.venv\Scripts\python.exe examples/agensi/isolated_preferences.py
```

The checker and example accompany this onboarding change. When using an older
checkout, run the copies inside the Agensi instruction pack with `--repo-root`
pointing to that checkout. Neither opens a real profile or an online session.
The checker inspects dependencies/files; it does not establish that a GUI or
native build works on an untested machine.

## Run Studio with a disposable profile

```powershell
$auraTrial = Join-Path $env:TEMP ('ProjectAura-trial-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $auraTrial | Out-Null
.\.venv\Scripts\python.exe run_aura.py --studio --data (Join-Path $auraTrial 'state.db')
```

The explicit trial path keeps personal settings separate. Quit through the app's
Menu. Remove your own trial directory later if you no longer need it.

## Check a change

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Source tests use local fixtures and disposable profiles. Some checks depend on
Windows/Tk or installed optional components and may skip. For a narrower first
pass, use `-m unittest tests.test_core`, which is also available in older public
checkouts. GUI changes
also need the relevant GUI check and visual inspection. A passing Python suite
does not validate Unreal rendering, physical audio or a real online voice call.

Use [Windows setup](windows-setup.md) for route selection and the repository's
[3D bring-up](https://github.com/Alexflu/Project-Aura/blob/main/docs/skeleton-zero.md)
for Unreal. Do not redistribute copied Epic assets with a source contribution.

## Choose a first task

- Reproduce a setup failure using an empty profile and improve the error message.
- Improve one documented route or broken project link with a verified command.
- Add a regression test for a reproducible bug, then make the focused fix.
- Report a 3D pose/clothing issue with the pose and asset version; propose visual
  changes for review rather than replacing the selected character automatically.

Describe the expected behavior, dependencies and smallest useful outcome before
a substantial feature. Submit a focused change with validation results. Code
contributions use the project's MIT licence; bring only art you can share.

Repository: https://github.com/Alexflu/Project-Aura

Issues: https://github.com/Alexflu/Project-Aura/issues
