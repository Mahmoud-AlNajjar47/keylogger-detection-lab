# 🔐 Keylogger Detection Lab

> **Educational malware sample + blue-team detection rules for SOC analysts.**  
> Simulates T1056.001 (Input Capture: Keylogging) and provides matching Splunk & Wazuh detections.

---

## ⚠️ Disclaimer

This project is **strictly for educational and authorized security testing purposes**.  
Running this software on any system without **explicit written permission** is illegal under computer fraud laws (e.g., Egypt Cybercrime Law No. 175/2018, CFAA, Computer Misuse Act).  
The author assumes **no liability** for misuse.

---

## 📋 Overview

This lab demonstrates the full attack-detection lifecycle for a common endpoint threat:

| Component | Description |
|---|---|
| `src/keylogger.py` | Python-based keylogger (red-team simulation) |
| `src/log_analyzer.py` | Blue-team log parser and keyword alerter |
| `detection/splunk_rules.spl` | 6 Splunk SPL detection queries |
| `detection/wazuh_rules.xml` | 5 Wazuh custom rules with correlation |

---

## 🎯 MITRE ATT&CK Mapping

| Tactic | Technique | ID |
|---|---|---|
| Collection | Input Capture: Keylogging | T1056.001 |
| Exfiltration | Exfiltration Over Alternative Protocol | T1048 |
| Persistence | Boot/Logon Autostart: Registry Run Keys | T1547.001 |

---

## 🔴 Red Team – Keylogger Features

- **Keystroke capture** with timestamps and active window context
- **Clipboard capture** on startup
- **Per-application logging** (knows which app you're typing in)
- **Email exfiltration simulation** via SMTP (configurable interval)
- **JSON-lines output** format for easy SIEM ingestion
- **Disk persistence** with periodic flush

### Run (in isolated lab VM only)

```bash
pip install -r requirements.txt
python src/keylogger.py
# Press ESC to stop
```

### Sample log output (`keylog.json`)

```json
{"timestamp": "2024-11-01T10:23:45Z", "host": "LAB-PC", "os": "Windows 10", "window": "Google Chrome", "key": "p"}
{"timestamp": "2024-11-01T10:23:45Z", "host": "LAB-PC", "os": "Windows 10", "window": "Google Chrome", "key": "a"}
{"timestamp": "2024-11-01T10:23:46Z", "host": "LAB-PC", "os": "Windows 10", "window": "Google Chrome", "key": "[CLIPBOARD: hunter2]"}
```

---

## 🔵 Blue Team – Detection & Analysis

### 1. Log Analyzer (local)

```bash
python src/log_analyzer.py --file keylog.json
```

Output includes:
- Session timeline (host, OS, start/end)
- Keystroke breakdown by application
- Clipboard capture events
- Sensitive keyword hits (password, token, api_key, etc.)
- Reconstructed typed text

### 2. Splunk Detection Rules

File: `detection/splunk_rules.spl`

| Rule | Detects | Severity |
|---|---|---|
| Rule 1 | Python process loading pynput / keyboard hooks | HIGH |
| Rule 2 | SMTP outbound from non-mail process | MEDIUM |
| Rule 3 | Keylog file written to disk | HIGH |
| Rule 4 | Low-level keyboard hook via Windows API | CRITICAL |
| Rule 5 | Registry Run key persistence | HIGH |
| Rule 6 | Hook + SMTP correlation within 10 min | CRITICAL |

### 3. Wazuh Custom Rules

File: `detection/wazuh_rules.xml` — deploy to `/var/ossec/etc/rules/local_rules.xml`

| Rule ID | Level | Detects |
|---|---|---|
| 100100 | 12 | pynput / keyboard API in command line |
| 100101 | 12 | Keylog file created on disk |
| 100102 | 10 | Unexpected SMTP from non-mail process |
| 100103 | 13 | Registry Run key persistence |
| 100104 | 15 | **Correlation: hook + SMTP on same host (10 min)** |

---

## 🏗️ Architecture

```
Attacker endpoint
│
├── keylogger.py          ← T1056.001: captures keystrokes + clipboard
│   ├── Writes keylog.json to disk         → triggers Rule 100101 (Wazuh) / Rule 3 (Splunk)
│   └── SMTP email every 5 min (optional)  → triggers Rule 100102 (Wazuh) / Rule 2 (Splunk)
│
Sysmon (on endpoint)
│
├── Event 1  (Process Create)  → Rule 100100
├── Event 3  (Network Conn)    → Rule 100102
├── Event 11 (File Created)    → Rule 100101
└── Event 13 (Registry Set)    → Rule 100103
│
SIEM (Splunk / Wazuh)
│
└── Correlation Rule 100104 / SPL Rule 6
    └── Alert → SOC Analyst
```

---

## 🔍 How a SOC Analyst Would Investigate This

1. **Initial alert**: Wazuh Rule 100104 (level 15) fires → ticket created
2. **Triage**: Check `agent.name`, `win.eventdata.image`, `win.eventdata.commandLine`
3. **Pivot**: Search for all activity from that host in the last 24h
4. **Evidence collection**:
   - Which applications were targeted?
   - Was the SMTP connection successful? (check firewall logs)
   - Is the keylogger persisted? (check registry/autorun)
5. **Containment**: Isolate host, kill process, remove persistence key
6. **IOCs**: Hash of `keylogger.py`, SMTP destination IP, registry key path

---

## 🛠️ Lab Setup Recommendation

| Component | Tool |
|---|---|
| Victim VM | Windows 10 (VirtualBox / VMware) |
| Endpoint telemetry | Sysmon + Wazuh agent |
| SIEM | Wazuh Manager or Splunk (free trial) |
| Network isolation | Host-only adapter (no internet) |

---

## 📁 Project Structure

```
keylogger-detection-lab/
├── src/
│   ├── keylogger.py        # Malware simulation
│   └── log_analyzer.py     # Blue-team log parser
├── detection/
│   ├── splunk_rules.spl    # Splunk SPL queries
│   └── wazuh_rules.xml     # Wazuh custom rules
├── requirements.txt
└── README.md
```

---

## 🧠 Key Takeaways

- Keyloggers are detectable through **process behavior**, **file system events**, and **network anomalies** — not just signatures
- **Correlation rules** (combining multiple weak signals) dramatically reduce false negatives
- JSON-structured logging makes SIEM ingestion and analysis significantly faster
- The same Sysmon event IDs (1, 3, 11, 13) cover a wide range of malware behaviors beyond keyloggers

---

*Built as part of a SOC detection engineering portfolio. All testing performed in isolated lab environments.*
