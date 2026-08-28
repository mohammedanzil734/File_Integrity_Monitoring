# File Integrity Monitoring (FIM) System

A Python-based File Integrity Monitoring system that detects unauthorized or unexpected changes to files by using SHA-256 hashing.

The project monitors a selected directory and detects three types of file changes:

* **ADDED** — A new file appears that was not part of the trusted baseline
* **MODIFIED** — An existing file's SHA-256 hash changes
* **DELETED** — A file from the trusted baseline is no longer present

When a new change is detected, the system records the event locally, sends an email notification, and automatically creates a Jira ticket.

---

## Project Overview

File Integrity Monitoring is commonly used in cybersecurity to detect changes to security-sensitive files, system configurations, application files, and other critical resources.

The main goal of this project was to understand how FIM works at a fundamental level and implement the core detection workflow myself using Python.

The project covers:

* SHA-256 based file integrity verification
* Trusted baseline creation
* File addition, modification, and deletion detection
* Local alert logging
* Email notification
* Jira REST API integration

---

## Architecture

![Architecture Diagram](images/architecture.png)

---

## How It Works

### 1. Trusted Baseline

The system uses `hashes.json` as the trusted baseline.

The baseline represents the known-good state of the monitored files.

For example:

```json
{
    "settings.json": "e6ec9f5e4f87afe6f62f8cec0d86beaf5c0f9dc8e7a3346f46557b5e9626a3aa",
    "config.txt": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
}
```
![Baseline File](images/baseline.png)

---

### 2. SHA-256 Hashing

Each monitored file is read as binary data and processed using SHA-256.

The implementation reads the file in 4096-byte chunks rather than loading the entire file into memory.

Conceptually:

```text
File
 ↓
Read bytes
 ↓
SHA-256
 ↓
256-bit digest
 ↓
64-character hexadecimal hash
```

If the file contents change, the resulting hash will normally change as well.

---

### 3. Change Detection

The current file state is compared with the trusted baseline.

The system identifies:

```text
File not in baseline
        ↓
      ADDED


File exists in baseline
        +
Current hash != baseline hash
        ↓
     MODIFIED


File exists in baseline
        +
File no longer exists
        ↓
     DELETED
```

The system also keeps the previous scan state in memory.

This prevents the same unchanged modification from generating an alert during every 10-second monitoring cycle.

---

## Alert Workflow

When a new change is detected:

Each alert contains:

* Timestamp
* Change type
* Filename
* Previous/baseline hash
* Current hash

---

## Email Integration

When a change is detected, the system sends an email containing the event details.

Example:

![Email Alert](images/email.png)

The email functionality uses Python's SMTP libraries.

Credentials are loaded from environment variables rather than being hard-coded in the source code.

---

## Jira Integration

The project uses the Jira REST API to automatically create a Jira issue when a FIM event occurs.

The workflow is:

```text
FIM Event
    ↓
Python
    ↓
HTTP POST
    ↓
Jira REST API
    ↓
Authentication
    ↓
Jira Issue
```

The project uses:

* Jira Cloud REST API v3
* Atlassian email address
* Jira API token
* HTTP Basic Authentication

Example result:

![Jira Ticket](images/jira.png)

This allows a detected security event to become a trackable task for investigation and remediation.

---

## Testing

I tested the system using three primary scenarios.

### 1. File Modification

I modified `settings.json`.

The SHA-256 hash changed:

```text
Old hash:
e6ec9f5e4f87afe6f62f8cec0d86beaf5c0f9dc8e7a3346f46557b5e9626a3aa

New hash:
8ab92ace1c8fac38a5660c4c8709aa16db29536a89e7e5da1af80fb254d94595
```

The system generated:

![Output](images/modified.png)

* Saved the alert
* Sent an email
* Created a Jira ticket

---

### 2. File Deletion

I deleted `config.txt`.

The system detected that the file was present in the baseline but missing from the current scan.

Result:

![Output](images/deleted.png)

A Jira ticket and email notification were generated.

---

### 3. File Addition

I created a new file named `test.py`.

Because it was not present in the original baseline, the system identified it as an addition.

Result:

![Output](images/added.png)

Again, the alert was logged, emailed, and converted into a Jira ticket.

---


## Technologies Used

| Technology      | Purpose                                   |
| --------------- | ----------------------------------------- |
| Python          | Core FIM implementation                   |
| `hashlib`       | SHA-256 hashing                           |
| JSON            | Baseline and alert storage                |
| SMTP            | Email notifications                       |
| Requests        | HTTP communication                        |
| Jira REST API   | Automated ticket creation                 |
| `python-dotenv` | Environment variable management           |

---

## Project Structure

```text
fim-project/
│
├── src/
│   └── fim_hash.py // Actual Hash Comparing Script
    ├── hash_generator.py // Baseline Generating Script
    ├── hashes.json
    ├── alerts.json
│
├── test_files/
│   ├── settings.json
│   ├── config.txt
│   └── ...

├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Configuration

Create a `.env` file based on `.env.example`.

Example:

```text
FIM_SENDER_EMAIL=
FIM_SENDER_PASSWORD=
FIM_RECIPIENT_EMAIL=

JIRA_URL=
JIRA_PROJECT=SCRUM
JIRA_EMAIL=
JIRA_API_TOKEN=
```

Sensitive credentials should never be committed to GitHub.

The `.env` file should be included in `.gitignore`.

---

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd fim-project
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Configure the `.env` file.

Then run:

```bash
python src/hash_generator.py
```
and then:

```bash
python src/fim_hash.py
```

---

## Current Limitations

This project is a learning-focused implementation of the core FIM concept.

Current limitations include:

* Monitoring is limited to the configured directory.
* The current implementation uses periodic polling.
* Previous scan state is stored only in memory.
* The project does not determine whether a change is malicious by itself.
* JSON files are used for local storage.
* It does not currently monitor Windows Registry keys directly.
* It does not perform automatic remediation.

---

## What I Learned

Through this project, I gained practical experience with:

* File integrity monitoring concepts
* Cryptographic hashing and SHA-256
* Baseline-based detection
* File change detection
* Python security scripting
* SMTP email integration
* REST API integration
* Jira automation
* Environment-variable-based credential management
* SOC alert workflows
* Security-sensitive Windows and Linux resources

The project also helped me understand the difference between detecting a technical change and determining whether that change represents a security incident.

---
