# AGENTS.md

Rules for coding agents and contributors working on FluxCore. Read `README.md` first for the project's purpose and scope.

## Working principles

- FluxCore is a shared learning project. Contributors may come from aeronautics or from software, so write for both. Prefer clear code that follows the equations over clever or compact code.
- Explain the physics and the numerical reason for a change, in plain language.
- Build one stage of the roadmap at a time. Do not start a stage until the checks for the previous one pass.
- Do only what was asked. Suggest extra work instead of adding it.
- Never describe a feature as working or validated unless it has been run and checked.

## Numerical conventions

- **Grid:** uniform staggered (MAC) grid. The wind tunnel uses a stretched one that is uniform around the body. Pressure is at cell centres, `u` on vertical faces and `v` on horizontal faces.
- **Array order:** `[y, x]`. For `nx` × `ny` cells, `p` is `(ny, nx)`, `u` is `(ny, nx+1)` and `v` is `(ny+1, nx)`.
- **Units:** the solver works in non-dimensional variables with `U = L = 1`, so the viscous coefficient is `1/Re`. Do not mix dimensional and non-dimensional values.
- **Space:** second-order central differences.
- **Convection:** conservative form, for example `d(uu)/dx + d(uv)/dy`.
- **Pressure:** projection method, solving `laplacian(p) = div(u*) / dt` in non-dimensional form. Use zero normal pressure gradient at solid walls. When every boundary is of that type, fix the pressure in one cell.
- **Consistency:** the pressure equation must use the same discrete divergence and gradient as the velocity correction.
- **Time step:** respect the diffusion and convection stability limits. Do not hide an instability by clipping values or adding unexplained damping.

## Design principles

Use these where they make the code easier to understand, test or change. Do not add layers, classes or patterns only to satisfy a principle.

- **SOLID:**
  - Give each module, class and function one clear job.
  - Add new flow cases or boundary conditions by adding code, not by editing the solver core.
  - Any boundary condition or pressure solver must be usable wherever another of its kind is expected.
  - Keep interfaces small, and pass in only what a function needs.
  - The solver core must not depend on plotting, file handling or a particular flow case.
- **CQRS, in its simple form:** keep code that changes the flow state (such as advancing a time step) apart from code that only reads it (such as computing divergence, residuals or profiles). Reading results must never change them. Separate read and write models, command buses and similar infrastructure are not needed unless the project grows to require them.
- **DRY:** define each formula, constant and setting once. Do not merge code that only looks similar but represents different physics.
- **KISS and YAGNI:** choose the simplest design that meets the current stage, and do not build for features that are not planned.

## Folder structure

This layout follows `docs/plans/implementation_plan_v2.pdf`. Create files and folders when a stage needs them, not in advance.

```text
FluxCore/
├── fluxcore/                    Reusable solver package
│   ├── grid.py                  Staggered grid and array shapes
│   ├── operators.py             Divergence, gradient and Laplacian
│   ├── settings.py              Run settings and time-step limits
│   ├── boundary_conditions.py   Cavity walls and periodic channel
│   ├── momentum.py              Convection and diffusion
│   ├── pressure.py              Pressure matrix and solver
│   ├── solver.py                Projection method and time loop
│   ├── steady.py                Direct solution for steady cavity flow
│   ├── diagnostics.py           Measurements of a flow (read only)
│   ├── postprocessing.py        Plots of flow fields and histories
│   ├── storage.py               Saving and loading runs
│   ├── tunnel_grid.py           Stretched grid around a body
│   ├── shapes.py                Body outlines, including NACA aerofoils
│   ├── cad_import.py            Outlines from STEP and IGES files
│   ├── immersed_body.py         Holds a body still, gives drag and lift
│   ├── tunnel.py                Wind tunnel time step
│   ├── tunnel_pressure.py       Wind tunnel pressure solver
│   └── tunnel_diagnostics.py    Averages, shedding frequency, vorticity
├── cases/                       Couette, Poiseuille, cavity and grid demo
├── webapp/                      Local web page that runs the solver
├── benchmarks/                  Reference data, comparison and report builder
├── tests/                       Automated tests
├── docs/                        User guide, report, results, figures, notes, plans
├── results/                     Raw run output, ignored by Git
├── requirements.txt
├── start_fluxcore.bat           Sets up and opens the app on Windows
└── README.md
```

- Cases, benchmarks and the web app use the package; the package never imports from `cases/`, `benchmarks/`, `webapp/` or `tests/`.
- The web app must run the FluxCore solver itself. Do not write a second solver in JavaScript.
- Use lowercase `snake_case` for files and functions, and `PascalCase` for classes.
- Split a file when it takes on a second job, not because it reaches a certain length.

## Code rules

- Python 3.11 or 3.12. Use NumPy, SciPy and Matplotlib, and OpenCascade only to read CAD files; ask before adding another dependency.
- Use NumPy array operations instead of cell-by-cell loops in the solver.
- Factorise the pressure matrix once and reuse it while the grid and boundary conditions stay the same.
- Give each public function a short docstring stating its array shapes and units.
- Name physical constants and settings. Do not bury unexplained numbers in the code.

## Testing and validation

- Every numerical operator needs a test against a known exact result.
- Check the order of accuracy by refining the grid. Second-order operators should show about four times less error when the spacing is halved.
- After the pressure correction, the largest cell divergence should be near rounding error when a direct solver is used.
- Check Couette and Poiseuille flow against their exact solutions before running the lid-driven cavity.
- Compare the cavity with Ghia, Ghia and Shin (1982), and state the Reynolds number, grid size and convergence tolerance with every result.
- Run all tests before committing code. Do not weaken or delete a test to make it pass.
- Never invent, adjust or selectively report results.

## Git rules

- Each contributor uses their own GitHub account, credentials and commit identity. Never commit or push as someone else.
- Before the first commit in a session, check `git remote -v`, `git config user.name` and `git config user.email`. If anything looks wrong, ask; do not change the global Git identity.
- Commit or push only when the contributor you are working with asks. A request to commit is not a request to push.
- Pull the latest changes before starting work. Do not overwrite or discard another contributor's changes; ask when there is a conflict.
- Stage files by name. Do not use `git add .` or `git add -A`.
- Review `git status` and `git diff --staged` before each commit.
- Keep commits small, with short messages that say what changed.
- Do not add AI attribution to commits or pull requests: no `Co-Authored-By` lines for AI tools, no "Generated with" text and no AI tags.
- Do not force-push, hard-reset or rewrite history without agreement from all contributors.

## Files and secrets

- Never commit passwords, tokens, SSH keys or `.env` files.
- Do not commit virtual environments, caches, zip archives or bulky simulation output.
- Do not commit local agent or MCP configuration (`.agents/`, `.claude/`, `.codex/`, `.mcp.json`, `opencode.json`) unless the contributors agree to share it.
- Keep personal details, account names and machine-specific paths out of shared files.
- If you use GitHub MCP, sign in with your own account and confirm it with `get_me` first. Never store an access token in the project.
