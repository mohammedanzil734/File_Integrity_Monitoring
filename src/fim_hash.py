import os, json, time, hashlib, smtplib, requests
from pathlib import Path
from datetime import datetime
from email.message import EmailMessage
from dotenv import load_dotenv
load_dotenv()

MONITOR_DIR = Path("../test_files")
BASELINE_FILE = Path("hashes.json")
ALERT_LOG = Path("alerts.json")
CHECK_INTERVAL = 10
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = os.getenv("FIM_SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("FIM_SENDER_PASSWORD")
RECIPIENT_EMAIL = os.getenv("FIM_RECIPIENT_EMAIL")
JIRA_URL = os.getenv("JIRA_URL")
JIRA_PROJECT = os.getenv("JIRA_PROJECT", "SCRUM")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")

def calculate_sha256(file_path):
    sha256 = hashlib.sha256()
    try:
        with open(file_path, "rb") as file:
            while chunk := file.read(4096):
                sha256.update(chunk)
    except FileNotFoundError as error:
        print(f"Could not read {file_path}: {error}")
        return None
    return sha256.hexdigest()

def get_current_hashes():
    current_hashes = {}
    if not MONITOR_DIR.exists():
        print(f"Monitoring directory does not exist: {MONITOR_DIR}")
        return current_hashes

    for file_path in MONITOR_DIR.iterdir():
        if file_path.is_file():
            file_hash = calculate_sha256(file_path)
            if file_hash is not None:
                current_hashes[file_path.name] = file_hash
    return current_hashes

def load_baseline():
    try:
        with open(BASELINE_FILE, "r") as file:
            return json.load(file)
    except FileNotFoundError:
        print(f"Baseline file not found: {BASELINE_FILE}")
    return {}

def save_alert(alert):
    alerts = []
    try:
        if ALERT_LOG.exists():
            with open(ALERT_LOG, "r") as file:
                alerts = json.load(file)

        alerts.append(alert)

        with open(ALERT_LOG, "w") as file:
            json.dump(alerts, file, indent=4)

    except json.JSONDecodeError as error:
        print(f"Could not save alert log: {error}")

def send_email_alert(filename, old_hash, new_hash, change_type):
    if not all([SENDER_EMAIL, SENDER_PASSWORD, RECIPIENT_EMAIL]):
        print("Email settings are not configured.")
        return
    message = EmailMessage()
    message["Subject"] = f"FIM Alert: {change_type} - {filename}"
    message["From"] = SENDER_EMAIL
    message["To"] = RECIPIENT_EMAIL

    message.set_content(
        f"""File Integrity Monitoring Alert

Change Type: {change_type}
File: {filename}
Old Hash: {old_hash}
New Hash: {new_hash}
Time: {get_timestamp()}
""")
    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(message)
        print("Email alert sent.")
    except smtplib.SMTPException as error:
        print(f"Email error: {error}")

def create_jira_ticket(filename, old_hash, new_hash, change_type):
    if not all([JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN, JIRA_PROJECT]):
        print("Jira settings are not configured.")
        return

    url = f"{JIRA_URL}/rest/api/3/issue"

    description = (
        f"File integrity change detected.\n"
        f"File: {filename}\n"
        f"Change Type: {change_type}\n"
        f"Old Hash: {old_hash}\n"
        f"New Hash: {new_hash}\n"
        f"Time: {get_timestamp()}"
    )
    payload = {
        "fields": {
            "project": {"key": JIRA_PROJECT},
            "summary": f"FIM Alert: {change_type} - {filename}",
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": description}]
                    }
                ]
            },
            "issuetype": {"name": "Task"}
        }
    }

    try:
        response = requests.post(url,json=payload,auth=(JIRA_EMAIL, JIRA_API_TOKEN),headers={"Accept": "application/json"},timeout=10)
        if response.status_code == 201:
            issue_key = response.json().get("key")
            print(f"Jira ticket created: {issue_key}")
        else:
            print(f"Jira request failed: {response.status_code}")
            print(response.text)
    except requests.RequestException as error:
        print(f"Jira connection error: {error}")


def create_alert(filename, old_hash, new_hash, change_type):
    alert = {
        "timestamp": get_timestamp(),
        "change_type": change_type,
        "filename": filename,
        "old_hash": old_hash,
        "new_hash": new_hash
    }
    print(
        f"\nFIM ALERT | {change_type} | {filename}\n"
        f"Old hash: {old_hash}\n"
        f"New hash: {new_hash}"
    )
    save_alert(alert)
    send_email_alert(filename, old_hash, new_hash, change_type)
    create_jira_ticket(filename, old_hash, new_hash, change_type)

# current = {
#     importantfile.txt : msbnsdskskklsslslsmsmsms
#     importantfile2.txt : wdqwdadasdxadasdasdads
# }
def process_changes(baseline, current, previous_current):
    for filename, current_hash in current.items():
        if filename not in baseline:
            if previous_current.get(filename) != current_hash:
                create_alert(filename, None, current_hash, "ADDED")

        elif current_hash != baseline[filename]:
            if previous_current.get(filename) != current_hash:
                create_alert(filename,baseline[filename],current_hash,"MODIFIED")

    for filename, baseline_hash in baseline.items():
        if filename not in current:
            if filename in previous_current:
                create_alert(filename,baseline_hash,None,"DELETED")

def get_timestamp():
    return datetime.now().strftime("%d/%m/%Y %I:%M:%S %p")


def main():
    baseline = load_baseline()
    if not baseline:
        print("Warning: baseline is empty.")
        print("Create a known-good baseline before starting monitoring.")
        return
    previous_current = get_current_hashes()
    print("File Integrity Monitoring started.")
    print(f"Monitoring: {MONITOR_DIR}")
    print(f"Checking every {CHECK_INTERVAL} seconds.")
    while True:
        try:
            current = get_current_hashes()
            process_changes(baseline, current, previous_current)
            previous_current = current
            time.sleep(CHECK_INTERVAL)
        except KeyboardInterrupt:
            print("\nFIM monitoring stopped.")
            break
        except Exception as error:
            print(f"Monitoring error: {error}")
            time.sleep(CHECK_INTERVAL)
if __name__ == "__main__":
    main()