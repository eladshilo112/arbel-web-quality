"""Run a reproducible end-to-end smoke check with synthetic local pages."""
import subprocess
import sys
import tempfile
from pathlib import Path

from quality import audit_run
from reliability import doc


def main():
    root = Path(tempfile.mkdtemp(prefix="web-quality-")).resolve()
    print(root, flush=True)
    for name, page in [
        ("original", doc),
        ("broken", doc.replace("מידע לדוגמה", "מידע שגוי")),
        ("corrected", doc + "<!-- fixed -->"),
    ]:
        (root / name).mkdir()
        (root / name / "index.html").write_text(page, encoding="utf-8")

    def invoke(command, source, expected, *arguments):
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("quality.py")),
             command, str(root / source), "--out", str(root / "runs"), *arguments],
            capture_output=True, text=True, timeout=180,
        )
        if result.returncode != expected:
            raise RuntimeError((command, result.returncode, result.stdout, result.stderr))
        folder = Path(result.stdout.splitlines()[0])
        record = audit_run(folder)
        if record["code"] != expected:
            raise ValueError("Unexpected verdict")
        print(command, expected, folder / "report.html", flush=True)
        return folder, record

    baseline, _ = invoke("baseline", "original", 0)
    broken, findings = invoke("check", "broken", 1, "--baseline", str(baseline))
    if not all("content" in r["fail"] and r["initial_pixels"] == 0
               and r["opened_pixels"] > 0 for r in findings["rows"]):
        raise ValueError("The hidden-content change was not isolated")
    invoke("retest", "corrected", 0, "--baseline", str(baseline), "--previous", str(broken))


if __name__ == "__main__":
    main()
