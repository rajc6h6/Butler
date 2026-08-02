import subprocess
import os
import sys

script_path = os.path.join("src", "checkout_automation.py")
try:
    print(f"Executing {script_path}...")
    result = subprocess.run(
        [sys.executable, script_path, "https://example.com/payment", "4242424242424242", "123"],
        capture_output=True,
        text=True,
        check=True
    )
    print("STDOUT:")
    print(result.stdout)
except subprocess.CalledProcessError as e:
    print("FAILED!")
    print("STDOUT:")
    print(e.stdout)
    print("STDERR:")
    print(e.stderr)
