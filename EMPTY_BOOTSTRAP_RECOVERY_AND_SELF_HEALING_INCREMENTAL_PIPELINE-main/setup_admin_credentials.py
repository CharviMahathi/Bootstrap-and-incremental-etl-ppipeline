import hashlib
import json
import secrets
from getpass import getpass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SECRETS_DIR = PROJECT_ROOT / ".streamlit"
SECRETS_FILE = SECRETS_DIR / "secrets.toml"

ADMIN_USERNAMES = ["Yashitha", "Charvi", "Sujitha", "Lowkya"]
PBKDF2_ITERATIONS = 310000

print("\nSELF-HEALING PIPELINE — ADMIN CREDENTIAL SETUP")
print("Create or replace the four local admin passwords.")
print("Passwords are entered invisibly and stored only as salted hashes.\n")

entries = []

for username in ADMIN_USERNAMES:
    while True:
        password = getpass(f"Set password for {username}: ")
        confirm = getpass(f"Confirm password for {username}: ")

        if not password:
            print("Password cannot be empty. Try again.")
            continue

        if password != confirm:
            print("Passwords do not match. Try again.")
            continue

        if len(password) < 10:
            print("For real deployments, use at least 10 characters.")
            answer = input("Keep this shorter password for local demo use? (y/N): ").strip().lower()
            if answer != "y":
                continue

        salt = secrets.token_bytes(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            PBKDF2_ITERATIONS
        ).hex()

        entries.append((username, salt.hex(), password_hash))
        break

SECRETS_DIR.mkdir(parents=True, exist_ok=True)

toml_lines = []
for username, salt, password_hash in entries:
    toml_lines.extend([
        "[[admin_users]]",
        f"username = {json.dumps(username)}",
        f"salt = {json.dumps(salt)}",
        f"password_hash = {json.dumps(password_hash)}",
        ""
    ])

SECRETS_FILE.write_text("\n".join(toml_lines), encoding="utf-8")

gitignore = PROJECT_ROOT / ".gitignore"
existing = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
ignore_entry = ".streamlit/secrets.toml"

if ignore_entry not in existing.splitlines():
    with gitignore.open("a", encoding="utf-8") as file:
        if existing and not existing.endswith("\n"):
            file.write("\n")
        file.write(ignore_entry + "\n")

print("\nAdmin credential hashes saved to .streamlit/secrets.toml")
print("That file has been added to .gitignore.")
print("Restart Streamlit after setup:")
print("python -m streamlit run dashboard/app.py")
