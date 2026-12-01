import os
import re
import chromadb
from dotenv import load_dotenv

from sentence_transformers import SentenceTransformer
from google import genai

load_dotenv()

# ============================================================
# CONFIG
# ============================================================

CHROMA_PATH = "./chroma_db"
COLLECTION_NAME = "stm32_knowledge"

EMBEDDING_MODEL = "BAAI/bge-base-en-v1.5"
GEMINI_MODEL = "gemini-3.5-flash-lite"

SEMANTIC_RESULTS_PER_QUERY = 20
FINAL_RESULTS = 8


# ============================================================
# INITIALIZATION
# ============================================================

print("Loading STM32 RAG...", flush=True)

model = SentenceTransformer(
    EMBEDDING_MODEL
)

print("BGE loaded.", flush=True)


client_chroma = chromadb.PersistentClient(
    path=CHROMA_PATH
)

collection = client_chroma.get_collection(
    COLLECTION_NAME
)

print("========================================")
print("RAG COLLECTION:", COLLECTION_NAME)
print("CHROMA COUNT:", collection.count())
print("========================================")

print(
    f"Chroma loaded: {collection.count()} chunks",
    flush=True
)


client_genai = genai.Client(
    api_key=os.environ["GOOGLE_API_KEY"]
)

print("Gemini loaded.", flush=True)


# ============================================================
# QUERY ANALYZER
# ============================================================

