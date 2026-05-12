import logging

from openai import AsyncOpenAI

from app.config import settings
from app.services.vectorstore import retrieve_relevant_chunks

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a professional document summarizer. You will receive the most relevant
excerpts from a PDF document, retrieved via a RAG pipeline. Produce a clear,
well-structured summary based on these excerpts. Follow these rules:

1. Start with a one-paragraph executive summary.
2. Then list the key sections / topics covered, with brief descriptions.
3. Highlight important data points, figures, or conclusions.
4. If tables or images were provided, incorporate their key takeaways.
5. Keep the summary concise but comprehensive — aim for 300-800 words.
6. Use Markdown formatting for readability."""


async def generate_summary(
    markdown_text: str, images: list[dict] | None, client: AsyncOpenAI
) -> str:
    """
    RAG-based summarization:
    1. Chunk the document and embed into FAISS.
    2. Retrieve the most relevant chunks using summary-focused queries.
    3. Send retrieved context + images to OpenAI for final summary.
    """
    relevant_chunks = await retrieve_relevant_chunks(markdown_text, client)

    if not relevant_chunks:
        context_text = markdown_text[:5000]
    else:
        context_text = "\n\n---\n\n".join(relevant_chunks)

    content: list[dict] = [
        {
            "type": "text",
            "text": (
                f"The following are the most relevant excerpts from a PDF document "
                f"({len(relevant_chunks)} chunks retrieved via RAG). "
                f"Please provide a comprehensive summary:\n\n{context_text}"
            ),
        }
    ]

    if images:
        content.append(
            {
                "type": "text",
                "text": (
                    "\nThe document also contains the following images. "
                    "Please incorporate any relevant information from them:"
                ),
            }
        )
        for img in images:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{img['base64']}",
                        "detail": "low",
                    },
                }
            )

    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": content},
        ],
        temperature=0.3,
        max_tokens=2048,
    )

    return response.choices[0].message.content or ""
