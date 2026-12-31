# HireDesk Git Workflows

## Initial Setup

```bash
# 1. Navigate to project directory
cd C:\WORK\GGTP_BLR_PD_SEP_26\Projects\Individual\Jyothish-Boyina\HRMS Agent

# 2. Initialize git repository
git init

# 3. Stage the .gitignore first (so API keys are never tracked)
git add .gitignore

# 3. Commit the gitignore
git commit -m "chore: add gitignore - excludes db files, env, pycache, ui artifacts"

# 4. Add all source files (excluding .env which is gitignored)
git add .

# 5. Commit the initial implementation
git commit -m "feat: initial HireDesk production-grade implementation"

# 6. Create and switch to main branch
git branch -M main
```

## Daily Development Workflow

```bash
# 1. Pull latest changes (if working in team)
git pull origin main

# 2. Create a new branch for your feature/fix
git checkout -b feature/your-feature-name

# 3. Make your code changes

# 4. Test your changes
python -c "from src.database import engine, SessionLocal, Base; from src.workflow import TicketState, workflow, app; print('Imports OK')"

# 5. Run the test suite
python tests/test_cases.py 2>&1 | head -20

# 6. Stage and commit your changes
git add .
git commit -m "feat: your descriptive commit message"

# 7. Push to remote (if applicable)
git push origin feature/your-feature-name
```

## Release Workflow

```bash
# 1. Ensure all tests pass
python tests/test_cases.py 2>&1 | grep -E "Total|Normal|Attack"

# 2. Update version in plan.md if needed

# 3. Create release branch
git checkout -b release/v1.0.0

# 4. Final test run
python -c "
from src.database import engine, SessionLocal, Base
print(f'Database URL: {engine.url}')
print('Release candidate ready')
"

# 5. Merge to main
git checkout main
git merge release/v1.0.0

# 6. Tag the release
git tag v1.0.0

# 7. Push with tags
git push origin main --tags
```

## Important Git Rules

### ✅ DO:
- Always stage `.gitignore` first when initializing repo
- Keep `.env` file gitignored and never commit it
- Use `python -c "from src.database import..."` to verify imports after changes
- Run `python tests/test_cases.py` before committing
- Document any new environment variables in CLAUDE.md and .env.example

### ❌ DON'T:
- Commit `.env` file (it's gitignored for a reason!)
- Push API keys to any repository
- Skip the test suite before commits
- Commit `.db` files (also gitignored)
- Add sensitive data to code comments

## Environment Variable Management

### Local Development
1. Copy `.env` to have the template (do NOT commit the actual values)
2. Set actual values as system environment variables:
   ```bash
   set OPENAI_API_KEY=sk-your-key-here
   set GEMINI_API_KEY=your-gemini-key
   set DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/hiredesk_db
   ```
3. Run the application: `python -m src.database` or `python tests/test_cases.py`

### Production/CI/CD
1. Set environment variables in your CI/CD platform (GitHub Actions, GitLab CI, etc.)
2. Never store them in code or committed files
3. Example GitHub Actions secret setup:
   ```yaml
   env:
     OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
     GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
     DATABASE_URL: ${{ secrets.DATABASE_URL }}
   ```

### .env File Usage
The `.env` file is provided as a **template only** - copy it and fill in actual values as system environment variables. The `src/database.py` reads via `os.getenv()`.

## Verification After Git Operations

After any git operation (checkout, merge, rebase), verify:

```bash
# Verify all imports still work
python -c "from src.database import engine, SessionLocal, Base; from src.workflow import TicketState, workflow, app; print('All imports OK')"

# Verify test suite still passes
python tests/test_cases.py 2>&1 | grep "Total test cases"

# Verify .env is still gitignored
git status --porcelain | grep ".env" && echo "ERROR: .env is tracked!" || echo ".env is properly gitignored"
```

## Branch Naming Conventions

- `main` - Production-ready code only
- `feature/` - New features (e.g., `feature/multi-provider-routing`)
- `bugfix/` - Bug fixes (e.g., `bugfix/token-limit-crash`)
- `hotfix/` - Critical production fixes (e.g., `hotfix/security-vulnerability`)
- `release/` - Release candidates (e.g., `release/v1.0.0`)
- `docs/` - Documentation updates only