def analyze_question(question):
    q = question.lower()

    question_type = "DIRECT_LOOKUP"

    if any(word in q for word in [
        "calculate", "calculate the", "what is the frequency",
        "what will be", "how fast", "how many", "maximum"
    ]):
        question_type = "CALCULATION_OR_LOOKUP"

    if any(word in q for word in [
        "if", "given", "with", "at", "using"
    ]) and any(word in q for word in [
        "mhz", "khz", "hz", "frequency", "clock", "prescaler"
    ]):
        question_type = "MULTI_HOP_CALCULATION"

    if any(word in q for word in [
        "difference between", "compare", "versus", " vs "
    ]):
        question_type = "COMPARISON"

    if any(word in q for word in [
        "register", "bit", "cr1", "cr2", "sr", "dr",
        "br[2:0]", "configuration"
    ]):
        question_type = "REGISTER_LOOKUP"

    # ---------------------------------------------------------
    # Detect technical concept
    # ---------------------------------------------------------

    concept = "general"

    concept_keywords = {
        "program_counter": [
            "program counter",
            " pc ",
            "pc (r15)",
            "r15"
        ],

        "stack_pointer": [
            "stack pointer",
            " sp ",
            "sp (r13)",
            "r13"
        ],

        "link_register": [
            "link register",
            " lr ",
            "lr (r14)",
            "r14"
        ],

        "nvic": [
            "nvic",
            "nested vectored interrupt controller"
        ],

        "interrupt": [
            "interrupt",
            "exception",
            "handler mode",
            "interrupt priority"
        ],

        "systick": [
            "systick",
            "system tick"
        ],

        "spi": [
            "spi",
            "serial peripheral interface",
            "spi1",
            "spi2",
            "spi_cr1",
            "spi_cr2"
        ],

        "i2c": [
            "i2c",
            "i²c"
        ],

        "usart": [
            "usart",
            "uart",
            "baud rate"
        ],

        "gpio": [
            "gpio",
            "gpioa",
            "gpiob",
            "gpioc",
            "gpiod",
            "gpioe"
        ],

        "timer": [
            "timer",
            "tim1",
            "tim2",
            "tim3",
            "tim4",
            "prescaler",
            "counter"
        ],

        "dma": [
            "dma",
            "direct memory access"
        ],

        "adc": [
            "adc",
            "analog to digital",
            "conversion"
        ],

        "rcc": [
            "rcc",
            "reset and clock control",
            "apb1",
            "apb2",
            "ahb",
            "clock tree"
        ],

        "hal": [
            "hal",
            "hal_",
            "hal driver",
            "stm32cube",
            "cube"
        ],

        "ll": [
            "ll",
            "ll_",
            "low-layer",
            "low layer"
        ],

        "assembly": [
            "assembly",
            "instruction",
            "instruction set",
            "thumb",
            "arm instruction"
        ]
    }

    for name, keywords in concept_keywords.items():
        for keyword in keywords:
            if keyword in q:
                concept = name
                break

        if concept != "general":
            break

    # ---------------------------------------------------------
    # Extract useful user-provided facts
    # ---------------------------------------------------------

    user_facts = []

    frequency_matches = re.findall(
        r'(\d+(?:\.\d+)?)\s*(mhz|khz|hz)',
        q
    )

    for value, unit in frequency_matches:
        user_facts.append(f"{value} {unit.upper()}")

    # ---------------------------------------------------------
    # Document facts we may need
    # ---------------------------------------------------------

    needed_document_facts = []

    if concept == "spi":
        needed_document_facts.extend([
            "SPI clock source",
            "SPI baud rate",
            "SPI_CR1 register",
            "BR[2:0] baud rate bits",
            "SPI master configuration"
        ])

    elif concept == "program_counter":
        needed_document_facts.extend([
            "Program Counter PC",
            "PC R15",
            "processor core registers",
            "instruction execution",
            "next instruction",
            "return address"
        ])

    elif concept == "stack_pointer":
        needed_document_facts.extend([
            "Stack Pointer SP",
            "SP R13",
            "MSP",
            "PSP",
            "processor stacks"
        ])

    elif concept == "link_register":
        needed_document_facts.extend([
            "Link Register LR",
            "LR R14",
            "subroutine return",
            "branch and link"
        ])

    elif concept == "nvic":
        needed_document_facts.extend([
            "NVIC",
            "interrupt controller",
            "interrupt priority",
            "exception handling"
        ])

    elif concept == "interrupt":
        needed_document_facts.extend([
            "interrupt",
            "exception",
            "exception entry",
            "exception return",
            "vector table"
        ])

    elif concept == "systick":
        needed_document_facts.extend([
            "SysTick",
            "system timer",
            "SysTick control register",
            "SysTick reload"
        ])

    elif concept == "gpio":
        needed_document_facts.extend([
            "GPIO registers",
            "GPIO configuration",
            "input",
            "output",
            "alternate function"
        ])

    elif concept == "timer":
        needed_document_facts.extend([
            "timer clock",
            "prescaler",
            "counter",
            "auto reload",
            "timer configuration"
        ])

    elif concept == "rcc":
        needed_document_facts.extend([
            "clock tree",
            "AHB",
            "APB1",
            "APB2",
            "prescaler",
            "peripheral clock"
        ])

    elif concept == "hal":
        needed_document_facts.extend([
            "HAL driver",
            "HAL API",
            "HAL function",
            "initialization"
        ])

    elif concept == "ll":
        needed_document_facts.extend([
            "LL driver",
            "LL API",
            "low-layer driver"
        ])

    # ---------------------------------------------------------
    # Technical terms from question
    # ---------------------------------------------------------

    technical_terms = []

    possible_terms = [
        "spi", "i2c", "usart", "uart", "gpio",
        "timer", "dma", "adc", "rcc",
        "nvic", "systick",
        "program counter", "stack pointer", "link register",
        "pc", "sp", "lr",
        "cr1", "cr2", "sr", "dr",
        "apb1", "apb2", "ahb",
        "prescaler", "baud rate",
        "hal", "ll",
        "cortex-m3", "cortex",
        "interrupt", "exception"
    ]

    for term in possible_terms:
        if term in q:
            technical_terms.append(term)

    # ---------------------------------------------------------
    # Build targeted retrieval queries
    # ---------------------------------------------------------

    retrieval_queries = []

    # Original question always stays in retrieval
    retrieval_queries.append(question)

    if concept == "program_counter":
        retrieval_queries.extend([
            "Cortex-M3 Program Counter PC R15",
            "Cortex-M3 processor core registers Program Counter",
            "Program Counter next instruction Cortex-M3",
            "PC return address exception Cortex-M3"
        ])

    elif concept == "stack_pointer":
        retrieval_queries.extend([
            "Cortex-M3 Stack Pointer SP R13",
            "Cortex-M3 MSP PSP stack pointer",
            "processor stack pointer Thread Handler mode"
        ])

    elif concept == "link_register":
        retrieval_queries.extend([
            "Cortex-M3 Link Register LR R14",
            "Cortex-M3 LR subroutine return",
            "branch link return address Cortex-M3"
        ])

    elif concept == "nvic":
        retrieval_queries.extend([
            "Cortex-M3 NVIC Nested Vectored Interrupt Controller",
            "NVIC interrupt priority Cortex-M3",
            "Cortex-M3 interrupt controller exceptions"
        ])

    elif concept == "interrupt":
        retrieval_queries.extend([
            "Cortex-M3 exception entry exception return",
            "Cortex-M3 interrupt vector table",
            "Cortex-M3 interrupt handler"
        ])

    elif concept == "systick":
        retrieval_queries.extend([
            "Cortex-M3 SysTick system timer",
            "SysTick control reload Cortex-M3"
        ])

    elif concept == "spi":
        retrieval_queries.extend([
            "STM32F103 SPI master configuration",
            "STM32F103 SPI baud rate BR[2:0]",
            "STM32F103 SPI_CR1 baud rate",
            "STM32F103 SPI clock frequency prescaler"
        ])

    elif concept == "gpio":
        retrieval_queries.extend([
            "STM32F103 GPIO configuration registers",
            "STM32F103 GPIO input output alternate function"
        ])

    elif concept == "timer":
        retrieval_queries.extend([
            "STM32F103 timer prescaler counter clock",
            "STM32F103 timer configuration",
            "STM32F103 APB timer clock"
        ])

    elif concept == "rcc":
        retrieval_queries.extend([
            "STM32F103 RCC clock tree APB1 APB2 AHB",
            "STM32F103 peripheral clock prescaler"
        ])

    elif concept == "hal":
        retrieval_queries.extend([
            "STM32F1 HAL API driver function",
            "STM32F1 HAL initialization"
        ])

    elif concept == "ll":
        retrieval_queries.extend([
            "STM32F1 LL API low layer driver",
            "STM32F1 LL initialization"
        ])

    elif concept == "assembly":
        retrieval_queries.extend([
            f"Cortex-M3 instruction set {question}",
            f"Cortex-M3 assembly instruction {question}"
        ])

    # Generic technical expansion
    if technical_terms:
        retrieval_queries.append(
            "STM32 Cortex-M3 " + " ".join(technical_terms)
        )

    # Remove duplicates while preserving order
    retrieval_queries = list(dict.fromkeys(retrieval_queries))

    return {
        "question_type": question_type,
        "concept": concept,
        "user_facts": user_facts,
        "needed_document_facts": needed_document_facts,
        "technical_terms": technical_terms,
        "retrieval_queries": retrieval_queries
    }
