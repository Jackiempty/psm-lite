# PSM-Lite: Public Safety Declaration Process Management System

PSM-Lite is a lightweight, process-oriented management system designed for public safety declaration services. It streamlines the complex 25-step workflow from initial quoting to final archiving, ensuring data accuracy and operational efficiency through automation and strict flow control.

## Core Functionalities

### 1. 25-Step State Machine Management
The system tracks every stage of the public safety declaration lifecycle. Each step features dedicated forms to capture essential data—from financial quotes and site inspections to technical certifications and government submissions—ensuring no critical information is missed.

### 2. Automated Scheduler & Case Generation
Equipped with a daily background scanner, PSM-Lite automatically monitors the "Next Declaration Date" for all facilities. When a deadline is within 10 days, the system proactively archives the previous case and generates a new "Pending Quote" case for the upcoming year.

### 3. Mandatory Flow Control & Dynamic Assignment
To prevent process fragmentation, the system enforces strict flow progression. At the completion of each step, the user must assign a responsible person for the next phase. The system blocks state updates until a valid assignment is made, ensuring clear accountability.

### 4. Independent Drawing Loan Module
A dedicated subsystem for managing physical blueprints and documents. It tracks loan dates, scanning status, and return records, providing real-time visibility into whether documents are held by the client, the firm, or pending return.

### 5. Financial Tracking & Analytics
PSM-Lite integrates financial data directly into the workflow. It automatically calculates totals based on tax types, tracks down payments, manages bad debts, and generates quarterly financial summaries that can be exported directly to Excel (.xlsx).

## Key Features

- **Data-Driven Flexibility**: Utilizes a dynamic JSON-based storage strategy for step-specific data, allowing the system to adapt to process changes without requiring complex database schema migrations.
- **Two-Way Flow with Data Preservation**: Supports "Return to Previous Step" functionality. The system intelligently preserves previously entered data using persistent session states, allowing for quick corrections without redundant data entry.
- **All-Member Visibility Dashboard**: Promotes team transparency through a centralized dashboard. All active cases are visualized by their current step and assignee, allowing the team to identify bottlenecks at a glance.
- **Lightweight & Persistent Architecture**: Powered by Python and SQLite, the system is designed for low overhead. It supports robust data persistence via Docker volume mapping, ensuring safety during container updates or system reboots.
- **Business Logic Roles**: Instead of rigid Role-Based Access Control (RBAC), the system utilizes business-centric role identifiers (Supervisor, Technician, Admin) to drive the workflow while maintaining a flexible, assign-based operational model.

## Technology Stack

- **Frontend/Backend**: Python (Streamlit)
- **Database**: SQLite3
- **Automation**: Background Threading / Schedule
- **Deployment**: Docker, Docker Compose, Windows VBS Shell

---

## Documentation

For detailed instructions on setting up and using the system, please refer to the following documents:

- **[Installation Guide](deployment.md)**: Steps for Windows standalone and NAS/Docker deployment.
- **[User Manual](user_manual.md)**: Detailed operational guide for the 25-step process.
- **[Architecture Overview](architecture.md)**: Technical specifications and environment requirements.

---

## Disclaimer
This project is a "pure vibe code" implementation using Gemini 3.1 Pro (Preview) in Copilot, created primarily for experimental, educational, and proof-of-concept purposes. The architecture and logic were built rapidly based on AI-assisted prototyping. It is provided "as is" without any warranties of reliability, security, or data integrity.

**Please DO NOT use this system for any commercial purposes, production environments, or actual public safety declaration operations.** The authors assume no liability for any data loss, legal issues, or damages arising from the use of this software.

## License

This project is licensed under the [Creative Commons Attribution-NonCommercial 4.0 International License](https://creativecommons.org/licenses/by-nc/4.0/) (or PolyForm Noncommercial License). 
See the `LICENSE` file in the root directory for more information.