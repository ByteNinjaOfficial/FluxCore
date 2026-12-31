# AGENTS.md

Rules for coding agents and contributors working on FluxCore. Read `README.md` first for the project's purpose and scope.

## Working principles

- This is a learning project by an aeronautical engineering student. Prefer clear code that follows the equations over clever or compact code.
- Explain the physics and the numerical reason for a change, in plain language.
- Build one stage of the roadmap at a time. Do not start a stage until the checks for the previous one pass.
- Do only what was asked. Suggest extra work instead of adding it.
- Never describe a feature as working or validated unless it has been run and checked.

## Numerical conventions

- **Grid:** uniform staggered (MAC) grid. Pressure is at cell centres, `u` on vertical faces and `v` on horizontal faces.
- **Array order:** `[y, x]`. For `nx` × `ny` cells, `p` is `(ny, nx)`, `u` is `(ny, nx+1)` and `v` is `(ny+1, nx)`.
- **Units:** SI, with density `rho` in kg/m³ and kinematic viscosity `nu` in m²/s. Benchmark cases may use unit length, speed and density.
- **Space:** second-order central differences.
- **Convection:** conservative form, for example `d(uu)/dx + d(uv)/dy`.
- **Pressure:** projection method, solving `laplacian(p) = (rho/dt) * div(u*)`. Use zero normal pressure gradient at solid walls. When every boundary is of that type, fix the pressure in one cell.
- **Consistency:** the pressure equation must use the same discrete divergence and gradient as the velocity correction.
- **Time step:** respect the diffusion and convection stability limits. Do not hide an instability by clipping values or adding unexplained damping.

## Code rules

- Python 3.11 or 3.12. Use NumPy, SciPy and Matplotlib; ask before adding another dependency.
- Use NumPy array operations instead of cell-by-cell loops in the solver.
- Factorise the pressure matrix once and reuse it while the grid and boundary conditions stay the same.
- Keep the grid, operators, boundary conditions, solver, plotting and validation in separate modules.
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

- Remote: `git@github-personal:ByteNinjaOfficial/FluxCore.git`. Always use the `github-personal` SSH alias.
- Set the commit identity locally in this repository. Do not change the global Git identity.
- Commit or push only when the owner asks. A request to commit is not a request to push.
- Stage files by name. Do not use `git add .` or `git add -A`.
- Review `git status` and `git diff --staged` before each commit.
- Keep commits small, with short messages that say what changed.
- Do not add AI attribution to commits or pull requests: no `Co-Authored-By` lines for AI tools, no "Generated with" text and no AI tags.
- Do not force-push, hard-reset or rewrite history without explicit approval.

## Files and secrets

- Never commit passwords, tokens, SSH keys or `.env` files.
- Do not commit virtual environments, caches, zip archives or bulky simulation output.
- Do not commit local agent or MCP configuration (`.agents/`, `.claude/`, `.codex/`, `.mcp.json`, `opencode.json`) unless the owner asks.
- GitHub MCP access uses browser sign-in as `ByteNinjaOfficial`. Confirm the account with `get_me` before using it, and never add a personal access token.