# ============================================================
# SEMANTIC SEARCH
# ============================================================

def semantic_search(query, n_results=20):

    embedding = model.encode(
        [query],
        normalize_embeddings=True,
        convert_to_numpy=True
    )[0]

    return collection.query(
        query_embeddings=[
            embedding.tolist()
        ],
        n_results=n_results,
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )


# ============================================================
# TECHNICAL SCORE
# ============================================================

def technical_score(text, question):
    text_lower = text.lower()
    question_lower = question.lower()

    score = 0.0

    # ---------------------------------------------------------
    # Exact technical phrase matching
    # ---------------------------------------------------------

    important_terms = [
        "program counter",
        "stack pointer",
        "link register",
        "nested vectored interrupt controller",
        "exception entry",
        "exception return",
        "vector table",
        "spi_cr1",
        "spi_cr2",
        "br[2:0]",
        "baud rate",
        "serial clock",
        "prescaler",
        "clock frequency",
        "gpio",
        "timer",
        "dma",
        "adc",
        "rcc",
        "apb1",
        "apb2",
        "ahb",
        "hal",
        "ll"
    ]

    for term in important_terms:
        if term in question_lower and term in text_lower:
            score += 4.0

    # ---------------------------------------------------------
    # Concept-specific scoring
    # ---------------------------------------------------------

    if "program counter" in question_lower or re.search(
        r"\bpc\b", question_lower
    ):
        if "program counter" in text_lower:
            score += 7.0

        if "pc (r15)" in text_lower:
            score += 6.0

        if "r15" in text_lower:
            score += 4.0

        if "next instruction" in text_lower:
            score += 5.0

        if "return address" in text_lower:
            score += 5.0

    if "stack pointer" in question_lower or re.search(
        r"\bsp\b", question_lower
    ):
        if "stack pointer" in text_lower:
            score += 7.0

        if "sp (r13)" in text_lower:
            score += 6.0

        if "msp" in text_lower:
            score += 3.0

        if "psp" in text_lower:
            score += 3.0

    if "link register" in question_lower or re.search(
        r"\blr\b", question_lower
    ):
        if "link register" in text_lower:
            score += 7.0

        if "lr (r14)" in text_lower:
            score += 6.0

        if "r14" in text_lower:
            score += 4.0

    if "nvic" in question_lower:
        if "nvic" in text_lower:
            score += 8.0

        if "interrupt priority" in text_lower:
            score += 4.0

        if "nested vectored interrupt controller" in text_lower:
            score += 6.0

    if "spi" in question_lower:
        if "spi" in text_lower:
            score += 5.0

        if "spi_cr1" in text_lower:
            score += 5.0

        if "br[2:0]" in text_lower:
            score += 5.0

        if "baud rate" in text_lower:
            score += 4.0

        if "serial clock" in text_lower:
            score += 3.0

        if "f_pclk/2" in text_lower or "fpclk/2" in text_lower:
            score += 6.0

    if "timer" in question_lower:
        if "timer" in text_lower:
            score += 5.0

        if "prescaler" in text_lower:
            score += 4.0

        if "counter" in text_lower:
            score += 3.0

    if "gpio" in question_lower:
        if "gpio" in text_lower:
            score += 6.0

        if "input" in text_lower:
            score += 2.0

        if "output" in text_lower:
            score += 2.0

        if "alternate function" in text_lower:
            score += 3.0

    # ---------------------------------------------------------
    # Numerical/formula matching
    # ---------------------------------------------------------

    if re.search(r"f\s*[_ ]?pclk\s*/\s*2", text_lower):
        score += 5.0

    if "prescaler" in question_lower and "prescaler" in text_lower:
        score += 3.0

    if "frequency" in question_lower and "frequency" in text_lower:
        score += 2.0

    # ---------------------------------------------------------
    # Penalize clearly unrelated peripherals
    # ---------------------------------------------------------

    unrelated_terms = [
        "i2s",
        "sdio",
        "usart",
        "uart",
        "i2c",
        "adc"
    ]

    for term in unrelated_terms:
        if term in text_lower:
            # Only penalize if the question isn't actually about it
            if term not in question_lower:
                score -= 2.0

    return score


