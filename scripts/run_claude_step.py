"""Step 3 helper: read prompt template, substitute date, invoke claude CLI."""
import subprocess, sys, os

def main():
    date = sys.argv[1] if len(sys.argv) > 1 else None
    if not date:
        print("Usage: run_claude_step.py <YYYY-MM-DD>", file=sys.stderr)
        sys.exit(1)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    prompt_path = os.path.join(script_dir, "prompts", "daily-prompt.txt")
    claude_path = os.path.join(os.environ.get("USERPROFILE", ""),
                               ".local", "bin", "claude.exe")

    with open(prompt_path, "r", encoding="utf-8") as f:
        prompt = f.read()

    prompt = prompt.replace("{{DATE}}", date)

    result = subprocess.run(
        [claude_path, "-p", prompt],
        capture_output=False,
        timeout=1200,
        cwd=script_dir,
    )
    sys.exit(result.returncode)

if __name__ == "__main__":
    main()
