import chromadb
from sentence_transformers import SentenceTransformer


CHROMA_DIR = "./chroma_db"
COLLECTION_NAME = "stm32_knowledge"

print("Loading Chroma...")

client = chromadb.PersistentClient(
    path=CHROMA_DIR
)

collection = client.get_collection(
    COLLECTION_NAME
)

print("Collection:", COLLECTION_NAME)
print("Count:", collection.count())


print("\nLoading embedding model...")

model = SentenceTransformer(
    "BAAI/bge-base-en-v1.5"
)


question = "What is the role of the Program Counter (PC) in the Cortex-M3?"

print("\nQuestion:")
print(question)


embedding = model.encode(
    [question],
    normalize_embeddings=True,
    convert_to_numpy=True
)[0]


results = collection.query(
    query_embeddings=[
        embedding.tolist()
    ],
    n_results=10,
    include=[
        "documents",
        "metadatas",
        "distances"
    ]
)


print("\n" + "=" * 80)
print("TOP RETRIEVED CHUNKS")
print("=" * 80)


for i in range(len(results["documents"][0])):

    document = results["documents"][0][i]
    metadata = results["metadatas"][0][i]
    distance = results["distances"][0][i]

    print("\n" + "-" * 80)

    print(
        f"Rank: {i + 1}"
    )

    print(
        f"Distance: {distance}"
    )

    print(
        f"Source: {metadata.get('source')}"
    )

    print(
        f"Type: {metadata.get('document_type')}"
    )

    print(
        f"Page: {metadata.get('page')}"
    )

    print("\nText:")

    print(
        document[:1000]
    )