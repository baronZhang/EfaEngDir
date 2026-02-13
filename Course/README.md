# Course Arrangement System

English Course Arrangement System based on EVP, EGP, and GSE data.

## Setup

1. Install dependencies:
   ```bash
   pip install -e ".[dev]"
   ```
   Or:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure environment variables:
   Copy `.env.example` to `.env` and update the values.

## Testing

Run tests with:
```bash
python -m pytest tests/
```

## Project Structure

- `src/`: Source code
  - `db/`: Database connection management
  - `models/`: Domain models and constants
  - `cleaning/`: Data cleaning logic
  - `arrangement/`: Course arrangement algorithm
  - `population/`: Database population scripts
- `tests/`: Test suite
