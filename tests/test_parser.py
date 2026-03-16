from threadspub.parser import clean_markdown


def test_wikilink_simple():
    assert clean_markdown("[[筆記名稱]]") == "筆記名稱"


def test_wikilink_with_alias():
    assert clean_markdown("[[note|顯示文字]]") == "顯示文字"


def test_remove_heading():
    assert clean_markdown("## 標題") == "標題"
    assert clean_markdown("# H1\n## H2") == "H1\nH2"


def test_remove_bold():
    assert clean_markdown("**粗體**文字") == "粗體文字"


def test_remove_italic():
    assert clean_markdown("*斜體*文字") == "斜體文字"


def test_remove_inline_tag():
    result = clean_markdown("走路 #健康 很重要")
    assert "#健康" not in result
    assert "走路" in result
    assert "很重要" in result


def test_remove_markdown_link():
    assert clean_markdown("[文字](https://example.com)") == "文字"


def test_mixed_syntax():
    content = "## 關於[[走路]]\n\n**正確**姿勢很重要。#健康"
    result = clean_markdown(content)
    assert "##" not in result
    assert "[[" not in result
    assert "**" not in result
    assert "#健康" not in result
    assert "走路" in result
    assert "正確" in result


def test_collapse_excessive_blank_lines():
    content = "段落一\n\n\n\n段落二"
    result = clean_markdown(content)
    assert "\n\n\n" not in result


def test_plain_text_unchanged():
    text = "一般段落文字，沒有任何特殊語法。"
    assert clean_markdown(text) == text


def test_frontmatter_stripped_by_vault():
    """Frontmatter is stripped by vault.read_note_content, not parser."""
    # Parser receives content without frontmatter already
    content = "這是正文內容。"
    assert clean_markdown(content) == "這是正文內容。"
