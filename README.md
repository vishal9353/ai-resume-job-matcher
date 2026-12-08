# AI Resume & Job Description Matcher

An AI-powered application that analyzes a resume against a job description, identifies skill gaps, evaluates job suitability, and generates improvement suggestions and interview preparation questions.

The application uses **Python, Streamlit, and a locally hosted Llama 3.1 model through Ollama**.

No paid APIs or external AI services are required. Resume data is processed locally when using the default Ollama configuration.

## Project Overview

The goal of this project is to demonstrate how Generative AI can be integrated into a practical application to solve a real-world recruitment and career-preparation problem.

Users can upload their resumes, provide a job description, and receive an analysis of how well their profile matches the role.

## Key Features

- **Resume Upload:** Supports PDF and DOCX files.
- **Text Extraction:** Extracts readable content from uploaded resumes.
- **Job Description Analysis:** Identifies required and preferred skills.
- **Resume Matching:** Compares resume skills against job requirements.
- **Match Score:** Calculates a weighted score based on skills, experience, and qualifications.
- **Skill Gap Analysis:** Identifies matching, partially matching, and missing skills.
- **Resume Improvement:** Generates suggestions to improve resume bullet points.
- **Interview Preparation:** Generates role-specific interview questions and suggested answers.
- **Report Export:** Downloads analysis reports in Word, Markdown, and CSV formats.
- **Local LLM Integration:** Uses Ollama with Llama 3.1 (8B) without requiring a paid AI API.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend logic and application development |
| Streamlit | User interface |
| Ollama | Local LLM runtime |
| Llama 3.1 (8B) | AI-powered analysis and generation |
| PyMuPDF | PDF text extraction |
| python-docx | DOCX processing and report generation |
| Requests | Communication with Ollama |
| Pytest | Automated testing |

## Application Architecture

```text
                 User
                  |
                  v
          Streamlit Interface
                app.py
                  |
          +-------+-------+
          |               |
          v               v
     Resume Parser    JD Processor
          |               |
          +-------+-------+
                  |
                  v
           Resume Analyzer
                  |
          +-------+-------+
          |               |
          v               v
      Python Logic     Ollama Client
      - Skill Match        |
      - Scoring            v
      - Validation     Llama 3.1
          |               |
          +-------+-------+
                  |
                  v
           Analysis Results
                  |
          +-------+-------+
          |       |       |
        Dashboard Suggestions Reports
```

## Project Structure

```text
resume-matcher/
│
├── app.py
├── requirements.txt
├── README.md
│
├── matcher/
│   ├── ui.py
│   ├── extraction.py
│   ├── jd_processor.py
│   ├── ollama_client.py
│   ├── analyzer.py
│   ├── experience.py
│   ├── scoring.py
│   ├── textmatch.py
│   └── report.py
│
├── tests/
│
├── sample_data/
│
└── .streamlit/
```

## How Resume Matching Works

The application uses a combination of Python-based logic and Generative AI.

1. The resume is uploaded and its text is extracted.
2. The job description is processed to identify required and preferred skills.
3. The analyzer compares the resume with the job requirements.
4. The local LLM helps classify skills and generate contextual suggestions.
5. Python calculates the final match score.
6. Results are displayed through the Streamlit dashboard.

### Match Score Calculation

| Category | Weight |
|---|---:|
| Required skills | 60% |
| Preferred skills | 10% |
| Experience | 20% |
| Qualifications | 10% |

Matching values:

- Matching = 1
- Partially matching = 0.5
- Missing = 0

Categories absent from the job description are re-weighted.

**Important design decision:** The LLM classifies and generates content, while Python handles the numerical score calculation. This makes the scoring process more consistent and easier to validate.

## Accuracy and Honesty Checks

The application includes safeguards to reduce misleading resume suggestions:

- Skills marked as matching must have evidence in the resume.
- Suggested bullet rewrites are checked for unsupported numbers, missing skills, and inflated claims.
- Interview answers claiming skills absent from the resume are replaced with honest templates.

These are heuristic checks and cannot guarantee that every generated suggestion is accurate. Users should review all generated content before using it.

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- Ollama installed
- Git (optional)

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd resume-matcher
```

### 2. Download the local model

```bash
ollama pull llama3.1:8b
```

Skip this if the model is already available.

### 3. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
streamlit run app.py
```

Open the application:

```text
http://localhost:8501
```

Make sure Ollama is running before analyzing a resume.

## Running Tests

Run the automated test suite:

```bash
python -m pytest -q
```

The tests validate application components without requiring a live LLM for every test.

## Configuration

The following environment variables can be configured:

| Variable | Default |
|---|---|
| OLLAMA_HOST | http://127.0.0.1:11434 |
| OLLAMA_MODEL | llama3.1:8b |
| OLLAMA_TIMEOUT | 600 |
| OLLAMA_NUM_CTX | 8192 |

For lower-memory systems, the context size can be reduced to 4096.

## Current Limitations

- Image-only PDFs are not supported because OCR is not implemented.
- Complex multi-column resumes may require manual text correction.
- Local model response speed depends on available hardware.
- AI-generated suggestions may require manual review.
- Matching accuracy depends on resume content and job description quality.

## What I Learned

Through this project, I explored and practised:

- Building Python applications with a modular structure.
- Developing interactive applications using Streamlit.
- Extracting text from PDF and DOCX documents.
- Integrating a locally hosted LLM using Ollama.
- Sending prompts and handling structured JSON responses.
- Combining traditional Python logic with Generative AI.
- Implementing validation and error handling.
- Writing automated tests using Pytest.
- Generating downloadable reports.

## Future Improvements

- Add OCR support for scanned resumes.
- Improve semantic skill matching.
- Add resume analysis history using a database.
- Improve evaluation using a larger set of test resumes and job descriptions.
- Explore RAG for contextual career guidance.

---

**Built as a hands-on Generative AI learning project using Python and open-source local LLM technology.**