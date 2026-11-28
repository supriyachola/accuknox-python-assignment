# Technical Assessment Submission

**Submitted by:** Supriya M
**Profile:** Software Engineer | Python | REST APIs | AI/ML Engineering
**Location:** Bengaluru, Karnataka, India

- **GitHub:** [github.com/supriyachola](https://github.com/supriyachola)
- **LinkedIn:** [linkedin.com/in/supriyachola](https://www.linkedin.com/in/supriyachola)
- **Hugging Face:** [huggingface.co/supriyachola](https://huggingface.co/supriyachola)

---

# Problem Statement 1 – Python, APIs and Database Engineering

## 1. API Data Retrieval and Storage

**Implementation: Books API with SQLite**

Developed a Python application to retrieve book records from the external Open Library REST API, process the JSON response, validate records, and store the results in a local SQLite database.

**Implementation details:**

- Used Python `requests` to retrieve data from the REST API.
- Parsed JSON responses and extracted book attributes such as title, author, and publication year.
- Handled missing or invalid records.
- Used SQLite to store book information.
- Implemented UPSERT operations to prevent duplicate records and update existing entries.
- Displayed stored book records in a formatted table.
- Included logging, error handling, and command-line execution support.

**Testing:** 7 automated tests passed, covering API response handling, validation, database insertion, updates, and integration.

**Source code:** [`task1_books_api`](./task1_books_api)

## 2. Data Processing and Visualization

**Implementation: Student Test Score Analysis**

Developed a Python application to retrieve student score data from a REST API, clean and process the records, calculate statistical metrics, and generate a bar chart.

**Implementation details:**

- Created a Flask REST API endpoint at `http://127.0.0.1:5000/api/students` to serve student score records from JSON.
- Used Python `requests` to retrieve the API response.
- Used Pandas and NumPy for data processing and validation.
- Calculated average, median, highest score, lowest score, standard deviation, and number of students scoring at or above average.
- Generated a bar chart using Matplotlib with a class-average reference line.
- Exported cleaned student records to CSV and saved the visualization as a PNG file.

**Execution:** The Flask API runs locally. Start the API server first, then execute the score-processing application in a separate terminal.

**Results from the sample dataset:**

| Metric                       | Result |
| ---------------------------- | -----: |
| Total students               |     19 |
| Average score                |  80.89 |
| Median score                 |     82 |
| Highest score                |     98 |
| Lowest score                 |     56 |
| Standard deviation           |  12.64 |
| Students at or above average |     11 |

**Testing:** 9 automated tests passed, including data validation, nested JSON handling, statistical calculations, chart generation, and CLI execution.

**Source code:** [`task2_student_scores`](./task2_student_scores)

**Generated outputs:**

- [Student score chart](./task2_student_scores/scores_chart.png)
- [Cleaned student data](./task2_student_scores/cleaned_student_scores.csv)

## 3. CSV Data Import to a Database

**Implementation: CSV to SQLite Database Importer**

Developed a Python-based database import utility that reads user information from CSV files, validates the records, and stores them in SQLite.

**Implementation details:**

- Used Python's CSV module to read user records.
- Validated required columns, names, and email addresses.
- Normalized email addresses and detected duplicate records.
- Created and managed SQLite database tables.
- Implemented `INSERT ... ON CONFLICT` UPSERT functionality.
- Distinguished between newly inserted, updated, unchanged, and rejected records.
- Used transaction handling to maintain database consistency.

**Testing:** 9 automated tests passed, covering CSV validation, duplicate detection, database initialization, insertions, updates, persistence, and end-to-end execution.

**Source code:** [`task3_csv_database`](./task3_csv_database)

---

## 4. Link to the Most Complex Python Code Written

**Project: AI-Powered API Developer Copilot**

- **GitHub profile:** [github.com/supriyachola](https://github.com/supriyachola)
- **Live application:** [Merida RAG Chatbot](https://merida-rag-chatbot.streamlit.app/)

Developed a documentation-grounded Retrieval-Augmented Generation (RAG) application using Python, FastAPI, Sentence Transformers, FAISS, BM25, Reciprocal Rank Fusion, and Google Gemini.

The application combines hybrid retrieval with LLM-based answer generation and source-page references. It also includes API-key authentication, credential redaction, OpenAPI specification change detection, and automated testing.

**Evaluation:** 18 automated tests passed. Retrieval evaluation achieved Recall\@5 of 1.00 and MRR\@5 of 0.675 on a 10-question evaluation dataset.

## 5. Link to the Most Complex Database Code Written

**Project: CSV to SQLite Database Importer**

- **Database :&#x20;**[https://supabase.com/dashboard/org/mxaabaokdsmrhzcmiuig](https://supabase.com/dashboard/org/mxaabaokdsmrhzcmiuig)
- **Nyvra GitHub repository:** [github.com/supriyachola/Nyvra](https://github.com/supriyachola/Nyvra)
- **Hugging Face project:** [Nyvra API](https://huggingface.co/spaces/supriyachola/nyvra-api/tree/main)



The implementation demonstrates relational database operations, schema creation, data validation, duplicate handling, UPSERT logic, transaction management, and persistent storage using SQLite.

---

# Problem Statement 2 – AI, ML, LLMs and Vector Databases

## 1. Self-Assessment

The following ratings reflect my current practical understanding and implementation experience.

| Area                         | Rating | Explanation                                                                                                                                    |
| ---------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Large Language Models (LLMs) | B      | Have implemented LLM-powered applications using Gemini, RAG pipelines, prompt engineering, and API integration.                                |
| Deep Learning                | B      | Have practical exposure to neural network-based applications and frameworks, with further depth needed in advanced model development.          |
| Artificial Intelligence (AI) | B      | Have developed AI-powered applications integrating NLP, computer vision, retrieval, and intelligent automation.                                |
| Machine Learning (ML)        | B      | Have implemented preprocessing, feature engineering, model training, evaluation, and comparison using Scikit-learn, XGBoost, and other models. |

**Rating definitions:**

- **A:** Can implement independently.
- **B:** Can implement under supervision or with guidance.
- **C:** Have limited or no practical understanding.

## 2. Key Architectural Components of an LLM-Based Chatbot

An LLM-based chatbot typically consists of the following architectural components:

### 1. User Interface

Provides the interaction layer through which users submit questions and receive responses. It can be implemented using Streamlit, React, or a mobile application.

### 2. Backend and API Layer

Handles incoming requests, authentication, input validation, session management, and communication between the user interface and the AI pipeline. FastAPI can be used to expose REST endpoints.

### 3. Data Ingestion Pipeline

Collects and processes source documents such as PDFs, text files, websites, or API documentation. The content is cleaned and divided into smaller chunks.

### 4. Embedding Model

Converts text chunks into numerical vector representations that capture semantic meaning. Models such as Sentence Transformers can be used.

### 5. Vector Database or Index

Stores or indexes embeddings and enables similarity-based retrieval of relevant information.

### 6. Retrieval Pipeline

Retrieves relevant document chunks based on the user's query. Hybrid retrieval can combine semantic search and keyword-based retrieval to improve relevance.

### 7. LLM and Prompt Engineering

The retrieved context and user query are passed to an LLM. The model generates a response based on the supplied context and instructions.

### 8. Response Generation and Evaluation

The generated response is returned to the user, ideally with source references. Evaluation measures retrieval quality, relevance, accuracy, and response consistency.

**High-level workflow:**

`User Query → Backend API → Query Embedding → Retrieval → Context Construction → LLM → Generated Response → User`

In my AI-Powered API Developer Copilot project, I implemented a similar architecture using hybrid retrieval with FAISS, BM25, Reciprocal Rank Fusion, and Google Gemini.

## 3. Vector Databases and Selection

A vector database is a system designed to store, index, and retrieve high-dimensional numerical vectors called embeddings.

These embeddings represent the semantic meaning of information such as text, images, or documents. Instead of relying only on exact keyword matching, vector search identifies content that is semantically similar to a query.

**Important capabilities:**

- Vector similarity search.
- Approximate nearest-neighbour search.
- Metadata filtering.
- Efficient indexing and retrieval.
- Persistent storage and collection management.

### Hypothetical problem

Consider building an internal documentation chatbot for a software company. The system needs to search thousands of technical documents and retrieve relevant information based on natural-language questions.

### My selection: FAISS

I would choose FAISS (Facebook AI Similarity Search) for a small-to-medium-scale, self-hosted retrieval system where efficient vector similarity search and control over the retrieval pipeline are important.

**Reasons for selection:**

- Efficient similarity search over high-dimensional vectors.
- Supports different indexing strategies.
- Suitable for local or self-hosted applications.
- Integrates well with Python and Sentence Transformers.
- Offers control over indexing and retrieval performance.

FAISS is technically a vector search library rather than a full managed vector database. For production requirements involving built-in persistence, metadata filtering, and database management, I would also evaluate dedicated systems such as Qdrant or ChromaDB.

I have practical experience using FAISS as part of a hybrid retrieval pipeline in my API Developer Copilot project.

---

# Problem Statement 3 – Project I Am Proud Of

## Nyvra – AI-Powered Women Safety and Route Risk Prediction System

**Project links:**

- [Hugging Face – Nyvra API](https://huggingface.co/spaces/supriyachola/nyvra-api/tree/main)
- [GitHub – Nyvra](https://github.com/supriyachola/Nyvra)

Nyvra is an AI-powered women safety and route risk prediction system designed to assess route-level safety using historical crime and GPS-related data.

### Why this project was challenging

1. **Large-scale data processing:** Processed more than 1.09 million GPS and crime records spanning 2016–2026, requiring data cleaning, preprocessing, and feature engineering to create a meaningful route-level dataset.

2. **Model development and evaluation:** Benchmarked Random Forest, XGBoost, LightGBM, and Isolation Forest to identify a suitable approach for route risk prediction. The tuned ensemble achieved 76% accuracy on held-out data.

3. **End-to-end system integration:** Developed FastAPI REST endpoints, stored geospatial data in Supabase (PostgreSQL), and connected model inference to a Flutter application with a safety heatmap interface.

The most challenging aspect was translating large-scale, imperfect real-world data into a usable risk prediction system while integrating machine learning, backend APIs, database storage, and a mobile application.

---

## Declaration

I confirm that the above responses describe my project experience, implementation work, and current technical understanding to the best of my knowledge.

**Submitted by:**
**Supriya M**
Software Engineer | Python | REST APIs | AI/ML Engineering