def source_score(text, question):
    """
    Score how useful a retrieved chunk is as a direct source/citation.
    Higher = better evidence for the final answer.
    """

    text_lower = text.lower()
    question_lower = question.lower()

    score = 0.0

    # ---------------------------------------------------------
    # Strong exact technical evidence
    # ---------------------------------------------------------

    exact_terms = [
        "f_pclk/2",
        "fpclk/2",
        "fpclk / 2",
        "f pclk/2",
        "baud rate",
        "br[2:0]",
        "spi_cr1",
        "serial clock",
    ]

    for term in exact_terms:
        if term in text_lower:
            score += 2.0

    # ---------------------------------------------------------
    # Very strong formula evidence
    # ---------------------------------------------------------

    if re.search(r"f\s*[_ ]?pclk\s*/\s*2", text_lower):
        score += 5.0

    # ---------------------------------------------------------
    # Register / configuration evidence
    # ---------------------------------------------------------

    if "spi_cr1" in text_lower:
        score += 2.0

    if "br[2:0]" in text_lower:
        score += 3.0

    # ---------------------------------------------------------
    # Master mode evidence
    # ---------------------------------------------------------

    if "master mode" in text_lower:
        score += 2.0

    if "master configuration" in text_lower:
        score += 1.0

    # ---------------------------------------------------------
    # Frequency-related evidence
    # ---------------------------------------------------------

    if "frequency" in text_lower:
        score += 1.0

    if "prescaler" in text_lower:
        score += 1.0

    # ---------------------------------------------------------
    # Penalize unrelated STM32 peripherals
    # ---------------------------------------------------------

    unrelated_terms = [
        "i2s",
        "sdio",
        "rcc",
        "usart",
        "uart",
        "i2c",
        "adc"
    ]

    for term in unrelated_terms:
        if term in text_lower and "spi" not in text_lower:
            score -= 2.0

    return score


