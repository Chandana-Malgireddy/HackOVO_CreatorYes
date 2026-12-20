# CreatorYes

**From finding the right creator to understanding their yes.**

AI-powered creator discovery, personalized outreach, and collaboration response analysis.

Built for **OVO Hack — Track 2: Get the Creator's Yes**.

## Overview

Finding relevant creators is only the beginning of a successful brand partnership. Teams must also personalize their outreach, manage replies, identify questions and counteroffers, and decide how to proceed.

CreatorYes brings these steps into a single Streamlit workspace. It combines structured database retrieval, text relevance ranking, a locally hosted language model, and deterministic negotiation calculations with user-controlled email approval.

## Features

- **Creator discovery:** Enter campaign requirements in natural language, including relevant niches, follower ranges, and desired creator count.
- **Relevant recommendations:** Retrieve matching Instagram creators and rank them using TF-IDF cosine similarity over profile biographies and niches.
- **Grounded email personalization:** Use Qwen3 to select a relevant topic explicitly supported by the creator's biography. Preserve the actual collaboration offer and use a generic template when evidence is insufficient.
- **User-controlled outreach:** Select creators, review and edit email drafts, regenerate or reject them, and explicitly approve sending.
- **Email integration:** Send demonstration emails through SMTP and retrieve matching replies through IMAP using conversation references.
- **Reply interpretation:** Classify replies into six actionable categories with supporting text and a recommended next step.
- **Counteroffer analysis:** Extract explicit prices, calculate price differences and percentage changes, and abstain when monetary terms are ambiguous.
- **Evaluation:** Compare ranking methods and classification strategies, and test numerical extraction, email preservation, grounding, and latency.

## System architecture

```mermaid
flowchart TD
    A["Brand campaign prompt"] --> B
    subgraph G["LangGraph: creator discovery"]
        B["Requirement extraction"] --> C["SQLite retrieval and filtering"]
        C --> D["TF-IDF similarity ranking"]
    end
    DB[("Creator database")] --> C
    D --> E["User selects creators"]
    E --> F["Qwen3 topic selection + grounded email template"]
    F --> H{"User reviews draft"}
    H -->|Edit or regenerate| F
    H -->|Reject| R["Discard draft"]
    H -->|Approve| I{"Authorize sending"}
    I -->|Cancel| H
    I -->|Confirm| J["SMTP: authorized demo inbox"]
    J --> K["IMAP: retrieve matching replies"]
    K --> L["Qwen3 intent classification"]
    L --> M["Deterministic price extraction and calculation"]
    M --> N["Evidence and recommended next action"]
    N --> O["User decision"]
```

LangGraph orchestrates creator discovery. Streamlit manages the subsequent outreach, approvals, inbox monitoring, and response-analysis workflow. The local LLM performs grounded topic selection and nuanced intent classification; numerical calculations are implemented separately in Python.

## Data

