from migration_intelligence.services.config import (
    detect_file_type,
    extract_configuration,
    is_sensitive_key,
    mask_value,
    parse_env_content,
    parse_ini_content,
    parse_properties,
)


class TestSensitivityDetection:
    def test_password_key_is_sensitive(self):
        assert is_sensitive_key("db_password")

    def test_secret_key_is_sensitive(self):
        assert is_sensitive_key("api_secret")

    def test_token_key_is_sensitive(self):
        assert is_sensitive_key("auth_token")

    def test_api_key_is_sensitive(self):
        assert is_sensitive_key("API_KEY")

    def test_normal_key_not_sensitive(self):
        assert not is_sensitive_key("app_name")

    def test_port_not_sensitive(self):
        assert not is_sensitive_key("server_port")


class TestMaskValue:
    def test_long_value_masked_middle(self):
        result = mask_value("abcdefghij")
        assert result == "abcd****ghij"

    def test_short_value_masked_fully(self):
        result = mask_value("abc")
        assert result == "****"

    def test_exactly_eight_masked_fully(self):
        result = mask_value("12345678")
        assert result == "****"

    def test_empty_masked(self):
        result = mask_value("")
        assert result == "****"


class TestParseProperties:
    def test_simple_key_value(self):
        settings = parse_properties("app.name=MyApp", "app.properties")
        assert len(settings) == 1
        assert settings[0].key == "app.name"
        assert settings[0].value == "MyApp"
        assert settings[0].category == "property"
        assert settings[0].confidence == "high"

    def test_colon_separator(self):
        settings = parse_properties("app.name: MyApp", "app.properties")
        assert len(settings) == 1
        assert settings[0].key == "app.name"

    def test_multiple_properties(self):
        content = "db.host=localhost\ndb.port=5432\napp.debug=true"
        settings = parse_properties(content, "app.properties")
        assert len(settings) == 3

    def test_sensitive_value_masked(self):
        settings = parse_properties("db.password=supersecret123", "app.properties")
        assert len(settings) == 1
        assert settings[0].is_sensitive
        assert "supersecret123" not in settings[0].value

    def test_endpoint_classified(self):
        settings = parse_properties("api.url=https://example.com", "app.properties")
        assert settings[0].category == "endpoint"

    def test_feature_flag_classified(self):
        settings = parse_properties("feature.new_ui.enabled=true", "app.properties")
        assert settings[0].category == "feature_flag"

    def test_empty_content(self):
        settings = parse_properties("", "app.properties")
        assert settings == []

    def test_blank_lines_ignored(self):
        content = "\n\napp.name=test\n\n"
        settings = parse_properties(content, "app.properties")
        assert len(settings) == 1


class TestParseEnvContent:
    def test_simple_env_var(self):
        settings = parse_env_content("DATABASE_HOST=localhost", ".env")
        assert len(settings) == 1
        assert settings[0].key == "DATABASE_HOST"
        assert settings[0].value == "localhost"

    def test_export_prefix_parsed(self):
        settings = parse_env_content("export DATABASE_HOST=localhost", ".env")
        assert len(settings) == 1
        assert settings[0].key == "DATABASE_HOST"

    def test_multiple_env_vars(self):
        content = "DB_HOST=localhost\nDB_PORT=5432\nDB_NAME=mydb"
        settings = parse_env_content(content, ".env")
        assert len(settings) == 3

    def test_sensitive_env_var_masked(self):
        settings = parse_env_content("DB_PASSWORD=supersecret", ".env")
        assert len(settings) == 1
        assert settings[0].is_sensitive
        assert "supersecret" not in settings[0].value

    def test_environment_classified(self):
        settings = parse_env_content("APP_ENV=production", ".env")
        assert settings[0].category == "environment"

    def test_empty_content(self):
        settings = parse_env_content("", ".env")
        assert settings == []

    def test_blank_lines_ignored(self):
        content = "\n\nDB_HOST=localhost\n\n"
        settings = parse_env_content(content, ".env")
        assert len(settings) == 1

    def test_comments_ignored(self):
        content = "# This is a comment\nDB_HOST=localhost\n"
        settings = parse_env_content(content, ".env")
        assert len(settings) == 1

    def test_quoted_value(self):
        settings = parse_env_content('APP_NAME="My App"', ".env")
        assert settings[0].value == '"My App"'


