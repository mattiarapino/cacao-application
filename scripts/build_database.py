"""Fill the database data/cocoa.db with all sources (run once by hand).

Usage, from the folder "Cacao Application" with the venv active:
    python scripts/build_database.py

On an empty database this loads the full history (takes 2-3 minutes, Open-Meteo may
ask to wait one minute). On a filled database it only loads the missing days, the
same as the update button in the app.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import sys
from pathlib import Path

# Make the project folder importable when the script is started from anywhere.
# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cocoa_risk import config, update  # noqa: E402


# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def show(done: int, total: int, result: update.UpdateResult) -> None:
    """Print one line per finished source."""
    mark = {"ok": "OK ", "offline": "OFF", "error": "ERR"}[result.status]
    print(f"[{done:>2}/{total}] {mark} {result.name:<40} {result.message}", flush=True)


if __name__ == "__main__":
    print(f"Database: {config.DB_PATH}\n")
    results = update.update_all(progress=show)
    failed = [r for r in results if r.status != "ok"]
    print(f"\n{len(results) - len(failed)} of {len(results)} sources OK.")
    sys.exit(1 if failed else 0)
