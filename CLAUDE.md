# kathy-finance

This file provides guidance to Claude Code when working in this repository.

## Project Overview

kathy-finance is a personal finance application. Update this section as the project grows to describe its purpose, tech stack, and architecture.

## Development Setup

```bash
# Install dependencies (update with the correct package manager)
npm install       # or: yarn install / pip install -r requirements.txt

# Start development server
npm run dev       # or the relevant start command

# Run tests
npm test          # or: pytest / go test ./...

# Build for production
npm run build
```

## Repository Structure

```
kathy-finance/
├── CLAUDE.md       # This file
├── README.md       # Project documentation
└── ...             # Add directories here as the project grows
```

## Code Style & Conventions

- Keep functions small and focused on a single responsibility.
- Prefer explicit variable names over abbreviations.
- Avoid committing secrets, API keys, or credentials — use environment variables.
- Write tests for new features and bug fixes.

## Common Tasks

### Adding a new feature
1. Create a feature branch from `main`.
2. Implement the feature with accompanying tests.
3. Open a pull request with a clear description.

### Running linting / formatting
```bash
# Update with the actual commands for this project
npm run lint
npm run format
```

## Environment Variables

Copy `.env.example` to `.env` and fill in the required values. Never commit `.env` to version control.

| Variable | Description |
|----------|-------------|
| `API_KEY` | Add environment variables here as needed |

## Notes for Claude

- This is a new repository — update this file as the project structure and tooling are established.
- When in doubt about a convention, follow the patterns already present in the codebase.
- Prefer small, focused commits with descriptive messages.
