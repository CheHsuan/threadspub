import re


def clean_markdown(content: str) -> str:
    """
    Convert Obsidian markdown to plain text suitable for Threads.
    - Strip [[wikilinks]] → display text only
    - Strip inline tags (#tag) that are Obsidian-style (word boundary)
    - Strip markdown headings (#, ##, ...)
    - Strip bold/italic markers
    - Collapse excessive blank lines
    """
    # [[link|alias]] → alias; [[link]] → link
    content = re.sub(r'\[\[([^\]|]+)\|([^\]]+)\]\]', r'\2', content)
    content = re.sub(r'\[\[([^\]]+)\]\]', r'\1', content)

    # Strip markdown headings (keep the text)
    content = re.sub(r'^#{1,6}\s+', '', content, flags=re.MULTILINE)

    # Strip bold/italic markers (**text**, *text*, __text__, _text_)
    content = re.sub(r'\*{1,2}([^*]+)\*{1,2}', r'\1', content)
    content = re.sub(r'_{1,2}([^_]+)_{1,2}', r'\1', content)

    # Strip Obsidian inline tags (standalone #word, not inside sentences)
    content = re.sub(r'(?<!\w)#([A-Za-z\u4e00-\u9fff\w]+)', '', content)

    # Strip markdown links [text](url) → text
    content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)

    # Strip horizontal rules (---, ***, ___)
    content = re.sub(r'^\s*[-*_]{3,}\s*$', '', content, flags=re.MULTILINE)

    # Collapse 3+ blank lines to 2
    content = re.sub(r'\n{3,}', '\n\n', content)

    return content.strip()
