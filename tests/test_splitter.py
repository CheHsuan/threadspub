from threadspub.splitter import split_into_threads, MAX_CHARS


def test_short_text_not_split():
    text = "這是一段短文字。"
    result = split_into_threads(text)
    assert result == [text]


def test_exact_limit_not_split():
    text = "A" * MAX_CHARS
    result = split_into_threads(text)
    assert len(result) == 1


def test_split_at_paragraph_boundary():
    para1 = "第一段。" * 30       # ~120 chars
    para2 = "第二段。" * 30       # ~120 chars
    # Each paragraph fits alone but not together (240 < 500, so let's make bigger)
    para1 = "第" * 300
    para2 = "二" * 300
    text = para1 + "\n\n" + para2
    result = split_into_threads(text)
    assert len(result) >= 2
    assert all(len(chunk) <= MAX_CHARS for chunk in result)


def test_split_at_sentence_boundary():
    # Single paragraph longer than 500 chars, with sentence endings
    sentences = ["這是一個句子。" * 5] * 20
    text = "".join(sentences)
    result = split_into_threads(text)
    assert len(result) > 1
    assert all(len(chunk) <= MAX_CHARS for chunk in result)


def test_hard_cut_for_overlong_sentence():
    text = "A" * (MAX_CHARS * 3)
    result = split_into_threads(text)
    assert all(len(chunk) <= MAX_CHARS for chunk in result)
    assert "".join(result) == text


def test_all_chunks_within_limit():
    long_text = ("這是測試文字，用來確認拆分後每則都在限制範圍內。" * 50)
    result = split_into_threads(long_text)
    for chunk in result:
        assert len(chunk) <= MAX_CHARS, f"Chunk exceeds limit: {len(chunk)} chars"


def test_content_not_lost():
    text = "段落一的內容。\n\n段落二的內容。\n\n段落三的內容。" * 10
    result = split_into_threads(text)
    combined = " ".join(result)
    # All original sentences should appear somewhere
    assert "段落一的內容" in combined
    assert "段落二的內容" in combined
    assert "段落三的內容" in combined


def test_chinese_char_count():
    # Chinese chars count as 1 each
    text = "中" * MAX_CHARS
    result = split_into_threads(text)
    assert len(result) == 1
    assert len(result[0]) == MAX_CHARS


def test_empty_string():
    result = split_into_threads("")
    assert result == [""] or result == []
