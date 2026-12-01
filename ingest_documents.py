import os
import re
import fitz
import chromadb

from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()
import time
from google import genai

print("Starting Gemini test...")

api_key = os.environ.get("GOOGLE_API_KEY")

if not api_key:
    raise RuntimeError("GOOGLE_API_KEY is not set")

print("API key found")

client = genai.Client(api_key=api_key)

print("Client created")
print("Sending request...")

start = time.time()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Explain the Program Counter in one sentence."
)

elapsed = time.time() - start

print("\nGemini responded!")
print("Time:", round(elapsed, 2), "seconds")
print("\nResponse:")
print(response.text)


# ============================================================
# CONFIGURATION
# ============================================================

DATA_DIR = "./data/datasheets"
CHROMA_DIR = "./chroma_db"

COLLECTION_NAME = "stm32_knowledge"

CHUNK_SIZE = 350
CHUNK_OVERLAP = 75

EMBEDDING_MODEL = "BAAI/bge-base-en-v1.5"


# ============================================================
# DOCUMENT CONFIGURATION
# ============================================================

DOCUMENTS = {
    "STM32F103_RM0008.pdf": {
        "source": "RM0008",
        "document_type": "reference_manual",
        "description": "STM32F103 reference manual"
    },

    "stm32f103c8_ds5319.pdf": {
        "source": "DS5319",
        "document_type": "datasheet",
        "description": "STM32F103C8 datasheet"
    },

    "PM0056_Cortex_M3.pdf": {
        "source": "PM0056",
        "document_type": "programming_manual",
        "description": "ARM Cortex-M3 programming manual"
    },

    "UM1850_STM32F1_HAL_LL.pdf": {
        "source": "UM1850",
        "document_type": "hal_ll_manual",
        "description": "STM32F1 HAL and LL drivers manual"
    }
}


# ============================================================
# INITIALIZE CHROMA
# ============================================================

print("\nInitializing ChromaDB...")

client = chromadb.PersistentClient(
    path=CHROMA_DIR
)

# Create a NEW collection.
# Existing collections are not deleted.
collection = client.get_or_create_collection(
    name=COLLECTION_NAME
)

print(f"Collection: {COLLECTION_NAME}")


# ============================================================
# INITIALIZE EMBEDDING MODEL
# ============================================================

print("\nLoading embedding model...")

model = SentenceTransformer(
    EMBEDDING_MODEL
)

print("Embedding model loaded.")


# ============================================================
# TEXT CLEANING
# ============================================================

def clean_text(text):
    """
    Clean extracted PDF text while preserving useful
    technical formatting.
    """

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Remove excessive whitespace
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n\s*\n+", "\n\n", text)

    return text.strip()


# ============================================================
# CHUNKING
# ============================================================

def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """
    Split text into word-based overlapping chunks.
    """

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = min(
            start + chunk_size,
            len(words)
        )

        chunk = " ".join(
            words[start:end]
        )

        if chunk.strip():
            chunks.append(chunk.strip())

        if end >= len(words):
            break

        start = end - overlap

    return chunks


# ============================================================
# PROCESS ONE PDF
# ============================================================

def process_pdf(filename, config):

    pdf_path = os.path.join(
        DATA_DIR,
        filename
    )

    print("\n" + "=" * 70)
    print(f"Processing: {filename}")
    print(f"Source: {config['source']}")
    print(f"Type: {config['document_type']}")
    print("=" * 70)

    if not os.path.exists(pdf_path):
        print(f"ERROR: File not found: {pdf_path}")
        return []

    doc = fitz.open(pdf_path)

    chunks = []

    for page_index, page in enumerate(doc):

        # Human-readable PDF page number
        page_number = page_index + 1

        text = page.get_text()

        if not text.strip():
            continue

        text = clean_text(text)

        page_chunks = chunk_text(text)

        for chunk_index, chunk in enumerate(page_chunks):

            chunks.append({
                "text": chunk,

                "metadata": {
                    "source": config["source"],
                    "document_type": config["document_type"],
                    "description": config["description"],
                    "filename": filename,

                    "page": page_number,

                    "start_page": page_number,
                    "end_page": page_number,

                    "chunk_index": chunk_index
                }
            })

    doc.close()

    print(f"Generated {len(chunks)} chunks.")

    return chunks


# ============================================================
# PROCESS ALL DOCUMENTS
# ============================================================

all_chunks = []

for filename, config in DOCUMENTS.items():

    document_chunks = process_pdf(
        filename,
        config
    )

    all_chunks.extend(
        document_chunks
    )


# ============================================================
# SUMMARY
# ============================================================

print("\n" + "=" * 70)
print("DOCUMENT SUMMARY")
print("=" * 70)

for filename, config in DOCUMENTS.items():

    count = sum(
        1
        for chunk in all_chunks
        if chunk["metadata"]["filename"] == filename
    )

    print(
        f"{config['source']:8} | "
        f"{config['document_type']:20} | "
        f"{count:5} chunks | "
        f"{filename}"
    )

print("=" * 70)

print(
    f"\nTotal chunks: {len(all_chunks)}"
)


# ============================================================
# GENERATE EMBEDDINGS
# ============================================================

print("\nGenerating embeddings...")

texts = [
    chunk["text"]
    for chunk in all_chunks
]

embeddings = model.encode(
    texts,
    normalize_embeddings=True,
    show_progress_bar=True
)

print("Embeddings generated.")


# ============================================================
# ADD TO CHROMA
# ============================================================

print("\nAdding documents to ChromaDB...")

BATCH_SIZE = 100

for start in range(
    0,
    len(all_chunks),
    BATCH_SIZE
):

    end = min(
        start + BATCH_SIZE,
        len(all_chunks)
    )

    batch = all_chunks[start:end]

    batch_texts = [
        item["text"]
        for item in batch
    ]

    batch_embeddings = embeddings[start:end]

    batch_metadatas = [
        item["metadata"]
        for item in batch
    ]

    batch_ids = [
        f"{item['metadata']['source']}_"
        f"{item['metadata']['page']}_"
        f"{item['metadata']['chunk_index']}_"
        f"{start + i}"
        for i, item in enumerate(batch)
    ]

    collection.add(
        ids=batch_ids,
        documents=batch_texts,
        embeddings=[
            embedding.tolist()
            for embedding in batch_embeddings
        ],
        metadatas=batch_metadatas
    )

    print(
        f"Added {start} → {end}"
    )


# ============================================================
# FINAL RESULT
# ============================================================

print("\n" + "=" * 70)
print("INDEXING COMPLETE")
print("=" * 70)

print(
    f"Collection: {COLLECTION_NAME}"
)

print(
    f"Documents indexed: {len(DOCUMENTS)}"
)

print(
    f"Total chunks: {collection.count()}"
)

print("\nSources:")

for filename, config in DOCUMENTS.items():

    print(
        f"  {config['source']} "
        f"→ {config['description']}"
    )

print("\nExisting Chroma collections were NOT deleted.")
print("=" * 70)