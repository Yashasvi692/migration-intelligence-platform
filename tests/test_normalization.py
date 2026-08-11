from migration_intelligence.services.normalization import (
    compute_content_hash,
    detect_content_type,
    extract_file_extension,
    normalize_artifact,
    normalize_bom,
    normalize_content,
    normalize_line_endings,
)


class TestNormalizeLineEndings:
    def test_crlf_to_lf(self):
        assert normalize_line_endings("line1\r\nline2\r\n") == "line1\nline2\n"

    def test_cr_to_lf(self):
        assert normalize_line_endings("line1\rline2\r") == "line1\nline2\n"

    def test_mixed_endings(self):
        assert normalize_line_endings("a\r\nb\rc\n") == "a\nb\nc\n"

    def test_no_endings(self):
        assert normalize_line_endings("plain text") == "plain text"


class TestNormalizeBom:
    def test_strips_bom(self):
        assert normalize_bom("\ufeffhello") == "hello"

    def test_no_bom(self):
        assert normalize_bom("hello") == "hello"

    def test_empty_string(self):
        assert normalize_bom("") == ""


class TestNormalizeContent:
    def test_all_normalizations_applied(self):
        raw = "\ufeffline1\r\nline2\r"
        result = normalize_content(raw)
        assert "\ufeff" not in result
        assert "\r\n" not in result
        assert "\r" not in result
        assert result == "line1\nline2\n"

    def test_clean_content_unchanged(self):
        raw = "hello\nworld\n"
        assert normalize_content(raw) == raw


class TestComputeContentHash:
    def test_returns_sha256_hex(self):
        h = compute_content_hash("hello")
        assert h == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"

    def test_different_content_different_hash(self):
        assert compute_content_hash("a") != compute_content_hash("b")


class TestDetectContentType:
    def test_json_object(self):
        assert detect_content_type('{"key": "value"}') == "json"

    def test_json_array(self):
        assert detect_content_type("[1, 2, 3]") == "json"

    def test_xml(self):
        assert detect_content_type("<root><item /></root>") == "xml"

    def test_plain_text(self):
        assert detect_content_type("hello world") == "plain"

    def test_empty_returns_none(self):
        assert detect_content_type("") is None
        assert detect_content_type("   ") is None

    def test_invalid_json_returns_plain(self):
        assert detect_content_type("{invalid}") == "plain"


class TestExtractFileExtension:
    def test_py_file(self):
        assert extract_file_extension("main.py") == ".py"

    def test_json_file(self):
        assert extract_file_extension("data.json") == ".json"

    def test_no_extension(self):
        assert extract_file_extension("Makefile") is None

    def test_none_input(self):
        assert extract_file_extension(None) is None

    def test_dotted_filename(self):
        assert extract_file_extension(".gitignore") is None

    def test_complex_path(self):
        assert extract_file_extension("src/app/index.tsx") == ".tsx"


class TestNormalizeArtifact:
    def test_source_artifact_normalized(self):
        result = normalize_artifact(
            content="print('hello')\r\n",
            category="source",
            source_reference="main.py",
            connector_reference="github",
            original_metadata='{"lang": "python"}',
        )

        assert result.content == "print('hello')\n"
        assert result.encoding == "utf-8"
        assert result.line_count == 1
        assert result.character_count == 15
        assert result.detected_type == "plain"
        assert result.file_extension == ".py"
        assert result.category == "source"
        assert result.source_reference == "main.py"
        assert result.connector_reference == "github"
        assert result.original_metadata == '{"lang": "python"}'
        assert result.normalized_at is not None

    def test_json_artifact_normalized(self):
        result = normalize_artifact(
            content='{"name": "test"}\n',
            category="configuration",
            source_reference="config.json",
        )

        assert result.content == '{"name": "test"}\n'
        assert result.detected_type == "json"
        assert result.file_extension == ".json"

    def test_bom_stripped_during_normalization(self):
        result = normalize_artifact(
            content="\ufeffhello",
            category="source",
        )

        assert result.content == "hello"
        assert "\ufeff" not in result.content

    def test_line_count_correct(self):
        result = normalize_artifact(
            content="a\nb\nc\n",
            category="source",
        )
        assert result.line_count == 3

    def test_hash_preserves_original_content(self):
        content = "original\n"
        result = normalize_artifact(content=content, category="source")
        assert result.original_content_hash == compute_content_hash(content)

    def test_xml_detected(self):
        result = normalize_artifact(
            content="<project><name>test</name></project>",
            category="dependency",
            source_reference="pom.xml",
        )
        assert result.detected_type == "xml"
        assert result.file_extension == ".xml"