class TestParseIniContent:
    def test_section_with_properties(self):
        content = "[database]\nhost=localhost\nport=5432"
        settings = parse_ini_content(content, "config.ini")
        assert len(settings) == 2
        assert settings[0].section == "database"
        assert settings[1].section == "database"

    def test_multiple_sections(self):
        content = "[database]\nhost=localhost\nport=5432\n\n[app]\ndebug=true"
        settings = parse_ini_content(content, "config.ini")
        assert len(settings) == 3
        sections = {s.section for s in settings}
        assert "database" in sections
        assert "app" in sections

    def test_no_section(self):
        content = "key=value"
        settings = parse_ini_content(content, "config.ini")
        assert len(settings) == 1
        assert settings[0].section is None

    def test_sensitive_masked(self):
        content = "[security]\npassword=secret123"
        settings = parse_ini_content(content, "config.ini")
        assert settings[0].is_sensitive

    def test_empty_content(self):
        settings = parse_ini_content("", "config.ini")
        assert settings == []


class TestDetectFileType:
    def test_properties_file(self):
        assert detect_file_type("app.properties") == "properties"

    def test_env_file(self):
        assert detect_file_type(".env") == "env"

    def test_ini_file(self):
        assert detect_file_type("config.ini") == "ini"

    def test_cfg_file(self):
        assert detect_file_type("setup.cfg") == "ini"

    def test_conf_file(self):
        assert detect_file_type("nginx.conf") == "ini"

    def test_unknown_extension(self):
        assert detect_file_type("data.txt") == "unknown"

    def test_no_extension(self):
        assert detect_file_type("Makefile") == "unknown"

    def test_none_source(self):
        assert detect_file_type(None) == "unknown"


class TestExtractConfiguration:
    def test_properties_extracted(self):
        content = "app.name=MyApp\ndb.host=localhost\ndb.port=5432"
        result = extract_configuration(
            content=content,
            artifact_category="configuration",
            source_reference="app.properties",
        )
        assert len(result.settings) == 3
        assert result.file_type == "properties"
        assert result.artifact_category == "configuration"
        assert result.source_reference == "app.properties"

    def test_env_extracted(self):
        content = "DB_HOST=localhost\nDB_PORT=5432\nDB_PASSWORD=secret"
        result = extract_configuration(
            content=content,
            artifact_category="configuration",
            source_reference=".env",
        )
        assert result.file_type == "env"
        assert any(s.key == "DB_HOST" for s in result.settings)
        assert any(s.key == "DB_PASSWORD" for s in result.settings)
        password = next(s for s in result.settings if s.key == "DB_PASSWORD")
        assert password.is_sensitive

    def test_ini_extracted(self):
        content = "[database]\nhost=localhost\n[app]\ndebug=true"
        result = extract_configuration(
            content=content,
            artifact_category="configuration",
            source_reference="config.ini",
        )
        assert result.file_type == "ini"
        assert len(result.settings) == 2

    def test_unknown_file_type_falls_back_to_properties(self):
        content = "key=value\nfoo=bar"
        result = extract_configuration(
            content=content,
            artifact_category="configuration",
            source_reference="data.txt",
        )
        assert result.file_type == "unknown"
        assert len(result.settings) == 2

    def test_no_source_reference(self):
        content = "key=value"
        result = extract_configuration(
            content=content,
            artifact_category="configuration",
        )
        assert result.source_reference is None
        assert result.file_type == "unknown"

    def test_empty_content(self):
        result = extract_configuration(
            content="",
            artifact_category="configuration",
            source_reference="app.properties",
        )
        assert result.settings == []

    def test_sensitive_value_masked_in_result(self):
        content = "db.password=my_secret_password_123"
        result = extract_configuration(
            content=content,
            artifact_category="configuration",
            source_reference="app.properties",
        )
        setting = result.settings[0]
        assert setting.is_sensitive
        assert "my_secret_password" not in setting.value
        assert setting.value != "my_secret_password_123"

    def test_categories_assigned(self):
        content = "db.password=secret\napi.url=https://example.com\nfeature.x=true\napp.name=test"
        result = extract_configuration(
            content=content,
            artifact_category="configuration",
            source_reference="app.properties",
        )
        cat_map = {s.key: s.category for s in result.settings}
        assert cat_map["db.password"] == "security"
        assert cat_map["api.url"] == "endpoint"
        assert cat_map["feature.x"] == "feature_flag"
        assert cat_map["app.name"] == "property"

    def test_logging_classified(self):
        content = "logging.level=DEBUG"
        result = extract_configuration(
            content=content,
            artifact_category="configuration",
            source_reference="app.properties",
        )
        assert result.settings[0].category == "logging"
