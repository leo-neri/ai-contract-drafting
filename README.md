# AI Contract Drafting

A Django app that helps lawyers draft, review and manage contracts with LLMs (Claude and GPT).

[Leia em português](README.pt-BR.md)

## What it does

- **Guided drafting:** builds a contract from a template plus a smart questionnaire, then fills it with the LLM.
- **Context extraction:** pulls parties, dates and key terms out of free text and uploaded PDFs.
- **Compliance review:** asks the model to flag gaps, inconsistencies and risks in a draft.
- **Google Docs export:** writes the final contract to Google Docs and shares it.
- **Templates:** ready-made templates (e.g. MOU) with their own prompts.

## Stack

Python, Django, Django REST Framework, PostgreSQL, Anthropic and OpenAI SDKs, Google Docs API.

## How it is organized

| App | Role |
|---|---|
| `ai_integration_app` | Provider-agnostic LLM interface, prompts and services |
| `contracts_app` | Contracts, templates, parties, use cases and web views |
| `pdf_processing_app` | PDF text extraction |
| `docs_integration_app` | Google Docs generation and sharing |
| `users_app` | Accounts |

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add your own API keys
python manage.py migrate
python manage.py runserver
```

Google Docs export needs your own service-account file at the path in `GOOGLE_CREDENTIALS_PATH`. It is git-ignored.