The prototype uses the public [MR AI Marketer Influencers dataset](https://huggingface.co/datasets/vivekchakraverty/mr-ai-marketer-influencers-public).

| Data processing stage | Records |
|---|---:|
| Raw profiles | 14,632 |
| Cleaned, deduplicated public profiles | 8,989 |
| Cleaned profiles with biographies | 7,883 |
| Profiles with email candidates | 855 |

Preprocessing keeps successfully fetched public profiles with valid Instagram handles, removes duplicates, extracts potential email addresses from biographies, and assigns a pending-review status to contact candidates.

An extracted email is **not** a verified business contact. Actual outreach in this prototype is restricted to a configured authorized demo inbox. Profile relevance is based on available metadata, not a review of live posts, audience demographics, engagement rates, or current creator rates.

## Reply interpretation

| Category | Meaning |
|---|---|
| Accepted | The creator clearly accepts the proposed offer. |
| Declined | The creator rejects the collaboration. |
| Counteroffer | The creator proposes different compensation or terms. |
| Question | The creator requests additional information. |
| Conditional interest | The creator expresses interest subject to unresolved conditions. |
| Unclear | The response does not contain enough information to establish intent. |

**Example (simulated collaboration):**

- Brand offer: $800 for one Instagram Reel.
- Creator reply: "I'm interested, but my rate for one Reel is $1000."
- Category: Counteroffer.
- Original amount: $800.
- Requested amount: $1,000.
- Difference: +$200 (+25%).
- Recommended action: Review the proposed terms and decide whether to negotiate.

The system does not automatically accept offers or negotiate on the user's behalf.

## Evaluation

The following are measured prototype results from development and evaluation datasets, not claims of real-world campaign conversion or production reliability.

### 1. Creator ranking

Five campaign prompts were evaluated using 39 pooled creator-campaign relevance judgments, based on available profile metadata. The same candidate pools were used to compare keyword scoring and TF-IDF ranking.

| Metric | Keyword baseline | TF-IDF |
|---|---:|---:|
| Precision@5 | **96%** | 92% |
| Strong relevance precision@5 | 20% | **36%** |
| NDCG@5 | 0.7777 | **0.8700** |
| Follower constraint satisfaction | 100% | 100% |
| Mean retrieval/ranking latency | 0.184 s | 0.203 s |

TF-IDF improved NDCG@5 by approximately 11.9% relative to the keyword baseline and increased the number of strongly relevant recommendations from 5 to 9 out of 25 recommendations, at a small latency cost. Ordinary precision@5 decreased slightly.

The judgments were AI-assisted and metadata-based, rather than independently validated by human annotators. This small pooled benchmark cannot establish corpus-wide recall.

### 2. Response classification

A balanced held-out synthetic benchmark contained 60 replies across the six intent categories.

| Strategy | Accuracy | Macro F1 | Evidence grounding | Mean latency |
|---|---:|---:|---:|---:|
| Rule only | 25.00% | 0.1665 | 11.67% | <0.01 s |
| Rule-first hybrid | 95.00% | 0.9497 | 100% | 3.45 s |
| **Qwen3 LLM only** | **98.33%** | **0.9833** | **100%** | 4.04 s |

The LLM-only classifier correctly classified 59 of 60 replies, with no execution errors or fallbacks in this evaluation. The hybrid was faster, but missed additional counteroffers. The deployed intent-classification approach favors LLM-only classification and uses deterministic routines for numerical interpretation.

Evidence grounding measures whether the supporting text actually occurs in the reply; it does not independently establish whether that evidence justifies the predicted category.

### 3. Numerical counteroffer evaluation

On a 20-case development suite:

| Metric | Initial implementation | Revised implementation |
|---|---:|---:|
| Requested amount accuracy | 65% | 100% |
| Explicit price accuracy | 50% | 100% |
| Safe abstention accuracy | 87.5% | 100% |
| End-to-end numerical accuracy | 65% (13/20) | 100% (20/20) |

The revised extractor handles comma-separated numbers, decimals, explicit revised offers, and ambiguous ranges or alternative prices. These are regression results on the same development suite used for improvements, not an independent held-out estimate.

### 4. Email generation

Ten synthetic creator profiles were used to assess personalization, preservation of campaign details, and automated structural checks.

| Metric | Result |
|---|---:|
| Generation success | 10/10 |
| Exact offer preservation | 100% |
| Creator and brand name checks | 100% |
| Structure and call-to-action checks | 100% |
| Contact privacy checks | 100% |
| Grounded personalization | 8/10 |
| Grounded evidence use (among personalized drafts) | 8/8 |
| Generic fallback | 2/10 |
| Mean generation latency | 3.17 s |
| P95 generation latency | 6.69 s |

The model selects from topics supported by the biography rather than freely generating claims about a creator. Two profiles received generic fallback drafts. Automated checks do not measure persuasiveness or actual creator acceptance.

## Technology stack

| Layer | Technology |
|---|---|
| Programming language | Python 3.13 |
| User interface | Streamlit |
| Discovery orchestration | LangGraph |
| Local model | Qwen3 1.7B via Ollama |
| Structured outputs | Pydantic |
| Data and storage | Pandas, SQLite |
| Retrieval and ranking | Keyword filtering, TF-IDF, cosine similarity |
| Email delivery and retrieval | SMTP, IMAP |
| Evaluation | Scikit-learn, Matplotlib, Seaborn |

## Getting started

### Prerequisites

- Python 3.13 (the development environment used Python 3.13.5).
- Git.
- Ollama installed and running locally.
- A copy of the dataset, subject to its applicable terms.
- An email account with SMTP/IMAP access and an authorized test recipient, if testing email delivery.

### 1. Clone the repository

```powershell
git clone https://github.com/Chandana-Malgireddy/HackOVO_CreatorYes.git
cd HackOVO_CreatorYes
```

### 2. Install dependencies

```powershell

```

### 3. Set up the local model

```powershell
ollama pull qwen3:1.7b
```

Make sure Ollama is running. The application uses its local chat API at `http://localhost:11434/api/chat`.

Optional model connectivity test:

```powershell
python -m agents.llm
```

### 4. Prepare the creator database

Download the dataset from the Hugging Face link above. Place the Excel source file at:

```text
data/influencer_database.xlsx
```

Then run:

```powershell
python data/preprocess.py
python data/init_db.py
```

This creates `data/creators_cleaned.csv` and `data/creators.db`. If the database already exists and is initialized, skip the initialization step; the script is designed to fail rather than overwrite the existing creators table.

### 5. Configure demonstration email

Create a local `.env` file in the repository root:

```dotenv
SMTP_EMAIL=your-sender@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
DEMO_RECIPIENT=your-authorized-test-inbox@gmail.com
```

Use valid credentials for your own account and a test inbox you control or have permission to contact. The receiver uses the configured sender's account credentials for IMAP. For Gmail, configure an app password if required by the account settings.

Never share or commit the real `.env` file.

Test connectivity:

```powershell
python -m tests.test_email_connection
```

### 6. Start CreatorYes

```powershell
python -m streamlit run frontend/app.py
```

Open the local URL displayed in the terminal.

## Demonstration walkthrough

1. Search: "Find five beauty creators who focus on skincare and makeup tutorials."
2. Review ranked creators and their relevant profile details.
3. Select a creator and enter a hypothetical brand name and campaign offer.
4. Generate a personalized email, edit or regenerate it if needed, and approve the final draft.
5. Confirm the authorized demo inbox and send the email.
6. From the test inbox, reply to the original message without removing the conversation reference in the subject.
7. Check for replies and analyze the pending response.
8. Review the predicted intent, supporting evidence, counteroffer calculation, and recommended next action.
9. Record a user decision.

All demonstration messages are hypothetical and must not be represented as real offers from an unaffiliated brand.

## Reproduce evaluations

Run these commands from the repository root after installing dependencies and starting Ollama.

```powershell
python -m evaluation.evaluate_classifier --dataset creator_replies_holdout --strategy rule_only
python -m evaluation.evaluate_classifier --dataset creator_replies_holdout --strategy llm_only
python -m evaluation.evaluate_classifier --dataset creator_replies_holdout --strategy hybrid
python -m evaluation.evaluate_counteroffer
python -m evaluation.evaluate_email
```

The ranking benchmark uses a two-stage evaluation:

```powershell
python -m evaluation.evaluate_ranking --prepare
# Complete the relevance annotations before evaluating.
python -m evaluation.evaluate_ranking --evaluate
```

If using the already completed annotation dataset, run only the evaluation command to avoid overwriting the existing benchmark preparation. Results are written beneath `evaluation/results/`. Runtime and model outputs may vary by hardware, model version, and environment.

## Repository organization

```text
HackOVO_CreatorYes/
├── agents/
│   ├── creator_graph.py         # LangGraph discovery pipeline
│   ├── requirement_agent.py     # Campaign requirement parsing
│   ├── schemas.py               # Typed campaign requirements
│   ├── search_creator.py        # SQLite candidate retrieval
│   ├── local_ranker.py          # TF-IDF relevance ranking
│   ├── email_agent.py           # Grounded outreach generation
│   ├── email_sender.py          # Approved demo email delivery
│   ├── email_receiver.py        # Matched reply retrieval
│   ├── response_classifier.py   # Reply intent and interpretation
│   ├── price_extractor.py       # Deterministic numerical analysis
│   └── llm.py                   # Local Ollama integration
├── data/
│   ├── preprocess.py
│   └── init_db.py
├── evaluation/
│   ├── datasets/
│   ├── results/
│   ├── evaluate_classifier.py
│   ├── evaluate_counteroffer.py
│   ├── evaluate_email.py
│   └── evaluate_ranking.py
├── frontend/
│   └── app.py
├── tests/
├── .gitignore
└── README.md
```

## Responsible use and limitations

- The prototype restricts outbound email to one configured demo recipient and requires explicit user approval before sending.
- Extracted contact candidates require independent verification and a legitimate business purpose before any future live outreach.
- No automatic negotiation, agreement, or unapproved follow-up is performed.
- Credentials, raw contact datasets, private email drafts, replies, and databases should remain local and outside version control. Review any evaluation artifacts before publishing them for personal contact information.
- The dataset is a static snapshot. Creator profiles, follower counts, and contact availability may be outdated.
- The current ranking is lexical rather than embedding-based, and cannot guarantee creator suitability, budget fit, or engagement.
- The numerical extractor handles explicit dollar amounts and abstains on unsupported or ambiguous terms; its output is advisory, not a contractual commitment.
- Evaluation datasets are small and mostly synthetic. Larger, independently annotated benchmarks and consented real-world testing are needed before production deployment.

## Future work

- Embedding-based retrieval and reranking for richer semantic matching.
- Verified creator business contact management and consent-based live outreach.
- Better parsing of multi-currency offers, deliverables, and contractual terms.
- Persistent campaign history and multi-turn negotiation support.
- Larger human-annotated evaluation datasets and real-world outcome measurements.

## Why CreatorYes?

CreatorYes focuses on the steps that follow discovery as well as the search itself: selecting relevant creators, drafting grounded outreach, understanding responses, and making informed collaboration decisions. Its combination of local AI, deterministic calculations, measurable evaluation, and explicit user control turns a fragmented marketing workflow into one coherent prototype.

**Built for OVO Hack — Get the Creator's Yes.**