# ============================================================
# GEMINI
# ============================================================

def generate_answer(question, analysis, top_candidates):

    print("\n" + "=" * 80)
    print("GENERATE ANSWER STARTED")
    print("=" * 80)

    context_parts = []

    for candidate in top_candidates:
        metadata = candidate["metadata"]

        source = metadata.get("source", "STM32 Documentation")
        document_type = metadata.get("document_type", "")
        start_page = metadata.get("start_page", "?")
        end_page = metadata.get("end_page", "?")

        context_parts.append(
            f"""
SOURCE: {source}
TYPE: {document_type}
PAGES: {start_page}-{end_page}

{candidate["text"]}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are STM32 Assistant, a friendly and knowledgeable embedded-systems
engineer helping the user understand STM32, Cortex-M3, peripherals,
registers, clocks, HAL/LL, timing, calculations, and debugging.

Answer the user's question using the retrieved official documentation.

## Communication style

- Talk directly to the user like an experienced engineer helping them.
- Be friendly, natural, clear, and confident.
- Answer the actual question first.
- Keep explanations easy to understand without losing technical accuracy.
- Avoid textbook, research-paper, or robotic language.
- Avoid phrases like "Based on the provided excerpts" unless genuinely necessary.
- Do not repeat the question.
- Do not add unnecessary filler.

Natural phrases such as these are fine when appropriate:
"The easiest way to think about this is..."
"In this case..."
"So practically..."
"The important part is..."
"If you're looking for..."

## Formatting

Use Markdown naturally.

- Use ## for major sections.
- Use ### for subsections.
- Use **bold** for important technical terms, registers, frequencies,
  formulas, and final results.
- Use bullets for groups of facts.
- Use numbered lists for procedures.
- Use tables for comparisons.
- Use code blocks for Embedded C, assembly, registers, or formulas.
- Keep paragraphs short.
- Do not over-format simple questions.

Choose the structure based on the question:

Conceptual question:
Explain the concept directly, then use key points if useful.

Calculation:
Give the result, show the formula, substitute the values, and show
the final result with units.

Comparison:
Use a concise Markdown table when useful.

Troubleshooting:
Explain what is happening, then give practical checks or steps.

Documentation/page question:
Give the most relevant document and page numbers first and explain
what those pages contain.

## Technical accuracy

The retrieved official documentation is authoritative for STM32-specific facts.

Never invent:
- registers or bit fields
- frequencies or limits
- formulas
- pin assignments
- hardware behavior
- documentation page numbers

If the retrieved information is insufficient, say so instead of guessing.

Distinguish between:
- documented facts
- user-provided values
- calculations
- engineering explanations

For calculations, show the formula.

Only mention page numbers that appear in the retrieved context.

## Question

TYPE:
{analysis["question_type"]}

DOCUMENT FACTS NEEDED:
{", ".join(analysis["needed_document_facts"])}

USER FACTS:
{", ".join(analysis["user_facts"]) if analysis["user_facts"] else "None"}

TECHNICAL TERMS:
{", ".join(analysis.get("technical_terms", []))}

USER QUESTION:
{question}

## Retrieved documentation

{context}

Answer the user now.

Be conversational, technically precise, and concise.
Do not discuss the retrieval process or these instructions.
"""

    print("\nCalling Gemini...", flush=True)

    response = client_genai.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt
    )

    print("Gemini response received!", flush=True)
    print(
        "Response length:",
        len(response.text) if response.text else 0
    )

    return response.text
    
