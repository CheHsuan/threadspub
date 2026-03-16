import re

MAX_CHARS = 500


def split_into_threads(text: str) -> list[str]:
    """
    Split text into chunks of at most MAX_CHARS characters.
    Prefers splitting at paragraph breaks, then sentence endings.
    """
    if len(text) <= MAX_CHARS:
        return [text]

    chunks = []
    paragraphs = text.split("\n\n")
    current = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        candidate = (current + "\n\n" + para).strip() if current else para

        if len(candidate) <= MAX_CHARS:
            current = candidate
        else:
            # Current para itself may be longer than MAX_CHARS — split at sentences
            if current:
                chunks.append(current)
                current = ""

            sentences = _split_sentences(para)
            for sentence in sentences:
                candidate = (current + " " + sentence).strip() if current else sentence
                if len(candidate) <= MAX_CHARS:
                    current = candidate
                else:
                    if current:
                        chunks.append(current)
                    # Single sentence longer than limit — hard cut
                    if len(sentence) > MAX_CHARS:
                        chunks.extend(_hard_split(sentence))
                        current = ""
                    else:
                        current = sentence

    if current:
        chunks.append(current)

    return chunks


def _split_sentences(text: str) -> list[str]:
    """Split text at sentence boundaries (。.!? and their fullwidth variants)."""
    parts = re.split(r'(?<=[。.!?！？])\s*', text)
    return [p.strip() for p in parts if p.strip()]


def _hard_split(text: str) -> list[str]:
    """Split text into MAX_CHARS chunks without regard to sentence boundaries."""
    return [text[i:i + MAX_CHARS] for i in range(0, len(text), MAX_CHARS)]
