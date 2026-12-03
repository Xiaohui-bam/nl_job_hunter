# NL Job Hunter — AI-Powered Job Discovery Agent

A single-agent application built with the **Claude Agent SDK** that automatically discovers, evaluates and ranks job opportunities in the Netherlands based on a candidate's professional profile.

## Features

- Searches Glassdoor using JobSpy.
- Automatically searches for Data Scientist, AI Engineer and Machine Learning Engineer roles.
- Filters vacancies to the past 24 hours.
- Requests up to 100 vacancies per role.
- Uses custom MCP tools for job discovery, profile retrieval, evaluation and storage.
- Combines deterministic scoring (60%) with LLM-based semantic evaluation (40%).
- Automatically deduplicates vacancies and exports the top 10 matches.
- Monitors execution progress and retries missing evaluations.

## Getting Started

### 1. Clone the repository

Open Git Bash and run:

```bash
git clone https://github.com/Xiaohui-bam/nl_job_hunter.git
cd nl_job_hunter
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

```bash
source .venv/Scripts/activate
```

### 4. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -U -r requirements.txt
```

### 5. Configure the Anthropic API key

Obtain an API key from the [Anthropic Console](https://console.anthropic.com/settings/keys).

Open the `.env` file:

```bash
notepad .env
```

Add your API key:

```env
ANTHROPIC_API_KEY=your_api_key
```

### 6. Customize your candidate profile

```bash
notepad data/profile.json
```

Update your professional experience, technical skills and preferences.

### 7. Run the agent

```bash
python agent.py
```

No command-line arguments are required.

## Architecture

```text
Claude Agent SDK
    ├── Candidate Profile Tool
    ├── Job Discovery Tool (JobSpy)
    ├── Job Description Tool
    └── Evaluation & Storage Tool
                │
        Hybrid Job Matching
                │
         Top 10 Ranked Jobs
```

Claude autonomously selects tools and evaluates job descriptions. Python supervises execution, validates completion and retries missing evaluations.

## Output

| File | Description |
|---|---|
| `data/top10.csv` | Top 10 matched vacancies |
| `data/top10.json` | Detailed matching results |
| `data/glassdoor_results.json` | Historical evaluations |
| `data/evaluation_errors.json` | Evaluation errors |

Open the output folder in Windows Explorer:

```bash
explorer.exe data
```

## Subsequent Runs

```bash
cd nl_job_hunter
source .venv/Scripts/activate
python agent.py
```