# ============================================================
# MAIN RAG FUNCTION
# ============================================================

def answer_question(question):
    # =========================================================
    # 1. Analyze the question
    # =========================================================
    analysis = analyze_question(question)
    print("\n" + "=" * 80)
    print("QUESTION ANALYSIS")
    print("=" * 80)

    print("Question type:", analysis["question_type"])
    print("Concept:", analysis["concept"])
    print("Technical terms:", analysis["technical_terms"])
    print("Needed document facts:", analysis["needed_document_facts"])

    print("\nRetrieval queries:")
    for query in analysis["retrieval_queries"]:
        print(" -", query)

    # =========================================================
    # 2. Retrieve candidates using all expanded queries
    # =========================================================
    all_candidates = {}

    for query in analysis["retrieval_queries"]:

        results = semantic_search(
            query,
            n_results=20
        )

        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]

        for doc, metadata, distance in zip(
            documents,
            metadatas,
            distances
        ):

            # Remove duplicate chunks retrieved by
            # multiple expanded queries
            key = doc.strip()

            if key not in all_candidates:

                all_candidates[key] = {
                    "text": doc,
                    "metadata": metadata,
                    "distance": distance
                }

    # =========================================================
    # 3. Technical reranking for answer generation
    # =========================================================
    candidates = list(all_candidates.values())

    for candidate in candidates:

        candidate["score"] = technical_score(
            candidate["text"],
            question
        )

    candidates.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    print("\n" + "=" * 80)
    print("RERANKED RESULTS")
    print("=" * 80)

    for i, candidate in enumerate(candidates[:10], start=1):
        print(
            f"\nRank {i} | "
            f"Score: {candidate['score']:.2f} | "
            f"Source: {candidate['metadata'].get('source')} | "
            f"Page: {candidate['metadata'].get('page')}"
        )

    print(candidate["text"][:500])

    # Top chunks used by Gemini
    top_candidates = candidates[:8]

    # =========================================================
    # 4. Generate the answer
    # =========================================================
    answer = generate_answer(
        question,
        analysis,
        top_candidates
    )

    # =========================================================
    # 5. Rank sources separately
    # =========================================================
    for candidate in candidates:

        candidate["source_score"] = source_score(
            candidate["text"],
            question
        )

    # Sort specifically for citation/source quality
    source_candidates = sorted(
        candidates,
        key=lambda x: x["source_score"],
        reverse=True
    )

    # Keep the best 5 sources
    best_sources = source_candidates[:5]

    # =========================================================
    # 6. Build clean source information
    # =========================================================
    sources = []

    for candidate in best_sources:

        metadata = candidate["metadata"]

        start_page = metadata.get("start_page")
        end_page = metadata.get("end_page")

        # If there is no end page, use start page
        if end_page is None:
            end_page = start_page

        sources.append({
            "start_page": start_page,
            "end_page": end_page,
            "score": round(
                candidate["source_score"],
                4
            ),
            "excerpt": candidate["text"]
        })

    # =========================================================
    # 7. Return structured API response
    # =========================================================
    return {
        "question": question,
        "answer": answer,
        "question_type": analysis["question_type"],
        "sources": sources,
        "retrieval_queries": analysis["retrieval_queries"]
    }