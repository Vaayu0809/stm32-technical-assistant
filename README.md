\# STM32 Technical Assistant



An AI-powered technical documentation assistant that uses Retrieval-Augmented Generation (RAG) to answer questions about STM32 microcontrollers using official STMicroelectronics and ARM technical documentation.



Ask technical questions in natural language and receive context-aware answers with supporting document excerpts and page references.



\## Overview



Working with extensive microcontroller reference manuals can make finding specific technical information time-consuming.



This project addresses that problem by combining semantic search, technical relevance scoring, and Large Language Model (LLM) generation to make STM32 documentation easier to navigate.



The system currently indexes four technical manuals covering STM32F103 microcontrollers, ARM Cortex-M3 architecture, and STM32 HAL/LL libraries, comprising over 2,000 pages.



\## Features



\- \*\*Natural-language queries:\*\* Ask questions about STM32 architecture, peripherals, registers, interrupts, and embedded programming.

\- \*\*Semantic retrieval:\*\* Uses BAAI BGE embeddings and ChromaDB to retrieve relevant documentation passages.

\- \*\*Technical reranking:\*\* Applies rule-based domain-specific scoring to prioritize technically relevant results.

\- \*\*AI-generated responses:\*\* Uses Google's Gemini API to generate answers grounded in retrieved documentation.

\- \*\*Source references:\*\* Displays supporting excerpts and page ranges alongside generated answers.

\- \*\*Interactive web interface:\*\* Next.js frontend with Markdown rendering, suggested questions, and citation-copy functionality.

\- \*\*Document ingestion:\*\* Extracts, chunks, embeds, and indexes technical PDF documentation.



\## Technology Stack



| Component | Technology |

|---|---|

| Frontend | Next.js, React, TypeScript, Tailwind CSS |

| Backend | Python, FastAPI |

| Vector database | ChromaDB |

| Embedding model | BAAI/bge-base-en-v1.5 |

| LLM | Google Gemini |

| PDF processing | PyMuPDF |



\## System Architecture



1\. \*\*Document ingestion:\*\* Technical PDF manuals are processed and divided into smaller text chunks.

2\. \*\*Embedding generation:\*\* Text chunks are converted into vector embeddings using SentenceTransformers.

3\. \*\*Vector storage:\*\* Embeddings and associated document metadata are stored in ChromaDB.

4\. \*\*Query analysis:\*\* Incoming questions are analyzed to identify relevant technical concepts and generate targeted search queries.

5\. \*\*Retrieval and reranking:\*\* Relevant passages are retrieved and prioritized using technical relevance scoring.

6\. \*\*Answer generation:\*\* Retrieved context is passed to Gemini to generate a grounded technical response.

7\. \*\*Frontend presentation:\*\* The answer, supporting excerpts, and page references are displayed in the web interface.



\## Project Structure



```text

stm32-technical-assistant/

│

├── api.py

├── rag.py

├── ingest\_documents.py

├── test\_retrieval.py

├── requirements.txt

├── .env.example

├── .gitignore

│

├── data/

│   └── README.md

│

└── frontend/

&#x20;   ├── app/

&#x20;   │   ├── page.tsx

&#x20;   │   ├── layout.tsx

&#x20;   │   └── globals.css

&#x20;   ├── public/

&#x20;   ├── package.json

&#x20;   └── package-lock.json

```



\## Getting Started



\### Prerequisites



\- Python 3.10 or later

\- Node.js and npm

\- Google Gemini API key

\- The technical PDF manuals listed below



\### 1. Clone the repository



```bash

git clone https://github.com/Vaayu0809/stm32-technical-assistant.git

cd stm32-technical-assistant

```



\### 2. Set up the Python environment



```bash

python -m venv env

```



Activate it on Windows:



```powershell

.\\env\\Scripts\\Activate.ps1

```



Install dependencies:



```bash

pip install -r requirements.txt

```



\### 3. Configure the API key



Create a `.env` file in the project root using `.env.example` as a template.



```env

GOOGLE\_API\_KEY=your\_gemini\_api\_key

```



Never commit your actual API key.



\### 4. Add the technical documentation



Create the following directory:



```text

data/datasheets/

```



Place the required PDF manuals inside it:



\- STM32F103 Reference Manual (RM0008)

\- STM32F103 Datasheet (DS5319)

\- ARM Cortex-M3 Technical Reference Manual (PM0056)

\- STM32F1 HAL/LL User Manual (UM1850)



These documents are not included in this repository. Obtain them from their respective official sources.



\### 5. Build the vector database



Run the document ingestion script:



```bash

python ingest\_documents.py

```



This processes the documentation and creates the local ChromaDB vector database.



\### 6. Start the backend



From the project root:



```bash

uvicorn api:app --reload

```



The API will be available at:



```text

http://127.0.0.1:8000

```



\### 7. Start the frontend



Open another terminal:



```bash

cd frontend

npm install

npm run dev

```



Open the application:



```text

http://localhost:3000

```



\## Screenshots



\### Application Interface



!\[STM32 Technical Assistant Interface](screenshots/assistant-home.png)



\### Generated Technical Answer



!\[Technical Answer with Sources](screenshots/answer-with-sources.png)



\### Source References



!\[Documentation Source References](screenshots/source-references.png)



\## Future Improvements



\- Improve retrieval relevance and evaluate retrieval performance systematically.

\- Add support for more STM32 families and technical documentation.

\- Improve source attribution and document navigation.

\- Expand technical query understanding and retrieval strategies.



\## Author



\*\*Vaarun Bharati\*\*



Electronics and Telecommunication Engineering | Embedded Systems | AI/ML



\[GitHub Profile](https://github.com/Vaayu0809)



\---



\*Built to make embedded systems documentation more accessible through AI-powered retrieval and question answering.\*

